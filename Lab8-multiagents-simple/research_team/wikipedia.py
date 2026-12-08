import requests


def search_wikipedia(query: str) -> dict:
    """Find English Wikipedia article introductions and source URLs for a topic.

    Args:
        query: A short search phrase for the topic.
    """
    query = query.strip()
    if not query:
        return {"error": "A topic is required."}

    try:
        response = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "generator": "search",
                "gsrsearch": query,
                "gsrlimit": 3,
                "prop": "extracts|info|pageprops",
                "exintro": 1,
                "explaintext": 1,
                "exlimit": 3,
                "exchars": 900,
                "inprop": "url",
                "ppprop": "disambiguation",
                "format": "json",
                "formatversion": 2,
            },
            headers={"User-Agent": "ADKCourseLab/1.0 (https://github.com/teachucode-courses/Google-Gemini-ADK-Agents-Lab)"},
            timeout=12,
        )
        response.raise_for_status()
        data = response.json()
    except requests.RequestException:
        return {"error": "Could not retrieve results from Wikipedia."}

    if "error" in data:
        return {"error": "Wikipedia could not complete the search."}

    pages = data.get("query", {}).get("pages", [])
    return {
        "sources": [
            {"title": page["title"], "url": page["fullurl"], "extract": page["extract"].strip()}
            for page in sorted(pages, key=lambda item: item.get("index", 0))
            if page.get("fullurl") and page.get("extract", "").strip()
            and "disambiguation" not in page.get("pageprops", {})
        ]
    }
