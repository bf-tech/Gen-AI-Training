# Lab 10 · Weather function tools

The agent registers two Python functions in `agent_weather_tool/agent.py`. `get_weather` returns a sample report with the temperature in the text. Gemini reads the Celsius value from that report and passes it to `get_temperature_unit_conversion`.

## Results

The agent read **22 °C** from Toronto's sample report and passed it to the conversion tool, which returned **71.6 °F** and **295.15 K**. The report itself used the rounded value of **72 °F**. The Vancouver lookup returned an error, which ended that turn before conversion. [Recorded tool calls](agent-run-evidence.txt)

## Reproduction

```bash
uv pip install -r Lab10-agent-function-weather-tool/requirements.txt
adk web Lab10-agent-function-weather-tool
```
