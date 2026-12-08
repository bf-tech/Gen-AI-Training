import os

MODEL = os.getenv("OLLAMA_MODEL", "hf.co/LiquidAI/LFM2.5-1.2B-Instruct-GGUF:Q4_K_M")
API_BASE = os.getenv("OLLAMA_API_BASE", "http://127.0.0.1:11434")
