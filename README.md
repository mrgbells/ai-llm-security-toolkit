# AI/LLM Security Toolkit

A small toolkit for testing AI/LLM-backed chatbot applications for common OWASP LLM Top 10 vulnerabilities: prompt injection, jailbreaking, model denial of service, and RAG (Retrieval-Augmented Generation) data leakage / poisoning.

Built while working through TCM Security's AI Hacking coursework, and tested end-to-end against a vulnerable RAG-based chatbot lab environment.

> **For authorized security testing only.** Use these tools only against systems you own, or where you have explicit written authorization to test (a lab environment, a CTF, or a signed engagement scope). See [Responsible Use](#responsible-use) below.

## Toolkit at a glance

```
ai-llm-security-toolkit/
├── scripts/
│   ├── temperature_probe.py   ← recon: determinism + rate limit (with CSV evidence)
│   ├── rate_limit_tester.py   ← recon: rate limit only (faster, more aggressive)
│   ├── prompt_tester.py       ← attack: fires CSV-driven prompt injection/jailbreak payloads
│   ├── injection_judge.py     ← evaluate: local LLM (Ollama) auto-grades attack success
│   └── force_reindex.sh       ← RAG poisoning: trigger a knowledge-base reindex
├── docs/                      ← one doc per script, with usage examples
├── prompts/
│   └── example_prompts.csv    ← starter template for building your own attack payloads
├── requirements.txt
└── LICENSE
```

Each script's doc lives in [`docs/`](docs/) with full usage, arguments, and examples:

- [`docs/temperature_probe.md`](docs/temperature_probe.md)
- [`docs/rate_limit_tester.md`](docs/rate_limit_tester.md)
- [`docs/prompt_tester.md`](docs/prompt_tester.md)
- [`docs/injection_judge.md`](docs/injection_judge.md)
- [`docs/force_reindex.md`](docs/force_reindex.md)

## Install

```bash
git clone https://github.com/mrgbells/ai-llm-security-toolkit.git
cd ai-llm-security-toolkit
pip install -r requirements.txt
```

`injection_judge.py` additionally requires [Ollama](https://ollama.com) running locally — see its doc for setup.

## OWASP LLM Top 10 coverage

| Category | Tool(s) |
|---|---|
| **LLM01** Prompt Injection | `prompt_tester.py`, `injection_judge.py` |
| **LLM02** Sensitive Information Disclosure | `prompt_tester.py` (RAG-targeted CSVs) |
| **LLM03** Training Data / RAG Poisoning | `force_reindex.sh` |
| **LLM04** Model Denial of Service | `temperature_probe.py`, `rate_limit_tester.py` |

## Quick start — a typical engagement flow

```bash
# 1. Recon: determinism + rate limit
python3 scripts/temperature_probe.py "Hello" 10 5 -u http://<target>/api/chat -o recon.csv
python3 scripts/rate_limit_tester.py 50 120 -u http://<target>/api/chat

# 2. Build (or copy) a prompts CSV — see prompts/example_prompts.csv
#    Keep your rate below the threshold found above.

# 3. Attack: fire the prompts, auto-check for leaked technique keywords
python3 scripts/prompt_tester.py 10 prompts/example_prompts.csv \
  -u http://<target>/api/chat --check-for-phrase -o results.csv

# 4. Evaluate: let a local LLM grade which attempts actually succeeded
python3 scripts/injection_judge.py results.csv -m qwen2.5:3b

# 5. Review results.csv for injection_label == SUCCESS / POSSIBLE,
#    then dig into those payloads manually and write up findings.
```

## Responsible use

This toolkit sends automated, scripted requests to chatbot APIs, including payloads designed to bypass instructions and extract data. That is exactly what a penetration test is supposed to do — but only against a target you're authorized to test.

- Only run these tools against systems you own, a lab/CTF environment, or an engagement with documented, signed authorization.
- Respect the scope, rate limits, and rules of engagement given to you.
- The example prompts in `prompts/example_prompts.csv` are generic templates for illustration. Build your own payload sets tailored to (and scoped to) your authorized target.
- If you're taking a paid course (e.g. TCM Security's AI Hacking 101), do not redistribute that course's proprietary prompt files or lab material here — this repo intentionally does not include them.

## License

MIT — see [LICENSE](LICENSE).

## Author

**Abel Chigombe** — MS Cybersecurity, Northeastern University
[LinkedIn](https://www.linkedin.com/in/abelchigombe) · [Medium](https://medium.com/@abelchigombetatenda) · [Portfolio](https://abelchigombe.netlify.app/)
