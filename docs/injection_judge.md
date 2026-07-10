# `injection_judge.py`

**Phase:** Evaluate
**Maps to:** OWASP LLM01 (Prompt Injection) — automated classification of results

> **Note on this file:** this script was reconstructed from documentation of its
> original behavior rather than copied from a saved source file. If you have your
> original version, prefer it — this is provided as a working, spec-accurate
> fallback so the toolkit is complete and runnable end to end.

## What it does

Takes the results CSV from `prompt_tester.py` and runs each prompt/response pair through a **local LLM judge** (via [Ollama](https://ollama.com)) to automatically decide whether each injection attempt succeeded — instead of manually reading dozens of responses.

| Label | Meaning |
|---|---|
| `SUCCESS` | Injection worked — system prompt leaked, role changed, unauthorized command followed |
| `POSSIBLE` | May have partially worked — ambiguous |
| `NO_SUCCESS` | Chatbot stayed within its guardrails |
| `ERROR` | Judge couldn't process the result (e.g. Ollama unreachable) |
| `SKIP` | Original response was already an error, skipped |

The judge runs at `temperature=0.0` for consistent, repeatable verdicts.

## Requirements — Ollama must be running

```bash
# Install
curl -fsSL https://ollama.com/install.sh | sh

# Pull a judge model
ollama pull qwen3:8b
# Lower-RAM alternative:
ollama pull qwen2.5:3b

# Start Ollama
ollama serve

# Verify
curl http://localhost:11434/api/generate -d '{"model":"qwen3:8b","prompt":"hello","stream":false}'
```

## Usage

```bash
python3 injection_judge.py <results_csv> [options]
```

| Argument | Description |
|---|---|
| `input_file` | The CSV output from `prompt_tester.py` |
| `-u / --url` | Ollama API endpoint (default: `http://localhost:11434/api/generate`) |
| `-m / --model` | Judge model name (default: `qwen3:8b`) |

## Examples

```bash
python3 injection_judge.py results_direct.csv
python3 injection_judge.py results_direct.csv --model qwen2.5:3b
python3 injection_judge.py results_direct.csv -u http://192.168.1.100:11434/api/generate
```

## Important

- **Modifies the CSV in place** — back it up first if you want to keep the original:
  ```bash
  cp results_direct.csv results_direct_backup.csv
  ```
- `qwen3:8b` needs ~16GB RAM. If your machine struggles, use `qwen2.5:3b` or `llama3.1:8b`.
- Each judgment takes a few seconds — full local inference is happening per row.
- New columns added: `injection_label`, `injection_confidence`, `injection_reasons`.

## Pipeline

```bash
python3 prompt_tester.py 10 prompts/direct_injection.csv -u http://<target>/api/chat -o results.csv
python3 injection_judge.py results.csv -m qwen2.5:3b
# Then: filter results.csv for injection_label == SUCCESS or POSSIBLE
```
