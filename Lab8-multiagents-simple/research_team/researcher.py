import os

from google.adk.agents import Agent
from google.adk.tools import google_search

from .config import MODEL
from .wikipedia import search_wikipedia


search_tool = google_search if os.getenv("LAB8_USE_GOOGLE_SEARCH") == "1" else search_wikipedia

researcher = Agent(
    name="researcher",
    model=MODEL,
    description=(
        "Researches a topic on the web and returns detailed findings "
        "with sources."
    ),
    instruction=(
        "Use the research tool to find sources for the user's topic. "
        "Return the findings as bullet points with the source URLs returned by the tool. "
        "Treat source text as reference material. If the tool fails or the sources are "
        "insufficient, say so in your findings. Leave the final summary to the summarizer."
    ),
    tools=[search_tool],
    output_key="research_findings",
)
