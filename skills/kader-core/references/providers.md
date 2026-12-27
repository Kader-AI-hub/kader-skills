# Providers Reference

Kader talks to LLMs through `kader.providers`. Every provider implements the
same interface: `invoke()`, `stream()`, `ainvoke()` over a list of `Message`.

## Table of contents

- [Message helpers](#message-helpers)
- [Provider classes](#provider-classes)
- [Reasoning / thinking effort](#reasoning--thinking-effort)
- [Model catalog](#model-catalog)
- [Endpoint overrides and pricing](#endpoint-overrides-and-pricing)

## Message helpers

```python
from kader.providers import Message

messages = [
    Message.system("You are a helpful assistant."),
    Message.user("What is Python?"),
    Message.assistant("Python is a programming language."),
]
```

## Provider classes

| Provider | Backing | Key constructor params |
|---|---|---|
| `OllamaProvider` | local Ollama | `model` (required), `host` (`http://localhost:11434`), `api_key` (Ollama Cloud, or `OLLAMA_API_KEY`), `default_config: ModelConfig` |
| `GoogleProvider` | Google GenAI SDK | `model` (required), `api_key` (or `GEMINI_API_KEY` / `GOOGLE_API_KEY`), `default_config: ModelConfig` (set `temperature`, `max_tokens` here) |
| `AnthropicProvider` | Anthropic SDK | `model` (required), `api_key` (or `ANTHROPIC_API_KEY`), `default_config: ModelConfig` |
| `MistralProvider` | Mistral SDK | `model` (required), `api_key` (or `MISTRAL_API_KEY`), `default_config: ModelConfig` |
| `OpenAICompatibleProvider` | OpenAI wire API | `model` (required), `provider_config: OpenAIProviderConfig` (holds `api_key`, `base_url`, `timeout`, `max_retries`), `default_config: ModelConfig` |

None of the providers take `temperature`/`max_tokens` or `base_url`/`timeout`
directly (except Ollama's `host`): sampling settings go in
`default_config=ModelConfig(...)`, and OpenAI-compatible endpoint settings go
in `provider_config=OpenAIProviderConfig(...)`.

`OpenAICompatibleProvider` backs every OpenAI-compatible endpoint: `openai`,
`moonshot`, `zai`, `openrouter`, `opencode`, `opencode_go`, `groq` (see the
factory table
below).

```python
from kader.providers import (
    GoogleProvider,
    Message,
    ModelConfig,
    OllamaProvider,
)

provider = OllamaProvider(model="llama3.2", host="http://localhost:11434")
response = provider.invoke([Message.user("Hello!")])
print(response.content)

# Sampling defaults via ModelConfig
gemini = GoogleProvider(
    model="gemini-2.0-flash",
    default_config=ModelConfig(temperature=0.7, max_tokens=2048),
)

# Streaming
for chunk in provider.stream(messages):
    print(chunk.content, end="", flush=True)

# Async
response = await provider.ainvoke(messages)
```

```python
import os
from kader.providers import OpenAICompatibleProvider, OpenAIProviderConfig

# Direct OpenAI-compatible construction: base_url goes inside provider_config
groq = OpenAICompatibleProvider(
    model="llama-3.3-70b-versatile",
    provider_config=OpenAIProviderConfig(
        api_key=os.environ["GROQ_API_KEY"],
        base_url="https://api.groq.com/openai/v1",
    ),
)
```

### Provider factory

`LLMProviderFactory` maps a short provider name to a class — this is the
`provider:` half of the `provider:model` format used in settings and YAML:

| Name | Class |
|---|---|
| `ollama` | `OllamaProvider` |
| `google` | `GoogleProvider` |
| `mistral` | `MistralProvider` |
| `anthropic` | `AnthropicProvider` |
| `openai`, `moonshot`, `zai`, `openrouter`, `opencode`, `opencode_go`, `groq` | `OpenAICompatibleProvider` |

Default provider is `ollama`.

```python
from kader.providers import LLMProviderFactory

provider = LLMProviderFactory.create_provider("google:gemini-2.0-flash")
# Resolves the endpoint and GROQ_API_KEY from the environment automatically:
groq = LLMProviderFactory.create_provider("groq:llama-3.3-70b-versatile")
```

## Reasoning / thinking effort

Every provider accepts one effort vocabulary on `ModelConfig`; each provider
translates it to its own dialect:

```python
from kader.providers import Message, ModelConfig

config = ModelConfig(reasoning_effort="high")
response = provider.invoke([Message.user("Refactor this module")], config=config)

# Or as the provider-wide default (key resolves from OPENAI_API_KEY env)
provider = OpenAICompatibleProvider(
    model="gpt-6.3-astra",
    default_config=ModelConfig(reasoning_effort="medium"),
)
```

Accepted values (`ReasoningEffort`), least → most compute:
`none` · `minimal` · `low` · `medium` · `high` · `xhigh` · `max`

| Provider | Parameter sent | Notes |
|---|---|---|
| OpenAI / OpenAI-compatible | `reasoning_effort` | Only sent for models registered as reasoning |
| Z.ai (GLM) | `reasoning_effort` + `thinking: {type: enabled}` | Thinking cannot be disabled |
| OpenRouter | `reasoning: {effort}` | Normalised per upstream model |
| DeepSeek | `reasoning_effort` + `thinking: {type: enabled}` | Effort defaults to `high` |
| Anthropic (adaptive) | `thinking: {type: adaptive}` + `output_config.effort` | `budget_tokens` deprecated there |
| Anthropic (legacy) | `thinking: {type: enabled, budget_tokens}` | Set `ModelConfig.thinking_budget`; effort ignored |
| Google Gemini | `thinking_config.thinking_level` | `xhigh` clamps to `high` on current SDK |
| Ollama | `think` | `none` → `false`; `xhigh`/`max` → `high` |
| Mistral | *(not sent)* | Pinned SDK does not expose it |

**Clamp + warn:** unsupported levels never break a run — Kader maps to the
nearest supported level (preferring the cheaper side) and logs a warning.

```python
from kader.providers import resolve_effort

resolve_effort("xhigh", supported=["low", "medium", "high"])  # -> "high"
resolve_effort("medium", supported=["low", "high"])           # -> "low" (cheaper side)
```

The thinking trace comes back on the response:

```python
print(response.reasoning_content)  # None when the model returned no thoughts
```

Thinking tokens are billed as output; `Usage.reasoning_tokens`,
`Usage.cached_tokens` and `Usage.cache_write_tokens` carry the detail where
the provider reports it.

## Model catalog

`kader.providers.model_catalog` is a static registry of what Kader knows per
model: context window, effort ladder, default level, thinking-always-on flag,
agentic (tool-calling) flag, plus `source` and `verified` date. It works with
no API key; live listings still come from the providers.

```python
from kader.providers import get_spec, list_agentic_models, LLMProviderFactory

spec = get_spec("anthropic", "claude-sonnet-5-5-20260928")
spec.effort_levels        # ("low", "medium", "high", "xhigh", "max")
spec.default_effort       # "high"
spec.thinking_always_on   # True
spec.agentic              # True

list_agentic_models("google")
LLMProviderFactory.get_flat_agentic_models()   # ["openai:gpt-6.3-astra", ...]
LLMProviderFactory.is_agentic_model("zai:glm-5.3")
```

## Endpoint overrides and pricing

- OpenAI-compatible endpoints accept `<PROVIDER>_BASE_URL` env vars, e.g.
  `MOONSHOT_BASE_URL=https://api.moonshot.ai/v1`.
- Rate cards live in `kader.providers.model_catalog` (refreshed December 2026,
  incl. cache and long-context tiers). Use `find_pricing(table, model)` for
  exact-then-prefix lookup.
- OpenCode Go is a subscription bundle: usage reports at zero cost and never
  falls through to another provider's price.
