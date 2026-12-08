# Lab 12 · Python code execution

`code_agent/agent.py` registers `BuiltInCodeExecutor()`. Gemini generates Python and runs it in its hosted execution environment. ADK receives the generated code and the execution result. [Gemini code execution in ADK](https://adk.dev/integrations/code-execution/)

## Results

Gemini executed the calculation for `17, 23, 23, 31, 41, 56, 73`. The execution event returned `OUTCOME_OK`. Its stdout recorded count **7**, sum **264**, mean **37.71**, and median **31.0**. [Recorded execution trace](agent-run-evidence.txt)

## Reproduction

```bash
uv pip install -r Lab12-agent-code-execution/requirements.txt
adk web Lab12-agent-code-execution
```
