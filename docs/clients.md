# Client recipes

All clients use the same three values:

| Setting | Value |
| --- | --- |
| Base URL | `http://127.0.0.1:4000/v1` |
| API key | your `LITELLM_MASTER_KEY` |
| Model | `gemini-free-cascade` |

## cURL

```bash
curl http://127.0.0.1:4000/v1/chat/completions \
  -H "Authorization: Bearer sk-local-litellm" \
  -H "Content-Type: application/json" \
  -d '{"model":"gemini-free-cascade","messages":[{"role":"user","content":"Ping"}]}'
```

Streaming:

```bash
curl -N http://127.0.0.1:4000/v1/chat/completions \
  -H "Authorization: Bearer sk-local-litellm" \
  -H "Content-Type: application/json" \
  -d '{"model":"gemini-free-cascade","stream":true,"messages":[{"role":"user","content":"Count to five"}]}'
```

## OpenAI Python

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:4000/v1",
    api_key="sk-local-litellm",
)

response = client.chat.completions.create(
    model="gemini-free-cascade",
    messages=[{"role": "user", "content": "Write a haiku about caching."}],
)
print(response.choices[0].message.content)
```

Streaming:

```python
stream = client.chat.completions.create(
    model="gemini-free-cascade",
    messages=[{"role": "user", "content": "Count to five."}],
    stream=True,
)
for chunk in stream:
    print(chunk.choices[0].delta.content or "", end="")
```

## OpenAI JavaScript / TypeScript

```ts
import OpenAI from "openai";

const client = new OpenAI({
  baseURL: "http://127.0.0.1:4000/v1",
  apiKey: "sk-local-litellm",
});

const response = await client.chat.completions.create({
  model: "gemini-free-cascade",
  messages: [{ role: "user", content: "Ping" }],
});

console.log(response.choices[0].message.content);
```

## LangChain

```python
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    base_url="http://127.0.0.1:4000/v1",
    api_key="sk-local-litellm",
    model="gemini-free-cascade",
    temperature=0,
)
print(llm.invoke("Explain exponential backoff in one sentence.").content)
```

## Continue

Add a model to your Continue configuration:

```yaml
models:
  - name: Gemini Cascade
    provider: openai
    model: gemini-free-cascade
    apiBase: http://127.0.0.1:4000/v1
    apiKey: sk-local-litellm
    roles:
      - chat
      - edit
```

## OpenCode

```jsonc
{
  "model": "litellm/gemini-free-cascade",
  "provider": {
    "litellm": {
      "npm": "@ai-sdk/openai-compatible",
      "name": "LiteLLM (Gemini Free Cascade)",
      "options": {
        "baseURL": "http://127.0.0.1:4000/v1",
        "apiKey": "sk-local-litellm"
      },
      "models": {
        "gemini-free-cascade": {
          "name": "Gemini Cascade"
        }
      }
    }
  }
}
```

The full example lives in
[`examples/opencode.jsonc`](https://github.com/wwewtech/litellm-gemini-cascade/blob/main/examples/opencode.jsonc).

## Cline

Open Cline's **Settings → API Configuration**, choose **OpenAI Compatible** as
the API provider, and enter these values:

| Cline setting | Value |
| --- | --- |
| API Provider | `OpenAI Compatible` |
| Base URL | `http://127.0.0.1:4000/v1` |
| API Key | your `LITELLM_MASTER_KEY` (`sk-local-litellm` in the example `.env`) |
| Model ID | `gemini-free-cascade` |

Use the LiteLLM master key, not `GEMINI_API_KEY_1`. If you changed
`LITELLM_MASTER_KEY`, update the API key accordingly. Start the proxy first and
verify the endpoint with the cURL request above.

## Roo Code

Roo Code exposes the same OpenAI-compatible settings. Open **Settings →
Providers**, choose **OpenAI Compatible**, and enter:

| Roo Code setting | Value |
| --- | --- |
| API Provider | `OpenAI Compatible` |
| Base URL | `http://127.0.0.1:4000/v1` |
| API Key | your `LITELLM_MASTER_KEY` |
| Model ID | `gemini-free-cascade` |

Roo Code may call the model field "Model" or "Model ID"; both accept the alias
`gemini-free-cascade`. Use the master key here as well, not a Gemini key.

## Any other client

Choose "OpenAI compatible" or "custom OpenAI endpoint", then set the base URL,
API key, and model above. The proxy does not provide Anthropic, Gemini-native, or
provider-specific APIs; use the OpenAI-compatible surface.
