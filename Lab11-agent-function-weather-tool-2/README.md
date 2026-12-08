# Lab 11 · Structured weather tool output

The weather lookup and conversion live in separate Python files. On success, `get_weather` returns the conditions and a numeric `temperature_celsius` field. Gemini passes that field as the converter's `celsius` argument.

## Results

In one conversation, the agent passed London's sample reading of **20 °C** to the converter and received **68 °F** and **293.15 K**. The same session then used Sydney's **28 °C** reading and returned **82.4 °F** and **301.15 K**. Vancouver returned `status: error`, which ended that turn before conversion. [Recorded tool calls](agent-run-evidence.txt)

## Reproduction

```bash
uv pip install -r Lab11-agent-function-weather-tool-2/requirements.txt
adk web Lab11-agent-function-weather-tool-2
```
