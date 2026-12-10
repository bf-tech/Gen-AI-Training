from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, patch

import httpx
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import InMemoryRunner
from google.adk.tools import google_search
from google.genai import types
from google.genai.errors import ClientError

from weather_assistant import advice
from weather_assistant.agent import LocationDecision, build_agent
from weather_assistant.research import ResearchAgent, research_instruction, station_researcher, validated_reading
from weather_assistant.stations import matching_city, nearest_observation, relative_humidity, weather_conditions
from weather_assistant.temperature import convert_temperature


class ToolTests(TestCase):
    def test_known_conversions(self):
        for value, fahrenheit, kelvin in [(0, 32, 273.15), (25, 77, 298.15), (-40, -40, 233.15)]:
            with self.subTest(celsius=value):
                self.assertEqual(convert_temperature(value), {
                    "status": "success", "celsius": value, "fahrenheit": fahrenheit, "kelvin": kelvin,
                })

    def test_invalid_conversions(self):
        for value in (True, "22", float("nan"), float("inf"), -274):
            with self.subTest(value=value):
                self.assertEqual(convert_temperature(value)["status"], "error")

    def test_boundary_and_humidity_difference(self):
        colder = advice.select_advice(9.99, 72, "Light rain showers")
        boundary = advice.select_advice(10, 72, "Light rain showers")
        rows = json.loads(advice.DATASET_PATH.read_bytes())["records"]
        self.assertEqual((colder["row"], boundary["row"]), (6, 10))
        self.assertEqual(boundary["advisory"], rows[9]["advisory"])
        self.assertNotEqual(rows[9]["humidity"], 72)
        self.assertEqual(advice.select_advice(40, 50, "sunny")["status"], "match")
        too_hot = advice.select_advice(40.01, 50, "sunny")
        self.assertEqual(too_hot["status"], "no_match")
        self.assertIn("covers 40.01 °C", too_hot["message"])

    def test_unsupported_condition_and_unreadable_file(self):
        cloudy = advice.select_advice(20, 50, "overcast")
        self.assertEqual(cloudy["status"], "no_match")
        self.assertIn("no category for overcast", cloudy["message"])
        with patch.object(advice, "DATASET_PATH", Path("missing-weather-dataset.json")):
            self.assertEqual(advice.select_advice(20, 50, "clear skies")["status"], "error")

    def test_search_metadata_and_staleness_required(self):
        now = datetime.now(timezone.utc)
        reading = json.dumps({
            "temperature_celsius": 12,
            "observed_at": (now - timedelta(hours=4)).isoformat(),
        })
        self.assertIsNone(validated_reading(reading, {}, now).temperature_celsius)
        stale = validated_reading(reading, {"https://weather.example.test": "Fixture"}, now)
        self.assertIsNone(stale.temperature_celsius)
        self.assertIn("outside", stale.notes[0])

    def test_station_humidity_and_conditions(self):
        self.assertEqual(relative_humidity(10, 10), 100)
        self.assertAlmostEqual(relative_humidity(10, 8), 87.4, delta=0.2)
        self.assertIsNone(relative_humidity(10, None))
        self.assertIsNone(relative_humidity(10, 12))
        self.assertEqual(weather_conditions({"wxString": "-SHRA", "cover": "OVC"}), "Rain showers")
        self.assertEqual(weather_conditions({"cover": "OVC"}), "Overcast")
        self.assertEqual(weather_conditions({"rawOb": "METAR YSSY 092200Z CAVOK"}), "Ceiling and visibility OK")
        self.assertIsNone(weather_conditions({"cover": "unknown"}))

    def test_station_selection_uses_distance_and_freshness(self):
        now = datetime(2026, 12, 9, 21, tzinfo=timezone.utc)
        rows = [
            {"icaoId": "AAAA", "lat": 43.7, "lon": -79.4, "obsTime": (now - timedelta(hours=4)).timestamp()},
            {"icaoId": "BBBB", "lat": 43.95, "lon": -79.4, "obsTime": now.timestamp()},
            {"icaoId": "CCCC", "lat": 43.73, "lon": -79.4, "obsTime": (now - timedelta(hours=1)).timestamp()},
        ]
        closest, observed, _ = nearest_observation(rows, 43.7, -79.4, now)
        self.assertEqual(closest["icaoId"], "CCCC")
        self.assertEqual(observed, now - timedelta(hours=1))
        self.assertIsNone(nearest_observation(rows[:1], 43.7, -79.4, now))

    def test_station_selection_prefers_complete_nearby_report(self):
        now = datetime(2026, 12, 9, 21, tzinfo=timezone.utc)
        incomplete = {"icaoId": "AAAA", "lat": 43.7, "lon": -79.4, "obsTime": now.timestamp(), "temp": 5}
        complete = {**incomplete, "icaoId": "BBBB", "lat": 43.75, "dewp": 2, "cover": "CLR"}
        selected, _, _ = nearest_observation([incomplete, complete], 43.7, -79.4, now)
        self.assertEqual(selected["icaoId"], "BBBB")

    def test_geocoder_respects_region_and_detects_ambiguity(self):
        results = [
            {"name": "Springfield", "admin1": "Illinois", "country_code": "US", "population": 110000},
            {"name": "Springfield", "admin1": "Missouri", "country_code": "US", "population": 170000},
        ]
        self.assertEqual(matching_city(results, {"city": "Springfield", "country_code": "US"}), (None, True))
        self.assertEqual(matching_city(results, {"city": "Springfield", "region": "Illinois"}), (results[0], False))


class SearchFixture(BaseLlm):
    cities: dict

    async def generate_content_async(self, llm_request, stream=False):
        assert any(tool.google_search for tool in llm_request.config.tools)
        instruction = str(llm_request.config.system_instruction)
        city = next(name for name in self.cities if name in instruction)
        reading = self.cities[city]
        if reading is None:
            raise ClientError(429, {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED"}})
        url = f"https://weather.example.test/{city.casefold()}"
        yield LlmResponse(
            content=types.Content(role="model", parts=[types.Part(text=json.dumps(reading))]),
            grounding_metadata=types.GroundingMetadata(
                web_search_queries=[f"{city} weather"],
                grounding_chunks=[types.GroundingChunk(web=types.GroundingChunkWeb(uri=url, title="Fixture station"))],
            ),
        )


class StationFixture(BaseLlm):
    calls: int = 0
    skip_lookup: bool = False

    async def generate_content_async(self, llm_request, stream=False):
        self.calls += 1
        if self.skip_lookup:
            yield LlmResponse(
                content=types.Content(role="model", parts=[types.Part(text='{"temperature_celsius": 42}')]),
            )
            return
        tools = {
            declaration.name for tool in llm_request.config.tools
            for declaration in tool.function_declarations or []
        }
        assert tools == {"read_station_observation"}
        assert "Station research" in str(llm_request.config.system_instruction)
        call = types.FunctionCall(name="read_station_observation", args={})
        yield LlmResponse(content=types.Content(role="model", parts=[types.Part(function_call=call)]))


async def location_fixture(request, pending, model):
    if "London" in request:
        return LocationDecision(city="London", country="United Kingdom")
    if "Sydney" in request:
        return LocationDecision(city="Sydney", country="Australia")
    if "Illinois" in request and "Springfield" in pending:
        return LocationDecision(city="Springfield", region="Illinois", country="United States")
    if "Springfield" in request:
        return LocationDecision(clarification="Which Springfield do you mean?")
    return LocationDecision(clarification="Which city and country should I check?")


def controlled_agent(*, dataset_only=True, **cities):
    return build_agent(
        researcher=ResearchAgent(
            name="researcher",
            model=SearchFixture(model="gemini-3.5-flash-lite", cities=cities),
            instruction=research_instruction,
            include_contents="none",
            tools=[google_search],
        ),
        location_resolver=location_fixture,
        dataset_only=dataset_only,
    )


class WorkflowTests(IsolatedAsyncioTestCase):
    def final_answer(self, events):
        messages = [
            (event.author, part.text)
            for event in events if event.content
            for part in event.content.parts or []
            if part.text and event.author != "user"
        ]
        self.assertEqual([author for author, _ in messages], ["orchestrator"])
        return messages[0][1]

    def tool_calls(self, events):
        return [(event.author, call.name, call.args) for event in events for call in event.get_function_calls()]

    async def test_matching_advice_then_fresh_city_without_match(self):
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        station = controlled_agent(
            London={"temperature_celsius": 10, "humidity_percent": 72, "conditions": "Light rain", "observed_at": now},
            Sydney={"temperature_celsius": 25, "humidity_percent": 47, "conditions": "Overcast"},
        )
        async with InMemoryRunner(agent=station) as runner:
            london = await runner.run_debug("What is the weather in London, UK?", quiet=True)
            sydney = await runner.run_debug("Now check Sydney, Australia.", quiet=True)

        self.assertEqual(self.tool_calls(london), [
            ("converter", "convert_temperature", {"celsius": 10}),
            ("advisor", "select_advice", {"celsius": 10, "humidity_percent": 72, "conditions": "Light rain"}),
        ])
        first, second = self.final_answer(london), self.final_answer(sydney)
        result = advice.select_advice(10, 72, "Light rain")
        for value in ("London, United Kingdom", "50 °F", "283.15 K", "72%", "Light rain",
                      "weather.example.test/london", result["advisory"], "synthetic mock dataset"):
            self.assertIn(value, first)
        self.assertIn(now[:19], first)
        for value in ("Sydney, Australia", "77 °F", "298.15 K", "47%", "Overcast",
                      "weather.example.test/sydney", "no category for overcast"):
            self.assertIn(value, second)
        self.assertNotIn("weather.example.test/london", second)
        self.assertEqual(self.tool_calls(sydney)[0][2], {"celsius": 25})

    async def test_missing_and_ambiguous_location_then_clarification(self):
        station = controlled_agent(Springfield={"conditions": "Clear"})
        async with InMemoryRunner(agent=station) as runner:
            missing = await runner.run_debug("What is the weather like?", quiet=True)
            ambiguous = await runner.run_debug("Springfield", quiet=True)
            resolved = await runner.run_debug("Illinois", quiet=True)
        self.assertIn("Which city", self.final_answer(missing))
        self.assertIn("Which Springfield", self.final_answer(ambiguous))
        self.assertFalse(self.tool_calls(missing) or self.tool_calls(ambiguous))
        self.assertIn("Springfield, Illinois, United States", self.final_answer(resolved))

    async def test_missing_measurements_skip_calculation_and_advice(self):
        station = controlled_agent(London={"conditions": "Fog", "notes": ["The station omitted temperature and humidity."]})
        async with InMemoryRunner(agent=station) as runner:
            events = await runner.run_debug("London, UK", quiet=True)
        self.assertFalse(self.tool_calls(events))
        answer = self.final_answer(events)
        for value in ("Fog", "omitted temperature and humidity", "Dataset advice is unavailable",
                      "weather.example.test/london"):
            self.assertIn(value, answer)

    async def test_search_failure_reports_error(self):
        async with InMemoryRunner(agent=controlled_agent(London=None)) as runner:
            events = await runner.run_debug("London, UK", quiet=True)
        self.assertFalse(self.tool_calls(events))
        self.assertIn("HTTP 429 RESOURCE_EXHAUSTED", self.final_answer(events))

    async def test_advisor_failure_keeps_observation_and_conversion(self):
        station = controlled_agent(London={
            "temperature_celsius": 10, "humidity_percent": 72, "conditions": "Rain",
        })
        with patch.object(advice, "DATASET_PATH", Path("missing-weather-dataset.json")):
            async with InMemoryRunner(agent=station) as runner:
                events = await runner.run_debug("London, UK", quiet=True)
        answer = self.final_answer(events)
        for value in ("10 °C", "50 °F", "72%", "weather.example.test/london", "dataset could not be read"):
            self.assertIn(value, answer)

    async def test_station_path_passes_observation_to_converter_and_advisor(self):
        observed_at = datetime.now(timezone.utc).replace(microsecond=0)
        original_client = httpx.AsyncClient

        def fixture(request):
            if request.url.host == "geocoding-api.open-meteo.com":
                self.assertEqual(request.url.params["name"], "London")
                return httpx.Response(200, json={"results": [{
                    "name": "London", "country": "United Kingdom", "latitude": 51.5, "longitude": -0.12,
                }]})
            self.assertEqual(request.url.host, "aviationweather.gov")
            self.assertIn("bbox", request.url.params)
            return httpx.Response(200, json=[{
                "icaoId": "EGLL", "name": "Heathrow", "lat": 51.47, "lon": -0.45,
                "obsTime": observed_at.timestamp(), "temp": 10, "dewp": 8, "wxString": "-RA",
            }])

        model = StationFixture(model="gemini-3.5-flash-lite")
        agent = build_agent(researcher=station_researcher(model), location_resolver=location_fixture)
        with patch(
            "weather_assistant.stations.httpx.AsyncClient",
            side_effect=lambda **kwargs: original_client(transport=httpx.MockTransport(fixture), **kwargs),
        ):
            async with InMemoryRunner(agent=agent) as runner:
                events = await runner.run_debug("London, UK", quiet=True)
                repeated = await runner.run_debug("Check London again.", quiet=True)

        expected = ["read_station_observation", "convert_temperature", "select_advice"]
        for result in (events, repeated):
            self.assertEqual([name for _, name, _ in self.tool_calls(result)], expected)
        self.assertEqual(model.calls, 2)
        answer = self.final_answer(events)
        for value in ("10 °C", "50 °F", "283.15 K", "87.4% (estimated from dew point)", "Rain", "Heathrow",
                      observed_at.isoformat(), "ids=EGLL", "waterproof jacket"):
            self.assertIn(value, answer)

    async def test_station_research_ignores_model_prose_without_a_tool_result(self):
        model = StationFixture(model="gemini-3.5-flash-lite", skip_lookup=True)
        agent = build_agent(
            researcher=station_researcher(model), location_resolver=location_fixture, dataset_only=True,
        )
        async with InMemoryRunner(agent=agent) as runner:
            events = await runner.run_debug("London, UK", quiet=True)

        self.assertFalse(self.tool_calls(events))
        answer = self.final_answer(events)
        self.assertIn("did not retrieve a station observation", answer)
        self.assertIn("Dataset advice is unavailable", answer)
        self.assertNotIn("42", answer)

    async def test_clothing_suggestions_use_observations_or_season_as_available(self):
        agent = controlled_agent(
            dataset_only=False,
            London=None,
            Sydney={"temperature_celsius": 24, "humidity_percent": 47, "conditions": "Overcast"},
            Springfield={"temperature_celsius": 10, "humidity_percent": 72, "conditions": "Rain"},
        )
        generate = AsyncMock(side_effect=[
            SimpleNamespace(text="A coat and layers may be useful in London at this time of year."),
            SimpleNamespace(text="Wear a breathable shirt and carry a light layer."),
        ])
        with patch.object(advice, "genai") as genai:
            genai.Client.return_value.aio.__aenter__.return_value.models.generate_content = generate
            async with InMemoryRunner(agent=agent) as runner:
                london = self.final_answer(await runner.run_debug("London, UK", quiet=True))
                sydney = self.final_answer(await runner.run_debug("Now check Sydney, Australia.", quiet=True))
                await runner.run_debug("Springfield", quiet=True)
                springfield = self.final_answer(await runner.run_debug("Illinois", quiet=True))

        self.assertIn("Conditions today may differ", london)
        self.assertIn("A coat and layers may be useful", london)
        self.assertIn("Air temperature** Unavailable", london)
        self.assertIn("This suggestion uses the reported observation.", sydney)
        self.assertIn("Wear a breathable shirt", sydney)
        self.assertIn("waterproof jacket", springfield)
        self.assertNotIn("Clothing suggestion", springfield)

        london_input, sydney_input = [json.loads(call.kwargs["contents"]) for call in generate.await_args_list]
        self.assertEqual(london_input["location"]["city"], "London")
        self.assertIsNone(london_input["temperature_celsius"])
        self.assertTrue(london_input["date_utc"])
        self.assertEqual(sydney_input["temperature_celsius"], 24)
        self.assertEqual(sydney_input["conditions"], "Overcast")

    async def test_clothing_suggestion_still_available_if_gemini_fails(self):
        agent = controlled_agent(dataset_only=False, London={"conditions": "Fog"})
        with patch.object(advice, "genai") as genai:
            client = genai.Client.return_value.aio.__aenter__.return_value
            client.models.generate_content = AsyncMock(side_effect=ClientError(429, {
                "error": {"code": 429, "status": "RESOURCE_EXHAUSTED"},
            }))
            async with InMemoryRunner(agent=agent) as runner:
                answer = self.final_answer(await runner.run_debug("London, UK", quiet=True))

        self.assertIn("Location-specific suggestions are unavailable", answer)
        self.assertIn("Wear layers you can add or remove", answer)
