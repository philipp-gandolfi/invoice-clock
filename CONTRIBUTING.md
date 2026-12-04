# Contributing

Thank you for helping. A few rules keep the work reviewable.

1. **Open an issue first.** Describe the gap: a date the contract misses, an export that does not fit, a number that reads wrong. Use one of the issue forms.
2. **Bring evidence, never real data.** Show the problem with a few synthetic or anonymized rows. No real names, account numbers, addresses or other personal data, in issues or in pull requests.
3. **Keep changes small, with a test.** One change per pull request, and a test that fails before it and passes after it.
4. **Say how you built it.** If an AI assistant wrote part of a change, say so in the pull request. Acceptance is the same for everyone: the tests.
5. **Facts need a source.** A sentence in the case study or the README that cites a claim must point to a row in the [claims ledger](case-studies/chicago-2026/claims-ledger.md) with a public source.

## Run the checks

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[test]" ruff==0.16.9 mypy==2.4.1
ruff check src tests scripts && ruff format --check src tests scripts
mypy
pytest -q
node --test tests/js/calc.test.cjs
```

After changing the generator or the reports, run `python scripts/make_model_data.py` and `python scripts/build_reports.py`; the tests fail if a committed example is stale.
