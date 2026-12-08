# ADK lab submissions

| Lab | Submission | Verification |
| --- | --- | --- |
| 8 | [Research and summary pipeline](Lab8-multiagents-simple/README.md) | [Agent handoff trace](Lab8-multiagents-simple/agent-run-evidence.txt) |
| 9 | [Local Ollama model](Lab9-ollama-models/README.md) | Request handling checked with fixture responses. Live inference pending. |
| 10 | [Weather function tools](Lab10-agent-function-weather-tool/README.md) | [Tool trace](Lab10-agent-function-weather-tool/agent-run-evidence.txt) |
| 11 | [Structured weather tool output](Lab11-agent-function-weather-tool-2/README.md) | [Tool trace](Lab11-agent-function-weather-tool-2/agent-run-evidence.txt) |
| 12 | [Python code execution](Lab12-agent-code-execution/README.md) | [Execution trace](Lab12-agent-code-execution/agent-run-evidence.txt) |
| 13 | [OpenAPI tools](Lab13-agent-openapi/README.md) | [HTTP tool trace](Lab13-agent-openapi/agent-run-evidence.txt) |
| 17 | [MCP filesystem](Lab17-gemini-mcp-filesystem/README.md) | [MCP tool trace](Lab17-gemini-mcp-filesystem/agent-run-evidence.txt) |
| 18 | [Semantic book search](Lab18-vector-search/README.md) | [Search tool trace](Lab18-vector-search/agent-run-evidence.txt), [CLI results](Lab18-vector-search/run-evidence.txt), [Cloud Storage](Lab18-vector-search/cloud-storage-evidence.txt) |

Based on the [course repository](https://github.com/teachucode-courses/Google-Gemini-ADK-Agents-Lab).

## Reproduction environment

```bash
uv venv --python 3.13
source .venv/bin/activate
```

The reproduction commands use the submission repository root. ADK Web serves the local interface at `http://localhost:8000`. Gemini-backed labs read `GEMINI_API_KEY` from `.env`, with [`.env.example`](.env.example) as the template. Lab 9 uses a local Ollama server.
