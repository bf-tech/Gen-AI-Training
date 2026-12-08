import os

from google.adk.agents.llm_agent import Agent
from google.adk.code_executors import BuiltInCodeExecutor


root_agent = Agent(
    model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
    name='code_exec_agent',
    description="An agent that can write and execute Python code.",
    instruction="""You are a helpful assistant that can write and execute Python code.
    When given a mathematical problem, data analysis task, or any computation,
    execute Python code to solve it and explain the result.
    If code execution fails, report the failure.""",
    code_executor=BuiltInCodeExecutor(),
)
