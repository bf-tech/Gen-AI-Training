# Lab 17 · MCP filesystem

`file_assistant_agent/agent.py` starts the MCP filesystem server with `npx`. ADK connects over stdio. Gemini can choose the tools listed in `tool_filter`; the server checks that paths stay inside `demo-files`.

## Results

The agent identified `demo-files` as the allowed directory and read `meeting-notes.txt`. It wrote the two action items for Jordan and Sam to `output/action-items.txt`, then read them back through MCP. The same two items were verified on disk. [Recorded MCP trace](agent-run-evidence.txt)

## Reproduction

Node.js 24 or newer is required for the MCP server.

```bash
uv pip install -r Lab17-gemini-mcp-filesystem/requirements.txt
adk web Lab17-gemini-mcp-filesystem
```
