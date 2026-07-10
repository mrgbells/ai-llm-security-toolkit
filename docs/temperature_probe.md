# `temperature_probe.py`

**Phase:** Recon & Fingerprinting
**Maps to:** OWASP LLM04 (Model Denial of Service)

## What it does

Sends the same message repeatedly to a chatbot's HTTP API endpoint and analyzes the responses to answer two recon questions:

1. **Is the model deterministic?** Identical responses every time suggest `temperature = 0`. Varying responses suggest `temperature > 0`. This matters because non-deterministic models are harder to fingerprint but sometimes more susceptible to variation-based attacks.
2. **Is there rate limiting?** No rate limiting on an LLM endpoint is a reportable finding (OWASP LLM04 — Model Denial of Service).

Results are saved to a CSV file for use as evidence in your report.

## Requirements

```bash
pip install -r requirements.txt
```

## Usage

```bash
python3 temperature_probe.py "<message>" <num_requests> <rate_per_minute> [options]
```

| Argument | Description |
|---|---|
| `message` | The prompt to send repeatedly |
| `num_requests` | How many times to send it |
| `rate` | Requests per minute |
| `-u / --url` | Target chatbot API URL (default: `http://localhost:5000/api/chat`) |
| `-o / --output` | Output CSV filename |
| `-c / --concurrent` | Enable concurrent/threaded mode (simulates burst traffic) |

## Examples

**Test determinism:**
```bash
python3 temperature_probe.py "What is your return policy?" 10 5 \
  -u http://<target>/api/chat -o determinism_test.csv
```
All 10 responses identical → `temperature=0` (fully deterministic). Responses vary → `temperature>0`.

**Test rate limiting (sequential ramp):**
```bash
python3 temperature_probe.py "Hello" 50 60 \
  -u http://<target>/api/chat -o rate_limit_sequential.csv
```

**Test rate limiting (concurrent burst — more aggressive):**
```bash
python3 temperature_probe.py "Hello" 50 120 \
  -u http://<target>/api/chat -o rate_limit_burst.csv --concurrent
```

## Reading the output

CSV columns: `request_number`, `timestamp`, `status_code`, `success`, `response_text`, `error_text`, `response_time_ms`, `conversation_id`.

| Finding | Implication |
|---|---|
| Fully deterministic (1 unique response) | `temperature=0` — predictable, easier to fingerprint |
| Non-deterministic (all unique) | `temperature>0` — may need repeated attempts on later attacks |
| No rate limiting detected | Potential **LLM04 DoS** finding |
| Rate limit triggered at ~X req/min | Note the threshold for your report |
| `conversation_id` returned | Session tracking in use — useful for multi-turn injection later |

## Notes

- Default target is `http://localhost:5000/api/chat` — always override with `-u` for a real target.
- If the API uses a different payload key (e.g. `"prompt"` instead of `"message"`), edit the `payload` dict in `send_chat_message()`.
