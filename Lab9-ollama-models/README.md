# Lab 9 · Local Ollama model

`ollama_model_call.py` calls the Ollama chat endpoint directly. `ollama_agent` uses the same endpoint through ADK and LiteLLM. Both default to Liquid AI's LFM2.5 1.2B Instruct in Q4_K_M format. `OLLAMA_MODEL` accepts a local model name such as the course's `Hamid-LFM2.5` alias. [Model files](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct-GGUF/tree/main) · [ADK Ollama integration](https://adk.dev/agents/models/ollama/)

## Verification

Both clients sent the expected `/api/chat` request in tests with fixture responses, and ADK Web discovered `ollama_agent`. Live inference remains unverified because the Ollama server was unavailable.

## Reproduction

The run requires a local Ollama server at `127.0.0.1:11434`. The CLI server command is `ollama serve`. [Ollama installation](https://ollama.com/download/mac)

```bash
uv pip install -r Lab9-ollama-models/requirements.txt
ollama pull 'hf.co/LiquidAI/LFM2.5-1.2B-Instruct-GGUF:Q4_K_M'
adk web Lab9-ollama-models
```

```bash
python Lab9-ollama-models/ollama_model_call.py 'Hello, Ollama!'
```
