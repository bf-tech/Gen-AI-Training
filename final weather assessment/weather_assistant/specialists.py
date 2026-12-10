from uuid import uuid4

from google.adk.agents import BaseAgent
from google.adk.events import Event, EventActions
from google.adk.tools import FunctionTool, ToolContext
from google.genai import types

from .advice import select_advice, suggest_clothing


async def run_tool(ctx, tool, args, field):
    """Attach one result to the report and show the call in ADK Events."""
    report = ctx.session.state["temp:report"]
    result = {"status": "missing_data"}
    content = None
    if None not in args.values():
        call_id = uuid4().hex
        call = types.FunctionCall(id=call_id, name=tool.name, args=args)
        yield Event(
            author=ctx.agent.name,
            invocation_id=ctx.invocation_id,
            content=types.Content(role="model", parts=[types.Part(function_call=call)]),
        )
        try:
            result = await tool.run_async(
                args=args, tool_context=ToolContext(ctx, function_call_id=call_id)
            )
        except (OSError, ValueError, RuntimeError, TypeError):
            result = {"status": "error", "message": f"The {tool.name} tool failed."}
        response = types.FunctionResponse(id=call_id, name=tool.name, response=result)
        content = types.Content(role="user", parts=[types.Part(function_response=response)])

    yield Event(
        author=ctx.agent.name,
        invocation_id=ctx.invocation_id,
        content=content,
        actions=EventActions(state_delta={"temp:report": {**report, field: result}}),
    )


class ConverterAgent(BaseAgent):
    tool: FunctionTool

    async def _run_async_impl(self, ctx):
        celsius = ctx.session.state["temp:report"]["temperature_celsius"]
        async for event in run_tool(ctx, self.tool, {"celsius": celsius}, "conversion"):
            yield event


class AdvisorAgent(BaseAgent):
    tool: FunctionTool = FunctionTool(select_advice)
    model: str
    dataset_only: bool = False

    async def _run_async_impl(self, ctx):
        report = ctx.session.state["temp:report"]
        readings = {
            "celsius": report["temperature_celsius"],
            "humidity_percent": report["humidity_percent"],
            "conditions": report["conditions"],
        }
        async for event in run_tool(ctx, self.tool, readings, "advice"):
            yield event

        report = ctx.session.state["temp:report"]
        advice = report["advice"]
        if advice["status"] == "match" or self.dataset_only:
            return

        # Keep seasonal suggestions separate from the measured weather and dataset result.
        suggestion = await suggest_clothing(self.model, report)
        if suggestion:
            if None in readings.values():
                basis = "This is a seasonal estimate for the location. Conditions today may differ."
            else:
                basis = "This suggestion uses the reported observation."
        else:
            basis = "Location-specific suggestions are unavailable."
            suggestion = "Wear layers you can add or remove, and pack a light outer layer."
        result = {**advice, "suggestion": suggestion, "basis": basis}
        yield Event(
            author=self.name,
            invocation_id=ctx.invocation_id,
            actions=EventActions(state_delta={"temp:report": {**report, "advice": result}}),
        )
