# RowanMolecularModelingAgent

Submit Rowan cloud molecular modelling workflows (pKa, conformers, descriptors, solubility, docking and more) for a molecule, poll their status and read their results, on rowan-python. Your Rowan key goes only to api.rowansci.com, and Biorouter asks before every submission.

Current version: **0.3.0**

This release adds typed tools on `rowan-python` 3.3.4 (MIT): `rowan_workflow_types`, `rowan_submit_workflow` (marked destructive: it spends credits, so Biorouter asks every time), `rowan_workflow_status` and `rowan_workflow_results`. rowan-python talks to the API itself; the extension pins its base to `https://api.rowansci.com` (a `ROWAN_API_URL` in the environment is ignored), passes the key per call, and redacts it from every error.

This is a Biorouter extension (a `.brxt` bundle) built on the BRXT adapter kit
1.0.1. Install it from BAAM in Biorouter, or from a file:

```bash
biorouter extension install dist/rowanmolecularmodelingagent.brxt
```

## Tools

- `rowan_status`: shows which targets are configured, their routes and which settings are present. It never shows a value and makes no network call.
- `rowan_get`: reads from a target. It sends `GET`, or `POST` on routes declared as reads, and is marked read only, so Biorouter's Smart approval runs it without asking.
- `rowan_write`: changes data on a declared write route. It is marked destructive, so Biorouter asks you before every call.

## Targets

| Target | Base URL | Credential | Reads | Writes |
| --- | --- | --- | --- | --- |
| `rowan` | `https://api.rowansci.com` | `ROWAN_API_KEY` (header) | GET `/workflow`, GET `/workflow/*`, GET `/calculation/*/stjames`, GET `/calculation/*/molecules`, GET `/protein`, GET `/protein/*`, GET `/project`, GET `/project/*`, GET `/folder`, GET `/folder/*`, GET `/folder/*/folder_tree`, GET `/user/me`, GET `/user/me/default_project`, GET `/orbitals/*/compressed_json`, POST `/workflow/batch_status`, POST `/workflow/batch_retrieve`, POST `/workflow/dispatch_information` | POST `/workflow`, POST `/workflow/submit_group`, POST `/workflow/*/stop`, POST `/workflow/*/submit_draft`, POST `/folder`, POST `/protein`, POST `/convert/pdb_id_to_protein` |

## Settings

| Variable | Required | Secret | Purpose |
| --- | --- | --- | --- |
| `ROWAN_API_KEY` | no | yes | Rowan API key, sent only to api.rowansci.com in the X-API-Key header |
| `ROWAN_LOG_LEVEL` | no | no | Logging level |

## How it protects your credentials

- Each credential is attached only to requests for its own target's host. A full URL
  that names another host, a path starting with `//`, plain `http` and a redirect to
  another host are all refused, so a prompt that names a URL cannot move a key off
  the service it belongs to.
- Reads use `GET`, or `POST` on the routes declared as reads. Writes go through a
  separate tool that Biorouter asks you to approve every time, and only to declared
  routes.
- The extension never runs a local command. Use Biorouter's Developer shell for that.
- Credential values never appear in tool results, error messages or logs.

## Develop and release

```bash
uv sync
uv run python -m unittest discover -s tests -v   # contract tests and leak suite
uv run python scripts/build_brxt.py               # writes dist/rowanmolecularmodelingagent.brxt and SHA256SUMS
uv run python scripts/version.py X.Y.Z            # moves every version string together
```

Push a tag `vX.Y.Z` equal to the manifest version to publish a release. The release
workflow refuses any other tag. Do not edit `src/rowanmolecularmodelingagent/_kit/` or `tests/kit_testing/`:
they are vendored from the kit in the Biorouter repository
(`scripts/brxt-adapter-kit/`, documented in `docs/extensions/brxt-adapter-kit.md`).

## License

Apache-2.0. See `LICENSE` and `NOTICE`.
