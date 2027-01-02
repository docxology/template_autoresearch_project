# Getting started

Public exemplar for a deterministic bounded AutoResearch workflow over a small local machine-learning task.

## Run the local checks

For a standalone checkout, first follow the [full-suite setup](../../STANDALONE.md#full-suite-source-integration) to prepare the matching SDK, locked environment, and pinned Template source checkout. Keep the Template source variables set when you run the tests.

```bash
env -u PYTHONPATH -u PYTHONHOME .venv/bin/python -m pytest tests/ \
  --cov=src --cov-fail-under=90
```

Inspect [../verification.md](../verification.md) for what each check proves and
[../repository-standard.md](../repository-standard.md) for the repository
contract.
