# brxt-kit: allow-direct-network rowan-python sends the ROWAN_API_KEY in an X-API-Key header to API_URL below (api.rowansci.com), with redirects off; the base is fixed here, not read from the environment
"""Typed Rowan tools on rowan-python (MIT): submit a workflow, poll status, read results.

rowan-python builds and validates the request (workflow types come from stjames, SMILES are
parsed with RDKit) and talks to the Rowan API itself. This module pins the API base to
api.rowansci.com, so a ROWAN_API_URL in the environment cannot move the key elsewhere, passes the
key per call through rowan-python's context-local credentials, and removes the key from any
error text before the model sees it. Submitting a workflow spends Rowan credits, so
rowan_submit_workflow is marked destructive and Biorouter asks the person every time.
"""

import json
import os
import re
from typing import Any, Optional

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.tools import ToolResult
from mcp.types import TextContent, ToolAnnotations
from pydantic import Field

API_URL = "https://api.rowansci.com"
KEY_ENV = "ROWAN_API_KEY"
MAX_UUIDS = 100
MAX_RESULT_CHARS = 200_000
UUID = re.compile(r"^[0-9a-fA-F-]{8,64}$")


def _result(payload: Any) -> ToolResult:
    return ToolResult(content=[TextContent(type="text", text=json.dumps(payload, indent=2, ensure_ascii=False, default=str))])


def _rowan():
    import rowan
    import rowan.utils

    rowan.utils.API_URL = API_URL  # api_client() reads this module global for its base_url
    return rowan


def _key() -> str:
    key = (os.getenv(KEY_ENV) or "").strip()
    if not key:
        raise ToolError(f"{KEY_ENV} is not set. Add your Rowan API key in the extension's settings in Biorouter.")
    return key


def _redact(text: str, key: str) -> str:
    return text.replace(key, "[REDACTED]") if key else text


def workflow_types() -> list[str]:
    import stjames

    return sorted(stjames.WORKFLOW_MAPPING)


def _summary(wf) -> dict[str, Any]:
    return {
        "uuid": wf.uuid, "name": wf.name, "workflow_type": wf.workflow_type, "status": getattr(wf.status, "name", str(wf.status)),
        "created_at": wf.created_at, "started_at": wf.started_at, "completed_at": wf.completed_at,
        "elapsed_s": wf.elapsed, "credits_charged": wf.credits_charged, "max_credits": wf.max_credits,
        "folder_uuid": wf.parent_uuid, "web_url": f"https://labs.rowansci.com/workflow/{wf.uuid}",
    }


def _call(action):
    key = _key()
    failure = None
    try:
        rowan = _rowan()
        with rowan.utils.api_credentials(api_key=key, reveal_api_key=False):
            return _result(action(rowan))
    except ToolError as exc:
        failure = _redact(str(exc), key)
    except PermissionError as exc:
        failure = _redact(f"Rowan refused: {exc}", key)
    except ValueError as exc:
        failure = _redact(f"Rowan could not use the request: {str(exc)[:600]}", key)
    except Exception as exc:
        failure = _redact(f"The Rowan request failed ({type(exc).__name__}: {str(exc)[:400]}).", key)
    raise ToolError(failure)


def register(mcp: FastMCP) -> None:
    def rowan_workflow_types() -> ToolResult:
        return _result({"workflow_types": workflow_types(),
                        "note": "Pass one of these as workflow_type to rowan_submit_workflow. Parameters for each are in Rowan's documentation: https://docs.rowansci.com"})

    mcp.tool(rowan_workflow_types, name="rowan_workflow_types",
             description="List the Rowan workflow types this extension can submit (from the stjames models rowan-python ships). No network call.",
             annotations=ToolAnnotations(title="Rowan workflow types", readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))

    def rowan_submit_workflow(
        workflow_type: str = Field(max_length=80, description="A workflow type from rowan_workflow_types, for example pka, conformer_search, descriptors, solubility. Protein workflows (docking, cofolding) also need their protein inputs in workflow_data."),
        smiles: str = Field(max_length=4000, description="The initial molecule as SMILES."),
        workflow_data: Optional[dict[str, Any]] = Field(default=None, description="Workflow parameters as Rowan's API takes them; omit for the defaults."),
        name: Optional[str] = Field(default=None, max_length=200, description="A name for the workflow in Rowan."),
        folder_uuid: Optional[str] = Field(default=None, max_length=64, description="Rowan folder to store it in."),
        max_credits: Optional[int] = Field(default=None, ge=1, le=100000, description="Stop the workflow if it would cost more credits than this."),
        draft: bool = Field(default=False, description="Save as a draft in Rowan without starting it (costs nothing)."),
    ) -> ToolResult:
        if workflow_type not in workflow_types():
            raise ToolError(f"Unknown workflow_type {workflow_type!r}. Call rowan_workflow_types for the list.")
        if folder_uuid is not None and not UUID.fullmatch(folder_uuid):
            raise ToolError("folder_uuid is not a Rowan id.")
        from rdkit import Chem, RDLogger

        RDLogger.DisableLog("rdApp.*")
        if Chem.MolFromSmiles(smiles) is None:
            raise ToolError("The SMILES could not be parsed.")

        def action(rowan):
            wf = rowan.submit_workflow(workflow_type=workflow_type, workflow_data=workflow_data or {}, initial_smiles=smiles,
                                       name=name, folder_uuid=folder_uuid, max_credits=max_credits, is_draft=draft)
            return {"submitted": _summary(wf), "next": "Poll rowan_workflow_status with this uuid; read results with rowan_workflow_results once it is completed."}

        return _call(action)

    mcp.tool(rowan_submit_workflow, name="rowan_submit_workflow",
             description=(
                 "Submit a Rowan workflow (for example pKa, conformer search, descriptors, solubility, docking) for one molecule. "
                 "This spends Rowan credits, so Biorouter asks the person before every call. Set max_credits to cap the cost."
             ),
             annotations=ToolAnnotations(title="Submit a Rowan workflow", readOnlyHint=False, destructiveHint=True, idempotentHint=False, openWorldHint=True))

    def rowan_workflow_status(
        uuids: list[str] = Field(min_length=1, max_length=MAX_UUIDS, description="Rowan workflow ids."),
    ) -> ToolResult:
        bad = [u for u in uuids if not UUID.fullmatch(u)]
        if bad:
            raise ToolError(f"These are not Rowan ids: {bad[:5]}.")
        return _call(lambda rowan: {"workflows": [_summary(wf) for wf in rowan.retrieve_workflows(list(uuids))]})

    mcp.tool(rowan_workflow_status, name="rowan_workflow_status",
             description="Report the status, timing and credits charged of Rowan workflows by id.",
             annotations=ToolAnnotations(title="Rowan workflow status", readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=True))

    def rowan_workflow_results(
        uuid: str = Field(max_length=64, description="A Rowan workflow id."),
        max_chars: int = Field(default=50000, ge=1000, le=MAX_RESULT_CHARS, description="Cut the results JSON at this many characters."),
    ) -> ToolResult:
        if not UUID.fullmatch(uuid):
            raise ToolError("uuid is not a Rowan id.")

        def action(rowan):
            wf = rowan.retrieve_workflow(uuid)
            data = json.dumps(wf.data or {}, ensure_ascii=False, default=str)
            out: dict[str, Any] = {"workflow": _summary(wf), "results_chars": len(data), "truncated": len(data) > max_chars}
            out["results"] = json.loads(data) if len(data) <= max_chars else data[:max_chars]
            if wf.logfile and getattr(wf.status, "name", "") not in ("COMPLETED_OK",):
                out["logfile_tail"] = wf.logfile[-2000:]
            return out

        return _call(action)

    mcp.tool(rowan_workflow_results, name="rowan_workflow_results",
             description="Read a Rowan workflow's results (the workflow's data as Rowan returns it, cut at max_chars) and, for a failed or running workflow, the end of its log.",
             annotations=ToolAnnotations(title="Rowan workflow results", readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=True))
