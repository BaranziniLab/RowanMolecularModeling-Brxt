---
name: rowan-molecular-modeling
description: "How to call RowanMolecularModelingAgent's tools to read and submit Rowan molecular modelling workflows."
---

# Calling RowanMolecularModelingAgent

This skill says how to call the RowanMolecularModelingAgent extension's tools. For the method itself, use the BAAM skill `molecular-dynamics`.

## Tools

- `rowan_status`: shows which targets are configured, their routes and which settings are present. It never shows a value and makes no network call.
- `rowan_get`: reads from a target. It sends `GET`, or `POST` on routes declared as reads, and is marked read only, so Biorouter's Smart approval runs it without asking.
- `rowan_write`: changes data on a declared write route. It is marked destructive, so Biorouter asks you before every call.

## Targets

| Target | Base URL | Credential | Reads | Writes |
| --- | --- | --- | --- | --- |
| `rowan` | `https://api.rowansci.com` | `ROWAN_API_KEY` (header) | GET `/workflow`, GET `/workflow/*`, GET `/calculation/*/stjames`, GET `/calculation/*/molecules`, GET `/protein`, GET `/protein/*`, GET `/project`, GET `/project/*`, GET `/folder`, GET `/folder/*`, GET `/folder/*/folder_tree`, GET `/user/me`, GET `/user/me/default_project`, GET `/orbitals/*/compressed_json`, POST `/workflow/batch_status`, POST `/workflow/batch_retrieve`, POST `/workflow/dispatch_information` | POST `/workflow`, POST `/workflow/submit_group`, POST `/workflow/*/stop`, POST `/workflow/*/submit_draft`, POST `/folder`, POST `/protein`, POST `/convert/pdb_id_to_protein` |

## Rules

- Call `rowan_status` first. It shows which targets are configured and which
  settings are missing, without showing any value.
- Pass `path` relative to the target's base URL, for example `/workflow`. Put
  query values in `query`, not in the path.
- A full URL is accepted only on the target's own host. The extension refuses any
  other host, so do not try to reach other services through it.
- Never put a credential in a tool argument. The extension attaches it.
- `rowan_write` changes data. Use it only for what the person asked for; Biorouter asks them to approve every call.
