# Final Weather Assessment

[Read the four agents](weather_assistant/agent.py). The orchestrator resolves the city and runs **research → conversion → advice**. The researcher calls NOAA, the converter calls [the Python conversion tool](weather_assistant/temperature.py), and the advisor reads [the supplied dataset](mock_weather_advisory_with_advice.json). Each step adds to the same report. The orchestrator sends the chat reply.

## Run

From the assessment folder, activate the existing environment and start ADK Web.

```bash
source ../../.venv/bin/activate
adk web .
```

For a fresh checkout, use an active Python 3.13 environment, install with `uv pip install -r requirements.txt`, and set `GEMINI_API_KEY` in the private repository-root `.env`.

Open [ADK Web](http://localhost:8000), select `weather_assistant`, and try these in the same chat.

1. What is the current weather and what should I wear in Toronto, Ontario, Canada?
2. Now check Sydney, Australia.
3. What should I pack for Vancouver, Canada, in December? Use typical seasonal weather.
4. What should I pack for Sydney, Australia, in July? Use typical seasonal weather.

[Recorded answers](examples.txt) show two live observations and two seasonal estimates.

## How advice is selected

The dataset match uses the normalized condition and Celsius range. Google search is not availble (needs a paid version, so it was not used in this lab). For example, clear skies maps to the dataset’s `sunny` label. A shared boundary uses the warmer range, and the hottest range includes 40 °C. Closest reference humidity wins, with ties going to the first row. Season is used for estimates only. Conversions are rounded to two decimal places.

The live lookup uses Open-Meteo geocoding and NOAA station observations as the alternative to Google Search. Humidity is estimated from the station’s dew point. With full readings and no dataset match, the advisor suggests clothing from the measured temperature and reported precipitation. If observations are missing or the prompt asks about a season, it uses Gemini’s general knowledge of local climate and labels the result as an estimate.
