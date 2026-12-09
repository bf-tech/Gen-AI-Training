# Final Weather Assessment

The application extends Lab 11's weather lookup and conversion pattern into four Google ADK agents.

| Agent | Responsibility |
| --- | --- |
| Orchestrator | Resolves the city, requests clarification when needed, runs the specialists in order, and formats the only user-facing reply. |
| Researcher | Uses ADK `google_search` to obtain a current observation and collects the links returned in grounding metadata. |
| Converter | Calls the Python function in `temperature.py` with the researched Celsius reading. |
| Advisor | Calls `select_advice` with temperature, humidity, and conditions, then returns the matching text from the supplied JSON. |

The orchestrator calls the researcher, converter, and advisor in that order. The researcher starts a fresh lookup for each resolved location. Each subsequent agent adds a result to the report while preserving the location, original readings, time, sources, and limitations. The weather report uses ADK turn-scoped state. Only a pending clarification persists between turns.

## Observation and conversion

The researcher requests measurements from the same current observation. Missing measurements remain unavailable. Results require Google Search grounding links. When an observation timestamp is available, the app rejects readings older than three hours or more than ten minutes in the future. A missing timestamp is shown as unavailable.

The converter computes `F = C × 1.8 + 32` and `K = C + 273.15`. Converted values use Python's `round` to two decimal places. The original Celsius reading is preserved. Invalid inputs include nonnumeric or nonfinite values, readings below absolute zero, and values that overflow during conversion. Missing Celsius skips the conversion call.

## Advisory matching

- The instructor's JSON is included byte for byte. It supplies synthetic advice only.
- Matching ignores case, trims whitespace and a final period, and strips one leading severity word (`light`, `moderate`, `heavy`, or `dense`). The alias table includes descriptions such as clear skies, rain showers, flurries, and foggy. Unsupported descriptions, including overcast, produce no match.
- Temperature ranges include the lower endpoint and exclude the upper endpoint, except that the hottest range includes 40 °C. At 10 °C the 10–20 °C range applies.
- Candidates must match the condition and temperature range. The closest reference humidity wins, and equal distances use the first row in the original file. Season is ignored. The observed humidity remains in the report even when the selected row has a different reference value.
- Missing temperature, humidity, or conditions skips advice. An unreadable dataset produces an explicit error. A successful match returns the selected row's advice verbatim.

## Verification

All 10 controlled tests passed. The suite covered conversion, a temperature boundary with different humidity, clarification, a fresh second city, no-match and missing-data paths, and tool failure. Its observations are fixtures. [Controlled test evidence](test-evidence.txt)

The live Gemini run resolved Toronto. Google Search returned HTTP 429 and supplied no observation, so the reply reported unavailable measurements and advice. A separate legacy-model search returned HTTP 404. Successful live retrieval remains pending a Search-enabled project. [Live API evidence](live-check.txt)

## Reproduction

The commands use the `lab-submissions` repository root with the Python environment active. The tracked assessment `.env` is a template. The Gemini key comes from the private repository-root `.env` or the shell environment. A successful live observation requires a Gemini project with access to Google Search grounding. [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.5-flash-lite)

```bash
uv pip install -r 'final weather assessment/requirements.txt'
adk web 'final weather assessment'
```

The local ADK Web entry is `weather_assistant` at `http://localhost:8000`.

```bash
cd 'final weather assessment'
python -m unittest discover -s tests -v
```
