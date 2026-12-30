# AI Test Agent Lab

AI-assisted testing practice lab by a software tester with 8+ years in
mobile system, modem, HarmonyOS app and SoC/PCIe driver testing, now
moving into test development and AI test development.

Three workflows, one principle: **AI drafts, humans decide.** Everything
runs locally with **no API key** by default; DeepSeek (OpenAI-compatible)
is an explicit opt-in.

[中文说明](README.zh-CN.md)

## The three workflows

### 1. Test-case generation agent

Requirement Markdown → test points → structured cases (JSON/YAML) →
recorded human review with adoption-rate statistics.

- Built-in example requirements (genericised): WeChat Work check-in,
  ERP orders, e-commerce checkout — `examples/requirements/`
- Deterministic rule/mock generator by default; optional LangChain
  adapter (`langchain_adapter.py`) drafts cases with a real model
- Review gate: accepted / revised / rejected with reasons
  (`examples/review/review_records.yaml`, sample adoption rate 75%)

### 2. Intelligent API testing

OpenAPI/Swagger JSON → assertion plan → execution against a local mock
Petstore service.

- Spec parsing and per-operation assertion planning (`openapi_tools.py`)
- Mock Petstore: CRUD, `api_key` auth, documented 4xx errors, a flaky
  endpoint for retry verification, request-log analysis report

### 3. LLM evaluation

Prompt regression dataset (YAML, 10 cases) with three-layer assertions:
protocol (shape/usage/latency), content (required/forbidden fragments,
JSON keys), quality (refusal correctness, substance, repeat consistency).
Runs against a deterministic mock LLM (chat completions, SSE streaming,
auth, usage accounting) or a real model.

Web/App agent practice notes (Playwright-MCP page parsing → Page Object
→ assertions, Xueqiu app/Appium exploration, OpenCode workflow):
[docs/playwright-mcp-and-app-agent.md](docs/playwright-mcp-and-app-agent.md)

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
pytest
```

Try the workflows:

```bash
ai-test-agent-lab generate-cases examples/requirements/wechat-checkin.md --out cases.yaml
ai-test-agent-lab openapi-plan examples/openapi/petstore.json
ai-test-agent-lab review-summary examples/review/review_records.yaml
ai-test-agent-lab evaluate examples/prompts/regression.yaml
```

## Use DeepSeek (optional)

```bash
export LLM_BASE_URL=https://api.deepseek.com/v1
export LLM_API_KEY=<your-key>        # placeholder only; never commit a real key
export LLM_MODEL=deepseek-chat
ai-test-agent-lab evaluate examples/prompts/regression.yaml --real
```

LangChain drafting (optional extras):

```bash
pip install -e ".[langchain]"
```

## How this maps to the author's background

| Lab workflow | Author's practice |
|---|---|
| Case generation + review | Business case-generation practice: WeChat Work check-in, ERP, e-commerce |
| Intelligent API testing | Petstore API automation practice; [server-api-test-automation](https://github.com/lingdong2018/server-api-test-automation) |
| Web/App agents | Playwright-MCP, Xueqiu app exploration, Appium/Hypium in HarmonyOS app testing |
| LLM evaluation | Prompt engineering, structured output, DeepSeek, LangChain, OpenCode |

## Boundaries

Personal open-source practice. Example requirements are genericised
rewrites, not company projects; no company code or data is included.
Areas not yet practised (Dify, Coze, local model deployment, GraphRAG,
multi-agent systems) are intentionally not claimed.

## License

MIT
