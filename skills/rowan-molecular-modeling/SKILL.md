---
name: rowan-molecular-modeling
description: "How to call RowanMolecularModelingAgent's tools: submit Rowan workflows (pKa, conformers, descriptors, solubility, docking and more), poll their status and read their results."
---

# Calling RowanMolecularModelingAgent

This skill says how to call the RowanMolecularModelingAgent extension's tools. For the method
itself (choosing a level of theory, conformer and docking strategy), use the BAAM skill
`molecular-dynamics`.

Rowan (rowansci.com) runs molecular modelling workflows in the cloud. Every workflow spends
credits from the person's Rowan account, and the key is the person's `ROWAN_API_KEY`.

## Tools

- `rowan_workflow_types`: the workflow types this extension can submit. No network call.
- `rowan_submit_workflow`: submit one workflow for one molecule (SMILES), with optional
  `workflow_data` parameters, a `name`, a `folder_uuid` and `max_credits`. Biorouter asks the
  person before every submission, because it costs credits. `draft: true` saves it in Rowan
  without starting it.
- `rowan_workflow_status`: status, timing and credits charged for up to 100 workflow ids.
- `rowan_workflow_results`: a workflow's results as Rowan returns them, cut at `max_chars`, and
  the end of its log when it did not complete.
- `rowan_status` and `rowan_get` read the Rowan API directly, for example `/workflow` (your
  workflows, with `query: {"page": 0, "size": 20}`), `/workflow/<uuid>`, `/folder`, `/user/me`.
  `rowan_write` changes data on the declared routes and always asks first.

## Rules

- Before submitting, tell the person what will run and set `max_credits`. Prefer a draft when
  they want to review the parameters in Rowan first.
- Poll with `rowan_workflow_status` at a sensible interval (a pKa or descriptors run takes
  minutes; docking and conformer searches can take much longer), and read results only once the
  status is completed.
- Keep workflow ids, types, parameters, Rowan's method and the credits charged in any report, and
  link the workflow (`web_url`).
- Never put the key in a tool argument; the extension attaches it, and only to api.rowansci.com.
