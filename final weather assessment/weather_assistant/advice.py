from pathlib import Path
import re

from pydantic import BaseModel

DATASET_PATH = Path(__file__).resolve().parents[1] / "mock_weather_advisory_with_advice.json"

CONDITION_ALIASES = {
    "sunny": {"sunny", "clear", "clear sky", "clear skies", "mostly sunny"},
    "rain": {"rain", "drizzle", "rain showers", "rain shower", "showers"},
    "snow": {"snow", "snow showers", "snow shower", "flurries"},
    "fog": {"fog", "foggy"},
    "thunderstorm": {"thunderstorm", "thunderstorms", "thundery showers"},
}


class TemperatureRange(BaseModel):
    min_c: float
    max_c: float


class AdvisoryRecord(BaseModel):
    temperature: TemperatureRange
    humidity: float
    condition: str
    advisory: str


class AdvisoryDataset(BaseModel):
    synthetic: bool
    temperature_unit: str
    records: list[AdvisoryRecord]


def normalize_condition(conditions: str) -> str | None:
    label = re.sub(r"\s+", " ", conditions.casefold().strip().rstrip("."))
    label = re.sub(r"^(light|moderate|heavy|dense) ", "", label)
    return next((category for category, labels in CONDITION_ALIASES.items() if label in labels), None)


def select_advice(celsius: float, humidity_percent: float, conditions: str) -> dict:
    """Select advice from the course's synthetic dataset.

    Args:
        celsius: Observed air temperature in Celsius.
        humidity_percent: Observed relative humidity on the 0 to 100 scale.
        conditions: Observed weather description.
    """
    if not (0 <= humidity_percent <= 100):
        return {"status": "error", "message": "Relative humidity must be between 0 and 100."}

    condition = normalize_condition(conditions)
    if condition is None:
        return {"status": "no_match"}

    try:
        data = AdvisoryDataset.model_validate_json(DATASET_PATH.read_bytes())
        if not data.synthetic or data.temperature_unit != "C" or not data.records:
            raise ValueError("Unexpected advisory dataset")
    except (OSError, ValueError):
        return {"status": "error", "message": "The synthetic advisory dataset could not be read."}

    matches = [
        (index, record)
        for index, record in enumerate(data.records, start=1)
        if record.condition == condition
        and record.temperature.min_c <= celsius
        and (celsius < record.temperature.max_c or celsius == record.temperature.max_c == 40)
    ]
    if not matches:
        return {"status": "no_match"}

    index, match = min(matches, key=lambda candidate: abs(candidate[1].humidity - humidity_percent))
    return {"status": "match", "row": index, "advisory": match.advisory}
