# Final Weather Assessment

The application extends Lab 11's weather lookup and conversion pattern into four Google ADK agents.

| Agent | Responsibility |
| --- | --- |
| Orchestrator | Resolves the city, requests clarification when needed, runs the specialists in order, and formats the only user-facing reply. |
| Researcher | Calls an ADK tool that resolves the city to coordinates and obtains a recent NOAA weather station observation. |
| Converter | Calls the Python function in `temperature.py` with the researched Celsius reading. |
| Advisor | Calls `select_advice` with temperature, humidity, and conditions, then returns the matching text from the supplied JSON. |

The orchestrator calls the researcher, converter, and advisor in that order. The researcher starts a fresh lookup for each resolved location. Each subsequent agent adds a result to the report while preserving the location, original readings, time, sources, and limitations. The weather report uses ADK turn-scoped state. Only a pending clarification persists between turns.

## Observation and conversion

The default research source is NOAA Aviation Weather Center METAR station reports. Open-Meteo geocoding resolves the city coordinates. Within 50 km, the tool prefers the closest station with temperature, dew point, and conditions. If no complete report is available, it uses the closest recent partial report. Reports older than three hours or more than ten minutes in the future are excluded. [Open-Meteo geocoding](https://open-meteo.com/en/docs/geocoding-api) · [NOAA METAR API](https://aviationweather.gov/data/api/)

All reported measurements come from one station report. The source link, station ID, distance, and UTC observation time accompany the result. Relative humidity is estimated from the reported air temperature and dew point. Conditions come from the METAR weather codes or sky cover. Missing values are shown as unavailable. [METAR fields](https://aviationweather.gov/help/data/) · [Relative humidity calculation](https://www.weather.gov/bgm/helpMeteorologicalCalculator)

This source is an alternative to the challenge's Google Search requirement. The optional `WEATHER_SOURCE=google_search` mode retains the original ADK Google Search integration and requires a project with access to grounding.

The converter computes `F = C × 1.8 + 32` and `K = C + 273.15`. Converted values use Python's `round` to two decimal places. The original Celsius reading is preserved. Invalid inputs include nonnumeric or nonfinite values, readings below absolute zero, and values that overflow during conversion. Missing Celsius skips the conversion call.

## Advisory matching

- The instructor's JSON is included byte for byte. It supplies synthetic advice only.
- Matching ignores case, trims whitespace and a final period, and strips one leading severity word (`light`, `moderate`, `heavy`, or `dense`). The alias table includes descriptions such as clear skies, rain showers, flurries, and foggy. Unsupported descriptions, including overcast, produce no match.
- Temperature ranges include the lower endpoint and exclude the upper endpoint, except that the hottest range includes 40 °C. At 10 °C the 10–20 °C range applies.
- Candidates must match the condition and temperature range. The closest reference humidity wins, and equal distances use the first row in the original file. Season is ignored. The observed humidity remains in the report even when the selected row has a different reference value.
- Missing temperature, humidity, or conditions skips advice. An unreadable dataset produces an explicit error. A successful match returns the selected row's advice verbatim.

## Verification

The controlled suite passed tests for station selection, humidity derivation, conversion, advisory matching, clarification, missing data, and tool failures. The controlled observations use fixtures. [Controlled test evidence](test-evidence.txt)

The live run retrieved NOAA station observations for Toronto, Sydney, and London and passed the weather readings through the converter and advisor. Missing and ambiguous locations produced clarification questions. [Live API evidence](live-check.txt)

## Reproduction

The commands use the `lab-submissions` repository root with the Python environment active. Gemini resolves location requests using the key in the private repository-root `.env` or shell environment. The default weather lookup uses the public geocoding and station APIs without another API key.

```bash
uv pip install -r 'final weather assessment/requirements.txt'
adk web 'final weather assessment'
```

The local ADK Web entry is `weather_assistant` at `http://localhost:8000`.

```bash
cd 'final weather assessment'
python -m unittest discover -s tests -v
```
