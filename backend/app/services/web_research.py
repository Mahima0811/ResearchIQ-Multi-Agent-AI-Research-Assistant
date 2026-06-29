import httpx
import json

from app.schemas.research import SourceEvidence
from app.retrieval.search import embed_text, cosine_similarity


async def wikipedia_research(query: str) -> list[SourceEvidence]:
    search_query = _keyword_query(query)
    try:
        async with httpx.AsyncClient(timeout=15, headers={"User-Agent": "ResearchIQ/0.1 local education app"}) as client:
            search = await client.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": search_query,
                    "format": "json",
                    "srlimit": 3,
                },
            )
            search.raise_for_status()
            items = search.json().get("query", {}).get("search", [])

            evidence: list[SourceEvidence] = []
            for item in items:
                title = item["title"]
                summary = await client.get(
                    f"https://en.wikipedia.org/api/rest_v1/page/summary/{title.replace(' ', '_')}"
                )
                if summary.status_code != 200:
                    continue
                payload = summary.json()
                extract = payload.get("extract") or item.get("snippet", "")
                extract_text = _clean_html(extract)[:950]
                
                # Compute real similarity using token hashes
                try:
                    query_vector = json.loads(embed_text(query))
                    extract_vector = json.loads(embed_text(extract_text))
                    score = cosine_similarity(query_vector, extract_vector)
                except Exception:
                    score = 0.40
                
                relevance_val = max(1, min(99, round(45 + score * 65)))
                
                evidence.append(
                    SourceEvidence(
                        source=f"Wikipedia: {title}",
                        source_type="External Wikipedia",
                        relevance=relevance_val,
                        confidence=relevance_val,
                        excerpt=extract_text,
                        page=1,
                        score=round(score, 4),
                    )
                )
            return evidence
    except httpx.HTTPError:
        return []



def _clean_html(text: str) -> str:
    return text.replace("<span class=\"searchmatch\">", "").replace("</span>", "")


def _keyword_query(query: str) -> str:
    stopwords = {
        "what",
        "are",
        "the",
        "and",
        "with",
        "from",
        "that",
        "this",
        "how",
        "why",
        "use",
        "my",
        "notes",
        "cite",
        "strongest",
        "evidence",
        "effects",
        "causes",
    }
    words = [
        word.strip(" ?.,:;!()[]{}").lower()
        for word in query.split()
        if len(word.strip(" ?.,:;!()[]{}")) > 2
    ]
    keywords = [word for word in words if word not in stopwords]
    return " ".join(keywords[:8]) or query
