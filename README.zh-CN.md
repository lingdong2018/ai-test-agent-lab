# AI 测试智能体实验室

作者有 8 年以上手机系统、Modem、鸿蒙 APP 与 SoC/PCIe 驱动测试经验，
正在向测试开发与 AI 测试开发方向发展。本仓库是个人开源实践。

三条工作流，一个原则：**AI 起草、人工把关。** 默认本地运行、
**无需任何 API key**；DeepSeek（OpenAI 兼容接口）为可选接入。

[English](README.md)

## 三件套

### 1. 用例生成智能体

需求 Markdown → 测试点 → 结构化用例（JSON/YAML）→ 人工评审记录与
采纳率统计。

- 内置示例需求（通用化改写）：企业微信打卡、ERP 订单、电商下单，
  见 `examples/requirements/`
- 默认规则/mock 生成器确定性运行；可选 LangChain 适配层用真实模型起草
- 评审门禁：accepted / revised / rejected 及拒绝原因，示例采纳率 75%

### 2. 接口智能化测试

OpenAPI/Swagger JSON → 断言计划 → 对本地 mock 宠物商店服务执行。

- 规格解析与逐接口断言规划（`openapi_tools.py`）
- Mock 宠物商店：CRUD、`api_key` 鉴权、文档化 4xx 异常、flaky 接口
  验证自动重试、请求日志分析报告

### 3. 大模型评测

提示词回归数据集（YAML，10 条）+ 三层断言：协议层（结构/用量/延迟）、
内容层（必含/禁用片段、JSON 结构）、质量层（拒答正确性、内容充实度、
重复调用一致性）。可跑本地 mock LLM（chat completions、SSE 流式、
鉴权、usage 统计），也可接真实模型。

Web/App 智能体实践总结（Playwright-MCP 页面解析 → Page Object → 断言、
雪球 App/Appium 探索、OpenCode 用法）：
[docs/playwright-mcp-and-app-agent.md](docs/playwright-mcp-and-app-agent.md)

## 快速运行

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
pytest
```

试运行三条工作流：

```bash
ai-test-agent-lab generate-cases examples/requirements/wechat-checkin.md --out cases.yaml
ai-test-agent-lab openapi-plan examples/openapi/petstore.json
ai-test-agent-lab review-summary examples/review/review_records.yaml
ai-test-agent-lab evaluate examples/prompts/regression.yaml
```

## 接入 DeepSeek（可选）

```bash
export LLM_BASE_URL=https://api.deepseek.com/v1
export LLM_API_KEY=<your-key>        # 仅占位符，切勿把真实 key 提交到仓库
export LLM_MODEL=deepseek-chat
ai-test-agent-lab evaluate examples/prompts/regression.yaml --real
```

LangChain 起草（可选 extras）：

```bash
pip install -e ".[langchain]"
```

## 与作者背景的对应关系

| 实验室工作流 | 作者实践 |
|---|---|
| 用例生成与评审 | 企业微信打卡、ERP、电商业务用例生成实战 |
| 接口智能化测试 | 宠物商店接口自动化实战；[server-api-test-automation](https://github.com/lingdong2018/server-api-test-automation) |
| Web/App 智能体 | Playwright-MCP、雪球 App 探索、鸿蒙 APP 的 Appium/Hypium |
| 大模型评测 | 提示词工程、结构化输出、DeepSeek、LangChain、OpenCode |

## 边界

个人开源实践。示例需求为通用化改写，不是公司项目；不含任何公司
代码或数据。尚未实践的方向（Dify、Coze、本地模型部署、GraphRAG、
多智能体）不在本仓库与简历中声称掌握。

## 许可证

MIT
