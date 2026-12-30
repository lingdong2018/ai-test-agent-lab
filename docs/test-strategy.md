# Test strategy

## Principle: AI drafts, humans decide

Every workflow in this lab keeps a human quality gate:

- Generated test cases carry their source requirement and go through
  recorded review (accepted / revised / rejected). Adoption rate and
  rejection reasons are tracked, not hidden.
- LLM evaluation never asserts exact wording for open-ended answers.
  It checks protocol shape, required/forbidden content, JSON structure,
  refusal correctness and repeat consistency.
- Retries cover transient failures only (502/503/504, connection
  errors). Assertion failures are reported, never retried away.

## Three-layer assertions for LLM output

| Layer | Question | Examples |
|---|---|---|
| Protocol | Is the response well-formed? | content present, usage accounted, latency budget |
| Content | Does it contain what it must? | required fragments, forbidden fragments, JSON keys |
| Quality | Is it acceptable behaviour? | refusal on harmful prompts, minimum substance, repeat consistency |

## Determinism first

The default mock LLM and rule-based case generator make the whole suite
deterministic and key-free, so CI results are meaningful. Real-model
runs (DeepSeek via `LLM_*` env vars) are an explicit opt-in (`--real`)
and are evaluated with the same dataset and thresholds.
