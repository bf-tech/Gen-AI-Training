import os

from google.adk.agents.llm_agent import Agent

from .get_temperature_unit_conversion import get_temperature_unit_conversion
from .get_weather import get_weather

root_agent = Agent(
    model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
    name="weather_agent",
    description="A weather assistant that can check weather and convert temperatures.",
    instruction="""For city weather, call get_weather with the requested city. Ask for a city if needed.
    If the result status is error, report the message and stop that lookup.
    If the result status is success, pass temperature_celsius to
    get_temperature_unit_conversion before replying.
    Report the conditions and all three temperatures from the tool results and label
    the weather as sample data. For standalone Celsius conversions, call the converter directly.""",
    tools=[get_weather, get_temperature_unit_conversion],
)
