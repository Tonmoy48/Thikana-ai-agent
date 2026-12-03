from decimal import Decimal
from typing import Any

import httpx
from pydantic import ValidationError

from app.core.exceptions.errors import NotFoundError
from app.integrations.llm.base import ToolSpec
from app.modules.flats.schemas import FlatFilters, FlatRead
from app.modules.flats.services import FlatService
from app.modules.knowledge.schemas import SearchMode, Source
from app.modules.knowledge.services import KnowledgeService

SEARCH_FLATS = ToolSpec(
    name="search_flats",
    description=(
        "Search Thikana's flat listings. Returns up to 10 flats with slug, title, "
        "location, listing type, bedrooms, price in BDT and availability status. "
        "Call it before recommending any flat."
    ),
    parameters={
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": (
                    "ONE keyword from a title, area, or description, "
                    "e.g. 'Banani', 'Dhanmondi', or 'duplex'. "
                    "Leave it out to list all matching flats."
                ),
            },
            "listing_type": {
                "type": "string",
                "enum": ["sale", "rent"],
            },
            "bedrooms": {
                "type": "integer",
                "description": "Number of bedrooms requested.",
            },
            "max_price": {
                "type": "number",
                "description": "The customer's budget in BDT.",
            },
        },
    },
)

GET_FLAT_DETAILS = ToolSpec(
    name="get_flat_details",
    description=(
        "Full details, size, bedrooms, features, location and live availability of "
        "one flat. Use a slug returned by search_flats."
    ),
    parameters={
        "type": "object",
        "properties": {"slug": {"type": "string"}},
        "required": ["slug"],
    },
)

SEARCH_POLICIES = ToolSpec(
    name="search_policies",
    description=(
        "Search Thikana's policies: booking, payment, home loans/EMI, registration, "
        "handover, site visits, cancellations, refunds, support and more. "
        "Returns the 3 most relevant policy sections."
    ),
    parameters={
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": (
                    "What to look for, as a short question in English, "
                    "e.g. 'how do I book a site visit'."
                ),
            },
        },
        "required": ["query"],
    },
)

COMPARE_FLATS = ToolSpec(
    name="compare_flats",
    description=(
        "Compare 2 to 4 flats side by side: price in BDT, location, size, bedrooms, "
        "availability and features. Use slugs returned by search_flats. Use it when "
        "the customer is choosing between specific flats."
    ),
    parameters={
        "type": "object",
        "properties": {
            "slugs": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 2,
                "maxItems": 4,
            },
        },
        "required": ["slugs"],
    },
)

FIND_ALTERNATIVES = ToolSpec(
    name="find_alternatives",
    description=(
        "Find up to 5 available flats of the same listing type priced within 20% of "
        "a given flat, closest price first. Use it when a flat is sold, rented, or "
        "reserved, or the customer wants something similar. Use a slug returned by "
        "search_flats."
    ),
    parameters={
        "type": "object",
        "properties": {"slug": {"type": "string"}},
        "required": ["slug"],
    },
)

TOOLS = [
    SEARCH_FLATS,
    GET_FLAT_DETAILS,
    COMPARE_FLATS,
    FIND_ALTERNATIVES,
    SEARCH_POLICIES,
]


def summary(f: FlatRead) -> dict[str, Any]:
    return {
        "slug": f.slug,
        "title": f.title,
        "location": f.location,
        "listing_type": f.listing_type,
        "bedrooms": f.bedrooms,
        "price_bdt": str(f.price),
        "status": f.status,
    }


async def execute_tool(
    flats: FlatService,
    knowledge: KnowledgeService,
    name: str,
    args: dict[str, Any],
) -> dict[str, Any]:
    try:
        if name == "search_policies":
            hits = await knowledge.search(
                args["query"], SearchMode.HYBRID, Source.POLICY, limit=3
            )
            return {"sections": [{"title": h.title, "text": h.content} for h in hits]}
        if name == "search_flats":
            filters = FlatFilters(
                q=args.get("query") or None,
                listing_type=args.get("listing_type"),
                bedrooms=args.get("bedrooms"),
                max_price=args.get("max_price"),
                page_size=10,
            )
            page = await flats.list_flats(filters)
            return {"flats": [summary(f) for f in page.items]}
        if name == "get_flat_details":
            flat = await flats.get_flat(args["slug"])
            return flat.model_dump(mode="json", exclude={"id"})
        if name == "find_alternatives":
            base = await flats.get_flat(args["slug"])
            page = await flats.list_flats(
                FlatFilters(
                    listing_type=base.listing_type,
                    min_price=base.price * Decimal("0.8"),
                    max_price=base.price * Decimal("1.2"),
                    status="available",
                    page_size=20,
                )
            )
            similar = sorted(
                (f for f in page.items if f.slug != base.slug),
                key=lambda f: abs(f.price - base.price),
            )[:5]
            return {"alternatives": [summary(f) for f in similar]}
        if name == "compare_flats":
            slugs = list(dict.fromkeys(args["slugs"]))
            if not 2 <= len(slugs) <= 4:
                return {"error": "Give between 2 and 4 different flat slugs."}
            compared = [await flats.get_flat(slug) for slug in slugs]
            return {
                "flats": [
                    {
                        "slug": f.slug,
                        "title": f.title,
                        "location": f.location,
                        "listing_type": f.listing_type,
                        "price_bdt": str(f.price),
                        "size_sqft": f.size_sqft,
                        "bedrooms": f.bedrooms,
                        "bathrooms": f.bathrooms,
                        "status": f.status,
                        "features": f.features,
                    }
                    for f in compared
                ]
            }
        return {"error": f"Unknown tool: {name}"}
    except (ValidationError, NotFoundError, KeyError, httpx.HTTPError) as exc:
        return {"error": str(exc)}