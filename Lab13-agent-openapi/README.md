# Lab 13 · OpenAPI tools

`openapi_agent/agent.py` loads `httpbin_openapi.yaml` into ADK's `OpenAPIToolset`. The YAML's operation IDs become tool names. Gemini chooses an operation and supplies the arguments. ADK maps the arguments to an HTTP request and returns the JSON response. [ADK OpenAPI tools](https://adk.dev/tools-custom/openapi-tools/)

## Results

The live run exercised all four operations against httpbin. [Recorded HTTP tool trace](agent-run-evidence.txt)

| Operation | Recorded result |
| --- | --- |
| `GET /get` | `args.message` echoed `Hello from my agent`. |
| `POST /post` | `json` echoed `name=Alex` and `message=Testing the API`. |
| `GET /ip` | The response included an `origin` IP. The trace redacts the address. |
| `GET /user-agent` | The response identified `google-adk/2.15.0 (tool: get_user_agent)`. |

## Reproduction

```bash
uv pip install -r Lab13-agent-openapi/requirements.txt
adk web Lab13-agent-openapi
```
