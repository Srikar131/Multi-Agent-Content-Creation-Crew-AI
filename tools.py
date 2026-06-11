"""Tools available to the crew. The Researcher uses a lightweight web search."""

from crewai.tools import tool


@tool("Web Search")
def web_search(query: str) -> str:
    """Search the web and return the top results as readable text.
    Use this to gather current facts, statistics, and noteworthy angles on a
    topic. Returns a bulleted list of title / snippet / source-url."""
    try:
        from ddgs import DDGS

        results = DDGS().text(query, max_results=5)
        if not results:
            return "No results found for that query."
        lines = []
        for r in results:
            title = (r.get("title") or "").strip()
            body = (r.get("body") or "").strip()
            href = (r.get("href") or "").strip()
            lines.append(f"- {title}: {body} (source: {href})")
        return "\n".join(lines)
    except Exception as exc:  # network down, rate-limited, package missing, etc.
        return (
            f"Web search is unavailable right now ({exc}). "
            "Proceed using your own knowledge and clearly reason from first "
            "principles instead of inventing specific statistics."
        )
