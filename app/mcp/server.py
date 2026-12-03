import json
from typing import Any

from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.streamable_http_manager import (
    StreamableHTTPASGIApp,
    StreamableHTTPSessionManager,
)
from mcp.shared.exceptions import MCPError

from app.core.exceptions.errors import NotFoundError
from app.db.session import SessionLocal
from app.integrations.embeddings.dependencies import get_embedding_client
from app.modules.chat.tools import TOOLS, execute_tool
from app.modules.flats.repositories import FlatRepository
from app.modules.flats.schemas import FlatFilters
from app.modules.flats.services import FlatService
from app.modules.knowledge.repositories import KnowledgeRepository
from app.modules.knowledge.services import KnowledgeService


async def list_tools(ctx, params) -> types.ListToolsResult:
    tools = [
        types.Tool(
            name=spec.name,
            description=spec.description,
            input_schema=spec.parameters,
        )
        for spec in TOOLS
    ]
    return types.ListToolsResult(tools=tools)


async def call_tool(ctx, params: types.CallToolRequestParams) -> types.CallToolResult:
    async with SessionLocal() as session:
        flats = FlatService(FlatRepository(session))
        knowledge = KnowledgeService(
            KnowledgeRepository(session), get_embedding_client()
        )
        result: dict[str, Any] = await execute_tool(
            flats, knowledge, params.name, params.arguments or {}
        )
    return types.CallToolResult(
        content=[types.TextContent(text=json.dumps(result, ensure_ascii=False))],
        is_error="error" in result,
    )

FLAT_URI = "thikana://flats/"


async def list_resources(ctx, params) -> types.ListResourcesResult:
    async with SessionLocal() as session:
        flats = FlatService(FlatRepository(session))
        page = await flats.list_flats(FlatFilters(page_size=50))
    return types.ListResourcesResult(
        resources=[
            types.Resource(
                uri=f"{FLAT_URI}{f.slug}",
                name=f.title,
                mime_type="application/json",
            )
            for f in page.items
        ]
    )


async def list_resource_templates(
    ctx, params
) -> types.ListResourceTemplatesResult:
    template = types.ResourceTemplate(
        uri_template=f"{FLAT_URI}{{slug}}",
        name="flat",
        description="One Thikana flat listing (area, price, size, bedrooms, status) as JSON.",
        mime_type="application/json",
    )
    return types.ListResourceTemplatesResult(resource_templates=[template])


async def read_resource(
    ctx, params: types.ReadResourceRequestParams
) -> types.ReadResourceResult:
    if not params.uri.startswith(FLAT_URI):
        raise MCPError(-32002, f"Unknown resource: {params.uri}")
    slug = params.uri.removeprefix(FLAT_URI)

    async with SessionLocal() as session:
        flats = FlatService(FlatRepository(session))
        try:
            flat = await flats.get_flat(slug)
        except NotFoundError as exc:
            raise MCPError(-32002, str(exc)) from exc

    text = json.dumps(flat.model_dump(mode="json", exclude={"id"}), ensure_ascii=False)
    return types.ReadResourceResult(
        contents=[
            types.TextResourceContents(
                uri=params.uri, mime_type="application/json", text=text
            )
        ]
    )


COMPARE_PROMPT = types.Prompt(
    name="compare_flats",
    description="Compare two Thikana flats for a buyer or renter in Dhaka.",
    arguments=[
        types.PromptArgument(name="flat_a", required=True),
        types.PromptArgument(name="flat_b", required=True),
    ],
)


async def list_prompts(ctx, params) -> types.ListPromptsResult:
    return types.ListPromptsResult(prompts=[COMPARE_PROMPT])


async def get_prompt(
    ctx, params: types.GetPromptRequestParams
) -> types.GetPromptResult:
    if params.name != COMPARE_PROMPT.name:
        raise MCPError(-32602, f"Unknown prompt: {params.name}")
    args = params.arguments or {}
    if "flat_a" not in args or "flat_b" not in args:
        raise MCPError(-32602, "Both flat_a and flat_b are required")
    text = (
        f"Compare the flats '{args['flat_a']}' and '{args['flat_b']}' for a customer in Dhaka. "
        "Fetch details for each flat using the available tools or resources, then show a clear comparison "
        "(area, price in BDT, size in sq ft, bedrooms, listing type, and availability) and say which one you recommend."
    )
    return types.GetPromptResult(
        messages=[
            types.PromptMessage(role="user", content=types.TextContent(text=text))
        ]
    )


server = Server(
    "thikana",
    on_list_tools=list_tools,
    on_call_tool=call_tool,
    on_list_resources=list_resources,
    on_list_resource_templates=list_resource_templates,
    on_read_resource=read_resource,
    on_list_prompts=list_prompts,
    on_get_prompt=get_prompt,
)

session_manager = StreamableHTTPSessionManager(app=server)
mcp_asgi_app = StreamableHTTPASGIApp(session_manager)