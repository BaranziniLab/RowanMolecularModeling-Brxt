# Rowan Molecular Modeling

A Biorouter extension for Rowan cloud molecular modeling.

Submit Rowan cloud molecular modelling workflows (pKa, conformers, descriptors, solubility, docking and more) for a molecule, poll their status and read their results, on rowan-python. Your Rowan key goes only to api.rowansci.com, and Biorouter asks before every submission.

Current version: **0.3.2**

This release adds typed tools on `rowan-python` 3.3.4 (MIT): `rowan_workflow_types`, `rowan_submit_workflow` (marked destructive: it spends credits, so Biorouter asks every time), `rowan_workflow_status` and `rowan_workflow_results`. rowan-python talks to the API itself; the extension pins its base to `https://api.rowansci.com` (a `ROWAN_API_URL` in the environment is ignored), passes the key per call, and redacts it from every error.

This is a Biorouter extension (a `.brxt` bundle) built on the BRXT adapter kit
1.1.0. Released bundles are on the
[releases page of biorouter-rowan-molecular-modeling](https://github.com/BaranziniLab/biorouter-rowan-molecular-modeling/releases).
Install it from BAAM in Biorouter, or from a file:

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

## Provenance and credits

<!-- Generated from provenance.json by the Biorouter BRXT adapter kit. Do not edit by hand: scripts/build_brxt.py refuses a section that differs (PV17). -->

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Original work of the Baranzini Lab.

### Sources

| Source | Version or commit | Licence | Credit and people | Use and what |
| --- | --- | --- | --- | --- |
| [fastmcp](https://github.com/PrefectHQ/fastmcp) | version 4.2.4 | Apache-2.0 | Prefect | installed as a dependency: Python dependency (fastmcp\>=4.0,\<5, locked at 4.2.4): the MCP server framework the vendored adapter kit runs on |
| [httpx](https://github.com/encode/httpx) | version 0.28.1 | BSD-3-Clause | Encode OSS Ltd | installed as a dependency: Python dependency (httpx\>=0.28.1,\<1, locked at 0.28.1): the HTTP client the vendored adapter kit sends every request with |
| [pydantic](https://github.com/pydantic/pydantic) | version 2.13.4 | MIT | Pydantic Services Inc. and individual contributors | installed as a dependency: Python dependency (pydantic\>=2.11.7,\<3, locked at 2.13.4): the vendored adapter kit declares its tool arguments with pydantic fields |
| [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) | version 2.3.0 | MIT | Anthropic, PBC | installed as a dependency: Python dependency: the MCP types (mcp.types) the kit's tools return and annotate; FastMCP installs it |
| [rowan-python](https://github.com/rowansci/rowan-python) | version 3.3.4 | MIT | Rowan Scientific Corporation | installed as a dependency: Python dependency (rowan-python==3.3.4, locked at 3.3.4): the Rowan client the typed workflow tools submit, poll and read workflows with |
| [stjames](https://github.com/rowansci/stjames-public) | version 0.0.302 | MIT | Rowan Scientific Corporation | installed as a dependency: Python dependency of rowan-python (locked at 0.0.302), whose list of workflow types rowan_workflow_types reads |
| [RDKit](https://github.com/rdkit/rdkit) | version 2026.09.2 | BSD-3-Clause | Rational Discovery LLC, Greg Landrum, and Julie Penzotti and others | installed as a dependency: Python dependency (rdkit==2026.9.2, or 2025.9.3 on Intel Macs): rowan_submit_workflow checks the SMILES with it before anything is sent |

### Data and services

| Data or service | Kind | Provider | Terms | How it is used | Citation |
| --- | --- | --- | --- | --- | --- |
| [Rowan API (api.rowansci.com), through rowan-python](https://api.rowansci.com) | service | Rowan Scientific Corporation | Used with the person's own Rowan account and API key, under the Terms of Service of Rowan Scientific Corporation (https://labs.rowansci.com/terms-of-service, last updated 2025-09-17, read 2026-11-29) | read at run time; workflows are submitted, which spends the person's Rowan credits, and other writes are made only after Biorouter asks the person |  |

### Earlier versions

| Idea | Credit and people | What it shaped | Citation |
| --- | --- | --- | --- |
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills) | K-Dense Inc. | the choice of service for version 0.1.0 followed K-Dense's skill list one for one (its rowan skill) | Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065 |

### Contributors

- Wanjun Gu, Baranzini Lab, UCSF: author

The copyright lines and licences of the components above are in `NOTICE`.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

## License

Apache-2.0. See `LICENSE` and `NOTICE`.
