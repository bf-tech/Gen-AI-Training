# Final Weather Assessment

Four Google ADK agents report current weather, convert temperature, and match an advisory from the supplied dataset.

## Run locally

From `lab-submissions`, activate the existing environment and start ADK Web.

```bash
source ../.venv/bin/activate
adk web 'final weather assessment'
```

For a fresh checkout with Python 3.13 and `uv`, run `uv venv --python 3.13`, activate `.venv` with `source .venv/bin/activate`, and run `uv pip install -r 'final weather assessment/requirements.txt'` before starting ADK Web. The app reads `GEMINI_API_KEY` from the private repository-root `.env` or the shell environment.

Open [ADK Web](http://localhost:8000), select `weather_assistant`, and enter `Check Toronto, Ontario, Canada. Show current weather and clothing advice.` in the chat. ADK Web runs locally, and the agent calls the Gemini Developer API. Follow with `Now check Sydney, Australia.` in the same session.

## How the agents work

| Agent | Responsibility |
| --- | --- |
| Orchestrator | Resolves the city, pauses for clarification when needed, and runs the specialists in order. It writes the only chat reply. |
| Researcher | Gemini follows the local [skill instructions](weather_assistant/skills/station-research/SKILL.md) and calls the NOAA lookup tool. |
| Converter | Calls the Python tool in `temperature.py` and adds Fahrenheit and Kelvin. |
| Advisor | Looks up a row in the supplied JSON and can ask Gemini for a clothing suggestion if no row fits or readings are missing. |

The orchestrator runs **research → conversion → advice**. Each agent adds its result to one turn-scoped report, so the original weather, observation time, and sources stay together. Conversion and advice use Python. A new city starts a fresh report. [Orchestrator](weather_assistant/agent.py) · [Converter and advisor](weather_assistant/specialists.py)

## Observation and conversion

The default research source is NOAA Aviation Weather Center METAR station reports. Open-Meteo geocoding resolves the city coordinates. Within 50 km, the tool prefers the closest station with temperature, dew point, and conditions. If no complete report is available, it uses the closest recent partial report. Reports older than three hours or more than ten minutes in the future are excluded. [Open-Meteo geocoding](https://open-meteo.com/en/docs/geocoding-api) · [NOAA METAR API](https://aviationweather.gov/data/api/)

All reported measurements come from one station report. The source link, station ID, distance, and UTC observation time accompany the result. Relative humidity is estimated from the reported air temperature and dew point. Conditions come from the METAR weather codes or sky cover. Missing values are shown as unavailable. [METAR fields](https://aviationweather.gov/help/data/) · [Relative humidity calculation](https://www.weather.gov/bgm/helpMeteorologicalCalculator)

The default NOAA route uses the public station and geocoding APIs without an additional key. The challenge calls for ADK Google Search. The optional `WEATHER_SOURCE=google_search` mode uses that integration and requires access to Gemini search grounding. The recorded live check uses NOAA.

The converter computes `F = C × 1.8 + 32` and `K = C + 273.15`. Converted values use Python's `round` to two decimal places. The original Celsius reading is preserved. Invalid inputs include nonnumeric or nonfinite values, readings below absolute zero, and values that overflow during conversion. Missing Celsius skips the conversion call.

## Advisory matching

- The instructor's JSON is included byte for byte. It supplies synthetic advice only.
- Matching ignores case, trims whitespace and a final period, and strips one leading severity word (`light`, `moderate`, `heavy`, or `dense`). The alias table includes descriptions such as clear skies, rain showers, flurries, and foggy. Unsupported descriptions, including overcast, produce no match.
- Temperature ranges include the lower endpoint and exclude the upper endpoint, except that the hottest range includes 40 °C. At 10 °C the 10–20 °C range applies.
- Candidates must match the condition and temperature range. The closest reference humidity wins, and equal distances use the first row in the original file. Season is ignored. The observed humidity remains in the report even when the selected row has a different reference value.
- A no-match reply explains whether the dataset lacks the condition or a temperature range for it. Missing readings skip the dataset lookup, and an unreadable dataset produces an error. A match returns the selected row's advice verbatim.

## Clothing suggestions

Once the city is resolved, the default mode gives a clothing suggestion whenever the dataset cannot supply one. With complete readings, Gemini uses the reported observation. With missing readings, Gemini uses the available measurements, location, and time of year. The reply labels this as a seasonal estimate and shows missing readings as unavailable. If Gemini cannot respond, the advisor suggests adjustable clothing layers. An ambiguous or missing city still prompts for clarification.

The assessment calls for dataset-only advice. Start this mode from the repository root to reproduce that behavior.

```bash
WEATHER_ADVICE_MODE=dataset_only adk web 'final weather assessment'
```

## Verification

The controlled tests cover station selection, conversion, dataset matching, observation-based and seasonal suggestions, and Gemini failure. [Controlled test evidence](test-evidence.txt)

The API log labels live observations and the case where a fixture simulates missing weather. [API evidence](live-check.txt)

## Test the application

From the repository root with the environment active, run the controlled tests. They use fixtures and need no API calls.

```bash
cd 'final weather assessment'
python -m unittest discover -s tests -v
```

For a repeatable advisory match, run this from the same directory. The inputs are a fixed sample.

```bash
python -c 'from weather_assistant.advice import select_advice; print(select_advice(10, 72, "Light rain"))'
```

The sample selects row 10 and returns the waterproof jacket and umbrella advice. In ADK Web, **Events** shows `read_station_observation` → `convert_temperature` → `select_advice` when the needed readings are available. Live advisory results depend on the observation. `Springfield` should prompt for clarification.
