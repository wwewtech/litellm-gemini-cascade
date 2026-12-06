# Quickstart

## Prerequisites

- One Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).
- Docker Desktop/Engine with Compose v2, or Python 3.10+.
- A shell. Windows examples are provided alongside POSIX commands.

## 1. Get the repository and configure secrets

```bash
git clone https://github.com/wwewtech/litellm-gemini-cascade.git
cd litellm-gemini-cascade
cp .env.example .env
```

Edit `.env`:

```env
GEMINI_API_KEY_1=AQ...
LITELLM_MASTER_KEY=sk-local-litellm
```

`GEMINI_API_KEY_1` must be the complete key, not the shortened value shown in
the AI Studio key list. `LITELLM_MASTER_KEY` is the password clients use to
reach the local proxy; change it from the example if the proxy is reachable by
anyone else.

## 2. Start the proxy

=== "Docker"

    ```bash
    docker compose up -d --build
    docker compose logs -f litellm
    ```

=== "Windows"

    ```powershell
    python -m venv .venv
    .\.venv\Scripts\pip install -r requirements.txt
    powershell -ExecutionPolicy Bypass -File .\restart-litellm.ps1
    ```

=== "Linux/macOS"

    ```bash
    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    set -a; . ./.env; set +a
    .venv/bin/litellm --config config.yaml --host 127.0.0.1 --port 4000
    ```

The container image is also published to GHCR on every release:

```bash
docker run --rm --env-file .env -p 127.0.0.1:4000:4000 \
  ghcr.io/wwewtech/litellm-gemini-cascade:latest
```

## 3. Check it

```bash
curl http://127.0.0.1:4000/health/liveliness
python cascade_doctor.py
```

```bash
curl http://127.0.0.1:4000/v1/chat/completions \
  -H "Authorization: Bearer sk-local-litellm" \
  -H "Content-Type: application/json" \
  -d '{"model":"gemini-free-cascade","messages":[{"role":"user","content":"Ping"}]}'
```

Expected response: an OpenAI-shaped `chat.completion` with
`"model": "gemini-free-cascade"`.

## 4. Point a client at it

Use base URL `http://127.0.0.1:4000/v1`, the master key, and the model alias
`gemini-free-cascade`. See [Clients](clients.md) for Cline, Roo Code, OpenAI
Python/JavaScript, LangChain, Continue, and OpenCode examples.

## Optional: more keys

Add contiguous keys to `.env`:

```env
GEMINI_API_KEY_2=AQ...
GEMINI_API_KEY_3=AQ...
```

Generate a config with one deployment per key and tier:

```bash
python generate_config.py --keys auto
# Windows: .\.venv\Scripts\python.exe generate_config.py --keys auto
```

Restart the proxy. The generator writes `config.generated.yaml` (gitignored)
and uses environment references only. With Docker, use the override:

```bash
docker compose -f docker-compose.yml -f docker-compose.multi-key.yml up -d
```

Use only keys from projects you are authorized to use. Additional keys do not
create quota; keys in the same project share it.
