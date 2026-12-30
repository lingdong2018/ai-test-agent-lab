"""Optional LangChain adapter for LLM-drafted test cases.

LangChain is an extras dependency: the core lab and its tests run without
it. When installed, ``build_chat_model`` wires DeepSeek (OpenAI-compatible)
through ``langchain_openai.ChatOpenAI``; ``draft_cases_with_llm`` accepts
any object with an ``invoke`` method, so tests use a fake model.
"""

from __future__ import annotations

import json
import os

CASE_DRAFT_PROMPT = """你是资深测试工程师。基于下面的需求，输出结构化测试用例 JSON 数组，
每条包含 id、title、module、type(functional/boundary/exception)、priority(P0/P1/P2)、
preconditions、steps、expected。只输出 JSON，不要解释。

需求：
{requirement}
"""


def build_chat_model(model: str | None = None, temperature: float = 0.0):
    """Create a LangChain chat model for DeepSeek; requires the extras."""
    try:
        from langchain_openai import ChatOpenAI
    except ImportError as error:
        raise RuntimeError(
            "LangChain extras not installed. Run: pip install 'ai-test-agent-lab[langchain]'"
        ) from error
    return ChatOpenAI(
        model=model or os.getenv("LLM_MODEL", "deepseek-chat"),
        base_url=os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1"),
        api_key=os.getenv("LLM_API_KEY"),  # read from env, never hard-coded
        temperature=temperature,
    )


def _content_of(response) -> str:
    content = getattr(response, "content", response)
    return content if isinstance(content, str) else str(content)


def draft_cases_with_llm(llm, requirement: str) -> list[dict]:
    """Ask an LLM (LangChain-style ``invoke``) to draft cases; parse JSON."""
    response = llm.invoke(CASE_DRAFT_PROMPT.format(requirement=requirement))
    text = _content_of(response).strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text.removeprefix("json").strip()
    cases = json.loads(text)
    if not isinstance(cases, list):
        raise ValueError("LLM draft is not a JSON array")
    for case in cases:
        for key in ("id", "title", "expected"):
            if key not in case:
                raise ValueError(f"drafted case missing {key}: {case!r}")
    return cases
