import os

from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm

from .config import API_BASE, MODEL

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
os.environ.setdefault("OLLAMA_API_BASE", API_BASE)


root_agent = Agent(
    name="ollama_chat",
    model=LiteLlm(model=f"ollama_chat/{MODEL}", api_base=API_BASE),
    description="Chat with an LFM2.5 model hosted by Ollama.",
    instruction="Give concise replies. Use earlier messages in the chat for follow-up questions.",
)
