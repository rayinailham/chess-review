import httpx

from .config import settings


def _headers() -> dict[str, str]:
    headers = {"Content-Type": "application/json"}
    if settings.ninerouter_key:
        headers["Authorization"] = f"Bearer {settings.ninerouter_key}"
    return headers


async def explain_move(payload: dict) -> str:
    prompt = (
        "You are a chess coach. Explain one move from the selected player's POV. "
        "Use Stockfish facts only. Be concise and actionable.\n\n"
        f"Facts: {payload}"
    )
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            f"{settings.ninerouter_url.rstrip('/')}/v1/chat/completions",
            headers=_headers(),
            json={
                "model": settings.llm_model_explain,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2,
            },
        )
        response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"].strip()


async def overview(payload: dict) -> dict:
    prompt = (
        "Create a chess review overview as compact JSON with keys: summary, strengths, weaknesses, practice. "
        "Use only provided facts.\n\n"
        f"Facts: {payload}"
    )
    async with httpx.AsyncClient(timeout=45) as client:
        response = await client.post(
            f"{settings.ninerouter_url.rstrip('/')}/v1/chat/completions",
            headers=_headers(),
            json={
                "model": settings.llm_model_overview,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2,
                "response_format": {"type": "json_object"},
            },
        )
        response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]
