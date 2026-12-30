"""Requirement document -> test points -> structured test cases.

The default generator is deterministic and rule based, so the whole lab runs
without any API key. An LLM (DeepSeek via the OpenAI-compatible API, or
LangChain) can replace the drafting step; human review stays in the loop
either way. See :mod:`ai_test_agent_lab.review`.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

import yaml

# Lines containing these markers are treated as testable requirements.
REQUIREMENT_MARKERS = ("必须", "支持", "应该", "不能", "校验", "当", "如果", "限制", "提示")
BOUNDARY_MARKERS = ("最多", "最少", "超过", "以内", "范围", "长度", "次数", "超时")
EXCEPTION_MARKERS = ("失败", "异常", "错误", "拒绝", "无效", "为空", "重复")


@dataclass
class TestPoint:
    module: str
    text: str


@dataclass
class TestCase:
    id: str
    title: str
    module: str
    type: str  # functional | boundary | exception
    priority: str  # P0 | P1 | P2
    preconditions: list[str] = field(default_factory=list)
    steps: list[str] = field(default_factory=list)
    expected: str = ""
    source: str = ""


def parse_requirement_markdown(text: str) -> list[TestPoint]:
    """Extract test points from a Markdown requirement document.

    Headings become modules; bullet/numbered lines containing a requirement
    marker become test points.
    """
    points: list[TestPoint] = []
    module = "默认模块"
    for raw in text.splitlines():
        line = raw.strip()
        heading = re.match(r"^#{1,6}\s+(.*)", line)
        if heading:
            module = heading.group(1).strip()
            continue
        item = re.match(r"^(?:[-*+]|\d+[.)])\s+(.*)", line)
        content = item.group(1).strip() if item else ""
        if content and any(marker in content for marker in REQUIREMENT_MARKERS):
            points.append(TestPoint(module=module, text=content))
    return points


def _classify(text: str) -> tuple[str, str]:
    if any(marker in text for marker in EXCEPTION_MARKERS):
        return "exception", "P1"
    if any(marker in text for marker in BOUNDARY_MARKERS):
        return "boundary", "P1"
    return "functional", "P0"


def generate_cases(points: list[TestPoint], prefix: str = "TC") -> list[TestCase]:
    """Draft one structured case per test point (rule/mock generator)."""
    cases: list[TestCase] = []
    for index, point in enumerate(points, start=1):
        case_type, priority = _classify(point.text)
        title = re.sub(r"[。；;]+$", "", point.text)
        if len(title) > 40:
            title = title[:40] + "…"
        cases.append(
            TestCase(
                id=f"{prefix}-{index:03d}",
                title=f"验证：{title}",
                module=point.module,
                type=case_type,
                priority=priority,
                preconditions=["测试环境可用，测试账号已登录"],
                steps=[
                    f"进入「{point.module}」相关功能",
                    f"按需求执行：{point.text}",
                    "观察页面提示、状态变化与数据落库情况",
                ],
                expected=f"系统行为符合需求：{point.text}",
                source=point.text,
            )
        )
    return cases


def cases_to_dicts(cases: list[TestCase]) -> list[dict]:
    return [asdict(case) for case in cases]


def export_cases(cases: list[TestCase], path: str | Path) -> Path:
    """Export cases as JSON or YAML, chosen by file suffix."""
    path = Path(path)
    data = cases_to_dicts(cases)
    if path.suffix.lower() in {".yaml", ".yml"}:
        path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    else:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def generate_from_file(requirement_path: str | Path, prefix: str = "TC") -> list[TestCase]:
    text = Path(requirement_path).read_text(encoding="utf-8")
    return generate_cases(parse_requirement_markdown(text), prefix=prefix)
