import math


def convert_temperature(celsius: float) -> dict:
    """Convert a measured Celsius value to Fahrenheit and Kelvin.

    Args:
        celsius: Temperature in Celsius.
    """
    if isinstance(celsius, bool) or not isinstance(celsius, (int, float)):
        return {"status": "error", "message": "The Celsius reading must be numeric."}
    try:
        value = float(celsius)
    except OverflowError:
        return {"status": "error", "message": "The Celsius reading is out of range."}

    fahrenheit = value * 1.8 + 32
    if value < -273.15 or not math.isfinite(fahrenheit):
        return {"status": "error", "message": "The Celsius reading is out of range."}
    return {
        "status": "success",
        "celsius": value,
        "fahrenheit": round(fahrenheit, 2),
        "kelvin": round(value + 273.15, 2),
    }
