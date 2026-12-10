# Contributing

Bug reports, ideas and pull requests are welcome.

## Reporting a problem

Use the [issue forms](https://github.com/dabo53ck/mqtt-connection-state-monitor/issues/new/choose).
The automation trace matters most: it shows which trigger fired and what the
scan found. Missing or wrong connection sensors are a matter for the
[MQTT Connection State integration](https://github.com/studioIngrid/mqtt_connection_state/issues).

For questions about how to use it, use
[Discussions](https://github.com/dabo53ck/mqtt-connection-state-monitor/discussions).

## Making a change

1. Fork the repository and branch from `main` (`fix/…`, `feat/…`, `docs/…`).
2. Write a test for the behaviour first (see [docs/testing.md](docs/testing.md)).
3. Keep the checks green:

   ```bash
   yamllint -c .yamllint.yml blueprints tests/fixtures .github
   python scripts/validate_blueprints.py
   pytest
   ```

4. Add a line to the `Unreleased` part of [CHANGELOG.md](CHANGELOG.md). A new
   input also goes into the README tables and
   `tests/fixtures/check_config/automations.yaml`.
5. Open a pull request against `main`. Commit messages are one plain English
   sentence in the imperative, for example `Fix duplicate devices after a restart`.

Home Assistant does not run on native Windows; run the tests on Linux, macOS,
WSL or in a container.

## AI-assisted contributions

AI help is welcome. Say in the pull request which tool you used and for what. You are responsible for every line you submit, so read and test it yourself. [AI-DECLARATION.md](AI-DECLARATION.md) describes how this project uses AI.

## Input keys are a public API

Existing automations store inputs by key. Renaming or removing one breaks every
automation that uses it, so it needs a CHANGELOG entry and a migration note.
