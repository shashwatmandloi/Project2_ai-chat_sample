import requests
from urllib.parse import quote


def fetch_wikimedia_definition(skill: str) -> dict:
    """Pulls a live, concise definition from Wikimedia/Wikipedia REST API."""
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(skill.strip())}"
    headers = {"User-Agent": "PlacementPrepAssistant/1.0 (student-project)"}
    try:
        resp = requests.get(url, headers=headers, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("extract"):
                return {
                    "source": "Wikimedia (Wikipedia)",
                    "title": data.get("title", skill),
                    "definition": data["extract"],
                    "url": data.get("content_urls", {}).get("desktop", {}).get("page", ""),
                }
    except Exception:
        pass
    return {}


def fetch_ms_learn_docs(skill: str) -> dict:
    """Pulls live documentation references from Microsoft Learn Catalog API."""
    url = f"https://learn.microsoft.com/api/catalog/?locale=en-us&search={quote(skill.strip())}&type=modules"
    try:
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            modules = data.get("modules", [])
            if modules:
                top = modules[0]
                return {
                    "source": "Microsoft Learn",
                    "title": top.get("title", skill),
                    "definition": top.get("summary", "Official Microsoft Learn training module."),
                    "url": top.get("url", "https://learn.microsoft.com"),
                }
    except Exception:
        pass
    return {}


def mcp_lookup_skill(skill: str) -> dict:
    """
    Unified MCP-style tool: tries Wikimedia first for crisp conceptual definitions,
    then supplements or falls back to Microsoft Learn for technical docs/modules.
    """
    wiki = fetch_wikimedia_definition(skill)
    ms_learn = fetch_ms_learn_docs(skill)

    if wiki:
        result = wiki
        if ms_learn and ms_learn.get("url"):
            result["ms_learn_title"] = ms_learn["title"]
            result["ms_learn_url"] = ms_learn["url"]
        return result
    if ms_learn:
        return ms_learn

    return {
        "source": "External Docs MCP",
        "title": skill,
        "definition": f"Could not fetch a live definition for '{skill}' right now.",
        "url": "",
    }