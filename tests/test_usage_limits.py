"""Exercise usage-limit enforcement with PydanticAI's real agent runtime."""

import unittest

from pydantic_ai import Agent
from pydantic_ai.exceptions import UsageLimitExceeded
from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart
from pydantic_ai.models.function import FunctionModel
from pydantic_ai.usage import RequestUsage, UsageLimits


class PydanticAIUsageLimitTests(unittest.IsolatedAsyncioTestCase):
    async def test_request_limit_stops_before_a_followup_model_request(self) -> None:
        model_requests = 0
        executed_tools = []

        async def record_tool(value: str) -> str:
            executed_tools.append(value)
            return value

        def respond(_messages, _info):
            nonlocal model_requests
            model_requests += 1
            return ModelResponse(
                parts=[
                    ToolCallPart(
                        "record_tool",
                        {"value": "called"},
                        tool_call_id="tool-call-1",
                    )
                ]
            )

        agent = Agent(FunctionModel(respond), tools=[record_tool])

        with self.assertRaises(UsageLimitExceeded):
            await agent.run("Run the tool", usage_limits=UsageLimits(request_limit=1))

        self.assertEqual(model_requests, 1)
        self.assertEqual(executed_tools, ["called"])

    async def test_tool_call_limit_stops_before_tool_execution(self) -> None:
        executed_tools = []

        async def record_tool(value: str) -> str:
            executed_tools.append(value)
            return value

        def respond(_messages, _info):
            return ModelResponse(
                parts=[
                    ToolCallPart(
                        "record_tool",
                        {"value": "called"},
                        tool_call_id="tool-call-1",
                    )
                ]
            )

        agent = Agent(FunctionModel(respond), tools=[record_tool])

        with self.assertRaises(UsageLimitExceeded):
            await agent.run("Run the tool", usage_limits=UsageLimits(tool_calls_limit=0))

        self.assertEqual(executed_tools, [])

    async def test_input_output_and_total_token_limits_are_enforced(self) -> None:
        cases = (
            (UsageLimits(input_tokens_limit=1), 2, 1),
            (UsageLimits(output_tokens_limit=1), 1, 2),
            (UsageLimits(total_tokens_limit=2), 1, 2),
        )

        for usage_limits, input_tokens, output_tokens in cases:
            with self.subTest(usage_limits=usage_limits):
                def respond(_messages, _info):
                    return ModelResponse(
                        parts=[TextPart("done")],
                        usage=RequestUsage(
                            input_tokens=input_tokens,
                            output_tokens=output_tokens,
                        ),
                    )

                agent = Agent(FunctionModel(respond))

                with self.assertRaises(UsageLimitExceeded):
                    await agent.run("Answer", usage_limits=usage_limits)


if __name__ == "__main__":
    unittest.main()
