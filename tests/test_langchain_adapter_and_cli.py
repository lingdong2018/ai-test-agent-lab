import json

import pytest

from ai_test_agent_lab.cli import main
from ai_test_agent_lab.langchain_adapter import build_chat_model, draft_cases_with_llm


class FakeLLM:
    """LangChain-style invoke() double; no network, no API key."""

    def invoke(self, prompt: str):
        assert "企业微信打卡" in prompt

        class Response:
            content = json.dumps(
                [
                    {
                        "id": "AI-001",
                        "title": "定位范围外打卡被拦截",
                        "module": "打卡规则",
                        "type": "exception",
                        "priority": "P0",
                        "preconditions": ["员工已登录"],
                        "steps": ["在定位范围外点击打卡"],
                        "expected": "系统提示定位异常，不生成考勤记录",
                    }
                ],
                ensure_ascii=False,
            )

        return Response()


def test_draft_cases_with_fake_llm():
    cases = draft_cases_with_llm(FakeLLM(), "企业微信打卡必须校验定位范围")
    assert cases[0]["id"] == "AI-001"
    assert cases[0]["type"] == "exception"


def test_draft_cases_rejects_malformed_output():
    class BadLLM:
        def invoke(self, prompt):
            return "not json"

    with pytest.raises(json.JSONDecodeError):
        draft_cases_with_llm(BadLLM(), "需求")


def test_build_chat_model_requires_extras_or_works():
    try:
        model = build_chat_model()
    except RuntimeError as error:
        assert "extras" in str(error)
    else:  # langchain installed in this environment
        assert model is not None


def test_cli_generate_and_review(examples, tmp_path, capsys):
    out = tmp_path / "cases.yaml"
    assert main(
        ["generate-cases", str(examples / "requirements" / "wechat-checkin.md"), "--out", str(out)]
    ) == 0
    assert out.exists()
    assert main(["review-summary", str(examples / "review" / "review_records.yaml")]) == 0
    assert "adoption_rate" in capsys.readouterr().out


def test_cli_evaluate_against_mock(examples, capsys):
    assert main(["evaluate", str(examples / "prompts" / "regression.yaml")]) == 0
    assert '"pass_rate": 1.0' in capsys.readouterr().out
