# Contributing

Open an issue with a sample feed entry, the expected result and the UTC time of the run. Remove credentials and private posts. Install the development extra, run `python -m ruff check .`, `python -m ruff format --check .` and `python -m pytest -q`. Include a mocked regression test for adapter changes. Describe any new service costs, permissions or licenses in your pull request. See [adapter contracts](docs/extensions.md).
