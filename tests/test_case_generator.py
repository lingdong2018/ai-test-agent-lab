import json

import yaml

from ai_test_agent_lab.case_generator import (
    export_cases,
    generate_from_file,
    parse_requirement_markdown,
)
from ai_test_agent_lab.review import load_review_records, summarize_reviews


def test_parse_requirement_extracts_modules_and_points(examples):
    text = (examples / "requirements" / "wechat-checkin.md").read_text(encoding="utf-8")
    points = parse_requirement_markdown(text)
    assert len(points) == 7
    assert {p.module for p in points} == {"打卡规则", "补卡与审批"}


def test_generate_cases_structure_and_classification(examples):
    cases = generate_from_file(examples / "requirements" / "erp-order.md", prefix="ERP")
    assert cases[0].id == "ERP-001"
    assert all(c.steps and c.expected and c.source for c in cases)
    types = {c.type for c in cases}
    assert "boundary" in types  # 超过库存 / 超过10万元
    assert "exception" in types  # 为空 / 失败


def test_all_example_requirements_generate_cases(examples):
    for name in ("wechat-checkin.md", "erp-order.md", "ecommerce-checkout.md"):
        cases = generate_from_file(examples / "requirements" / name)
        assert len(cases) >= 6, name


def test_export_cases_json_and_yaml(examples, tmp_path):
    cases = generate_from_file(examples / "requirements" / "ecommerce-checkout.md")
    json_path = export_cases(cases, tmp_path / "cases.json")
    yaml_path = export_cases(cases, tmp_path / "cases.yaml")
    assert json.loads(json_path.read_text(encoding="utf-8"))[0]["id"] == "TC-001"
    assert yaml.safe_load(yaml_path.read_text(encoding="utf-8"))[0]["module"]


def test_review_summary_adoption_rate(examples):
    records = load_review_records(examples / "review" / "review_records.yaml")
    summary = summarize_reviews(records)
    assert summary["total"] == 8
    assert summary["accepted"] == 4
    assert summary["revised"] == 2
    assert summary["rejected"] == 2
    assert summary["adoption_rate"] == 0.75
    assert summary["rejection_reasons"] == {"与 TC-001 重复": 1, "预期结果不可验证": 1}
