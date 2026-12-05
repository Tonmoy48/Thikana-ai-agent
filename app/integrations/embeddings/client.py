import logging
import time

import httpx

logger = logging.getLogger("uvicorn.error")

EMBEDDING_DIM = 768
GEMINI_EMBED_MODEL = "gemini-embedding-2"
GEMINI_EMBED_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_EMBED_MODEL}:embedContent"
)

QUERY_PREFIX = "task: search result | query: "


class EmbeddingClient:
    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    async def embed(self, text: str) -> list[float]:
        preview = text[:80].replace("\n", " ")
        dots = "..." if len(text) > 80 else ""
        logger.info(f'[embedding] -> model: "{preview}{dots}"')
        started = time.perf_counter()

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                GEMINI_EMBED_URL,
                headers={"x-goog-api-key": self.api_key},
                json={
                    "content": {"parts": [{"text": text}]},
                    "outputDimensionality": EMBEDDING_DIM,
                },
            )
            response.raise_for_status()
            vector = response.json()["embedding"]["values"]

        ms = (time.perf_counter() - started) * 1000
        first = ", ".join(str(round(n, 4)) for n in vector[:5])
        logger.info(
            f"[embedding] <- model returned {len(vector)} numbers: [{first}, ...] in {ms:.0f} ms"
        )
        return vector

    async def embed_query(self, question: str) -> list[float]:
        return await self.embed(QUERY_PREFIX + question)

    async def embed_document(self, title: str, text: str) -> list[float]:
        return await self.embed(f"title: {title} | text: {text}")