import os

from google.adk.agents.llm_agent import Agent

from dotenv import load_dotenv
load_dotenv()

# --- Define Function Tools ---
# In ADK, any Python function with type hints and a docstring becomes a tool.
# The LLM uses the function name, docstring, and parameter types to decide when and how to call it.

def get_weather(city: str) -> dict:
    """Looks up the sample weather report for a city.

    Args:
        city: The name of the city to get the weather for.

    Returns:
        A dictionary with a report that includes the temperature or an error message.
    """
    # Mock weather data
    mock_data = {
        "Toronto": {"report": "Sunny, 72°F (22°C). Light breeze from the west."},
        "New York": {"report": "Cloudy, 59°F (15°C). Chance of rain in the evening."},
        "London": {"report": "Clear skies, 68°F (20°C). Humidity at 45%."},
        "Paris": {"report": "Partly cloudy, 65°F (18°C). Pleasant conditions."},
        "Sydney": {"report": "Warm, 82°F (28°C). UV index is high."},
    }
    key = city.strip().title()
    if key in mock_data:
        return mock_data[key]
    return {
        "status": "error",
        "message": f"Weather data not available for '{city}'. Available cities: {', '.join(mock_data)}.",
    }


def get_temperature_unit_conversion(celsius: float) -> dict:
    """Converts a temperature from Celsius to Fahrenheit and Kelvin.

    Args:
        celsius: The temperature in Celsius to convert.

    Returns:
        A dictionary with the temperature in Fahrenheit and Kelvin.
    """
    fahrenheit = (celsius * 9 / 5) + 32
    kelvin = celsius + 273.15
    return {
        "celsius": celsius,
        "fahrenheit": round(fahrenheit, 2),
        "kelvin": round(kelvin, 2),
    }


# --- Define the Agent with Function Tools ---

root_agent = Agent(
    model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
    name='weather_agent',
    description='A weather assistant that can check weather and convert temperatures.',
    instruction="""Use get_weather to look up the requested city. Ask for a city if needed.
    If the tool reports an error, report it and stop that lookup.
    On success, take the Celsius value from the report and call
    get_temperature_unit_conversion with it. Use the tool results to describe the
    conditions and show Celsius, Fahrenheit, and Kelvin. Label the weather as sample data.
    For a standalone Celsius conversion, call get_temperature_unit_conversion directly.""",
    tools=[get_weather, get_temperature_unit_conversion],
)
