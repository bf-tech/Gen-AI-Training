import os
from contextlib import closing

from google.adk.agents import LlmAgent
from qdrant_client import QdrantClient

from .retrieval import BOOKS_FILE, BookIndex, load_titles


def search_books(query: str, limit: int = 5) -> dict:
    """Retrieve real titles and cosine similarity scores from the course dataset.

    Args:
        query: A topic, description, or title to search for.
        limit: Number of ranked results to return, from 1 to 10.
    """
    query = query.strip()
    if not query or not 1 <= limit <= 10:
        return {"error": "Provide a query and a result limit between 1 and 10."}

    titles = load_titles(BOOKS_FILE.read_bytes())
    with closing(QdrantClient(":memory:")) as client:
        index = BookIndex(client, titles)
        return {"query": query, "matches": index.search(query, limit)}


root_agent = LlmAgent(
    model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
    name="book_search",
    description="Find and rank book titles from the Lab 18 collection.",
    instruction="""Use search_books for every request to find titles in the dataset.
    Pass the user's topic or title as the query and their requested result count when given.
    List the returned titles and cosine similarity scores in the order the tool returns them.
    Use only the returned titles. Explain that the search uses titles when discussing relevance.
    If the tool returns an error, report it instead of making up matches.""",
    tools=[search_books],
)
