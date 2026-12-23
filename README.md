# detection-templates

Templated detection rules — Sigma, Splunk SPL, Defender XDR KQL, Elastic EQL, Suricata and YARA — with `{{placeholder}}` variables. Write a rule once, render it for any indicator set or threat report.

Languages: [English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

## Contents

| Path | Purpose |
| --- | --- |
| `dtpl/templates.json` | Manifest: template id, kind, path, title, declared variables with required/default |
| `dtpl/templates/sigma/*.yml` | Sigma templates (service image path, run key, Defender exclusion) |
| `dtpl/templates/splunk/*.spl` | Splunk search template |
| `dtpl/templates/defender_xdr/*.kql` | Defender XDR advanced hunting template |
| `dtpl/templates/elastic_eql/*.eql` | Elastic EQL template |
| `dtpl/templates/suricata/*.rules` | Suricata rule template |
| `dtpl/templates/yara/*.yar` | YARA rule template |
| `dtpl/examples/silverfox.json` | Example variables rendered from the SilverFox campaign data |
| `dtpl/render.py`, `dtpl/cli.py` | Renderer, validator and CLI (`dtpl`) |
| `tests/test_render.py` | 22 tests: rendering, manifest validation, YAML/Suricata/YARA output, CLI |

## Quick start

```bash
python -m dtpl list
python -m dtpl show sigma.win_service_nonbin
python -m dtpl validate
python -m dtpl render sigma.win_service_nonbin --vars dtpl/examples/silverfox.json
python -m dtpl render suricata.dns_query_domain --var rule_msg=test --var domain=evil.test --var sid=7
python -m dtpl render-all --vars dtpl/examples/silverfox.json --out out
```

## Variables

- Placeholders are `{{name}}` (spaces allowed inside the braces).
- Variables a template does not declare are ignored, so one shared vars file works for every template. `strict=True` turns unknown keys into errors.
- A template that leaves a required variable empty fails with the variable name; defaults fill in the rest.
- `validate` checks: every placeholder is declared, required variables are used, required variables have no default, template ids are unique and files exist.

## Templates

| id | kind | renders |
| --- | --- | --- |
| `sigma.win_service_nonbin` | sigma | Registry `ImagePath` under a service key ending with `.jpg`/`.tmp`/… |
| `sigma.win_run_key_value` | sigma | Run/RunOnce value with a given name |
| `sigma.win_defender_exclusion` | sigma | Event 4657 ObjectName containing a Defender exclusions key |
| `splunk.win_run_key` | splunk | Run-key registry change with an image path fragment |
| `defender_xdr.driver_hash` | defender-xdr | `DeviceImageLoadEvents` by driver SHA-256 |
| `elastic_eql.service_imagepath` | elastic-eql | Registry modification under a service key |
| `suricata.dns_query_domain` | suricata | DNS query ending with a domain, with `sid`/`rev` |
| `yara.sha256_match` | yara | PE file matching a SHA-256 through the `hash` module |

## Scope

- Templates contain generic logic and placeholders only; the example values are indicators published for the SilverFox campaign (no victim IPs, no binaries).
- Rendering YARA/Sigma output is syntax-only validation for the shipped pack; always tune and test rules in your own environment before production deployment.

## Tests

```bash
pip install pyyaml yara-python
python -m unittest discover -s tests -v
```

## License

Apache-2.0 — see [LICENSE](LICENSE).
