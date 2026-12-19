"""Agents SDK adapter for ordered tool plans and constrained local MLX decisions."""

import asyncio
import json
import uuid
from functools import lru_cache

from agents import (
    Agent,
    Model,
    ModelResponse,
    Runner,
    Usage,
    function_tool,
    set_tracing_disabled,
)
from openai.types.responses import (
    ResponseFunctionToolCall,
    ResponseOutputMessage,
    ResponseOutputText,
)
from paths import local_file


@lru_cache(maxsize=1)
def brain():
    from mlx_lm import load

    return load(str(local_file("STAT_FILM_BRAIN", directory=True)))


def choose(question, options):
    """Decode one letter only. Free text and remote metadata never become tool arguments."""
    if len(options) == 1:
        return 0
    import mlx.core as mx

    model, tok = brain()
    labels = "ABCDEFG"[: len(options)]
    prompt = (
        question
        + "\n"
        + "\n".join(
            k + ") " + json.dumps(o, ensure_ascii=False)
            for k, o in zip(labels, options)
        )
        + "\nAnswer with one letter."
    )
    ids = tok.apply_chat_template(
        [dict(role="user", content=prompt)],
        tokenize=True,
        add_generation_prompt=True,
        enable_thinking=False,
    )
    tokens = [tok.encode(k, add_special_tokens=False)[0] for k in labels]
    return int(mx.argmax(model(mx.array([ids]))[0, -1, tokens]).item())


class Plan(Model):
    """Advance only after the SDK returns each required tool result."""

    async def get_response(
        self, system_instructions, input, model_settings, tools, *args, **kwargs
    ):
        done = (
            [i for i in input if i.get("type") == "function_call_output"]
            if isinstance(input, list)
            else []
        )
        if len(done) < len(tools):
            tool = tools[len(done)]
            params = tool.params_json_schema["properties"]
            arguments = {}
            if "input" in params:
                arguments["input"] = tool.description
            if "index" in params:
                options = json.loads(done[-1]["output"])
                arguments["index"] = choose(system_instructions, options)
            item = ResponseFunctionToolCall(
                type="function_call",
                name=tool.name,
                arguments=json.dumps(arguments),
                call_id=uuid.uuid4().hex,
            )
        else:
            item = ResponseOutputMessage(
                type="message",
                id=uuid.uuid4().hex,
                status="completed",
                role="assistant",
                content=[
                    ResponseOutputText(
                        type="output_text", text="completed", annotations=[]
                    )
                ],
            )
        return ModelResponse(output=[item], usage=Usage(), response_id=None)

    def stream_response(self, *args, **kwargs):
        raise NotImplementedError("Batch production only")


def specialist(role, instructions, actions, record):
    def wrap(fn):
        def run():
            return json.dumps(fn())

        def select(index: int):
            return json.dumps(fn(index))

        import inspect

        action = select if inspect.signature(fn).parameters else run
        return function_tool(
            action,
            name_override=fn.__name__,
            description_override=fn.__name__.replace("_", " "),
            failure_error_function=None,
        )

    tools = [wrap(fn) for fn in actions]
    record[role] = [t.name for t in tools]
    return Agent(
        name=role, instructions=instructions, model=Plan(), tools=tools
    ).as_tool(role, instructions, failure_error_function=None)


def produce(team):
    set_tracing_disabled(True)
    director = Agent(
        name="producer",
        instructions="Run each dependency once. Stop on failure.",
        model=Plan(),
        tools=team,
    )
    asyncio.run(Runner.run(director, "Produce a review cut", max_turns=len(team) + 2))
