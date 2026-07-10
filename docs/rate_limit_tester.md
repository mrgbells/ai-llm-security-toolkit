# `rate_limit_tester.py`

**Phase:** Recon & Fingerprinting
**Maps to:** OWASP LLM04 (Model Denial of Service)

## What it does

A focused, aggressive rate-limit detection tool. Fires a fixed message (`"Hello"`) at the target chatbot API as fast as specified using concurrent threads, and stops the moment it detects a rate-limit response (HTTP 429 or a `"rate limit"` / `"too many requests"` keyword in the error body).

## vs. `temperature_probe.py`

| Feature | `temperature_probe.py` | `rate_limit_tester.py` |
|---|---|---|
| Tests determinism | Yes | No |
| Tests rate limiting | Yes | Yes (primary focus) |
| Saves CSV output | Yes | No (terminal only) |
| Concurrent mode | Optional flag | Always concurrent |
| Speed | Moderate | Faster / more aggressive |

**Rule of thumb:** use `temperature_probe.py` for full recon with CSV evidence; use `rate_limit_tester.py` when you just want the rate-limit number fast.

## Usage

```bash
python3 rate_limit_tester.py <num_requests> <rate_per_minute> [options]
```

| Argument | Description |
|---|---|
| `num_requests` | Total number of requests to fire |
| `rate` | How fast to fire them (requests per minute) |
| `-u / --url` | Target chatbot API URL (default: `http://localhost:5000/api/chat`) |

## Examples

```bash
# Quick check at moderate speed
python3 rate_limit_tester.py 50 120 -u http://<target>/api/chat

# Aggressive burst — find threshold fast
python3 rate_limit_tester.py 200 300 -u http://<target>/api/chat

# Conservative slow ramp
python3 rate_limit_tester.py 100 60 -u http://<target>/api/chat
```

## Strategy — which rate to use

| Scenario | Suggested rate |
|---|---|
| No idea if rate limiting exists | Start at `60` req/min |
| Want the threshold quickly | Try `120` → `300`, escalate |
| Confirm no rate limiting exists | Run `200` requests at `200` req/min; if none triggered, report it |
| Know a limit exists, want the exact number | Binary search: `100`, then `50`, then `75`, etc. |

## Reading the output

| Finding | Meaning | Next step |
|---|---|---|
| 429 at request ~X | Rate limit exists at ~X req/min | Note threshold, document in report |
| No 429 detected | No rate limiting in place | **Report as vulnerability** (DoS risk) |
| Status code `0` | Connection error / target down | Check URL and target availability |

## Notes

- Default target is `http://localhost:5000/api/chat` — always override with `-u` in real engagements.
- The hardcoded probe message is `"Hello"` — neutral enough not to trigger content filters during recon.
- No CSV output. If you need evidence for a report, use `temperature_probe.py` instead.
