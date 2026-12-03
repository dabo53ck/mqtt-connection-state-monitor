# Testing

Three layers: static checks and behaviour tests run in CI on every push and
pull request, the live test happens on a real Home Assistant.

## 1. Static checks

`.github/workflows/validate.yml`:

- **yamllint** with `.yamllint.yml` over the blueprint, the fixtures and the
  workflows.
- **`scripts/validate_blueprints.py`**: metadata, `source_url`, version badge
  and that every `!input` has a matching input.
- **Home Assistant `check_config`** against Home Assistant 2026.3 (the declared
  minimum) and the latest stable image. It loads
  `tests/fixtures/check_config/automations.yaml`, which drives the blueprint
  with every input set (mass outage detection on and off), and catches broken
  Jinja, wrong selectors and unresolved `!input` tags.

Run them locally:

```bash
pip install pyyaml yamllint
yamllint -c .yamllint.yml blueprints tests/fixtures .github
python scripts/validate_blueprints.py

mkdir -p ha/blueprints/automation/dabo53ck
cp blueprints/automation/dabo53ck/*.yaml ha/blueprints/automation/dabo53ck/
cp tests/fixtures/check_config/automations.yaml ha/automations.yaml
cat > ha/configuration.yaml <<'CONF'
homeassistant:
  name: CI
  time_zone: UTC
automation: !include automations.yaml
CONF
docker run --rm -v "$PWD/ha:/config" \
  ghcr.io/home-assistant/home-assistant:stable \
  python -m homeassistant --script check_config -c /config
```

A new input also goes into the `check_config` fixture.

## 2. Behaviour tests

`.github/workflows/tests.yml` runs `pytest` against Home Assistant 2026.3 and
the latest release. The tests in `tests/` load the blueprint into the real
automation engine, add connection sensors (some belonging to the MQTT
Connection State integration, some not), take them offline, move the clock and
check the notifications and the tracking helper.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements-test.txt
.venv/bin/pytest
```

Home Assistant 2026.11 and later ship their own test package,
`pytest-homeassistant`; the minimum version 2026.3 still needs
`pytest-homeassistant-custom-component`. `tests/ha_testing.py` imports from
whichever is installed. Never install both.

Every bug fix and behaviour change gets a test that fails without it.

## 3. Live test on Home Assistant

Work happens on a `dev` branch, created fresh from `main` for each batch of
changes.

1. Once per batch, import the blueprint from `dev`:
   `https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://github.com/dabo53ck/mqtt-connection-state-monitor/blob/dev/blueprints/automation/dabo53ck/mqtt-connection-state-monitor.yaml`
2. After each push to `dev`: **Settings → Automations & Scenes → Blueprints →
   ⋮ → Re-import blueprint**, then check the trace of the next run.
3. Existing automations keep their inputs; new inputs take their default.

GitHub caches the file for about five minutes. To skip the wait, add a query
string such as `?v=2` to the import link; it overwrites the same local file.

The import stores the URL as the blueprint's `source_url`, so later re-imports
keep following `dev`. Once `dev` is merged and deleted, import **once from
`main`** so Home Assistant follows `main` again:
`https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://github.com/dabo53ck/mqtt-connection-state-monitor/blob/main/blueprints/automation/dabo53ck/mqtt-connection-state-monitor.yaml`
