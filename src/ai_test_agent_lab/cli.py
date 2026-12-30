"""Command line entry points for the three lab workflows."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .case_generator import export_cases, generate_from_file
from .evaluation import load_dataset, run_evaluation
from .llm_client import LLMClient
from .mock_llm import MockLLMServer
from .openapi_tools import build_test_plan, load_spec
from .review import load_review_records, summarize_reviews


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ai-test-agent-lab")
    sub = parser.add_subparsers(dest="command", required=True)

    gen = sub.add_parser("generate-cases", help="requirement Markdown -> structured cases")
    gen.add_argument("requirement")
    gen.add_argument("--out", default="cases.yaml")
    gen.add_argument("--prefix", default="TC")

    plan = sub.add_parser("openapi-plan", help="OpenAPI JSON -> assertion plan")
    plan.add_argument("spec")

    review = sub.add_parser("review-summary", help="human review records -> adoption rate")
    review.add_argument("records")

    evaluate = sub.add_parser("evaluate", help="prompt regression against mock or real LLM")
    evaluate.add_argument("dataset")
    evaluate.add_argument("--real", action="store_true", help="use LLM_* env vars (e.g. DeepSeek)")

    args = parser.parse_args(argv)

    if args.command == "generate-cases":
        cases = generate_from_file(args.requirement, prefix=args.prefix)
        export_cases(cases, Path(args.out))
        print(f"generated {len(cases)} cases -> {args.out}")
    elif args.command == "openapi-plan":
        print(json.dumps(build_test_plan(load_spec(args.spec)), ensure_ascii=False, indent=2))
    elif args.command == "review-summary":
        summary = summarize_reviews(load_review_records(args.records))
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    elif args.command == "evaluate":
        cases = load_dataset(args.dataset)
        if args.real:
            report = run_evaluation(LLMClient(), cases)
        else:
            with MockLLMServer() as server:
                client = LLMClient(base_url=server.base_url, api_key=server.api_key)
                report = run_evaluation(client, cases)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["passed"] == report["total"] else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
