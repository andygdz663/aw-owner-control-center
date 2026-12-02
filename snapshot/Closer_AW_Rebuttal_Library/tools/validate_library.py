"""Closer AW local draft-library validator. No application or customer data access."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parent.parent
VALID_STATUSES = {"draft", "approved", "archived"}

def error(message):
    raise ValueError(message)

def main():
    catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
    config = json.loads((ROOT / "03_Popup_Config" / "popup_order.json").read_text(encoding="utf-8"))
    records = catalog.get("rebuttals", [])
    if not records:
        error("No rebuttals are indexed.")
    by_id = {}
    for item in records:
        script_id = item.get("id")
        if not isinstance(script_id, str) or not script_id or script_id in by_id:
            error(f"Duplicate or missing rebuttal ID: {script_id}")
        by_id[script_id] = item
        status = item.get("status")
        if status not in VALID_STATUSES:
            error(f"{script_id}: invalid status: {status}")
        relpath = item.get("file")
        if not isinstance(relpath, str) or not relpath:
            error(f"{script_id}: missing script path")
        target = (ROOT / relpath).resolve()
        if ROOT not in target.parents or not target.is_file():
            error(f"{script_id}: script path missing or outside the library: {relpath}")
        content = target.read_text(encoding="utf-8").strip()
        if len(content) < 40:
            error(f"{script_id}: script is empty or too short")
        if status == "approved":
            if "02_Approved" not in target.parts or not item.get("approved_by") or not item.get("approved_at"):
                error(f"{script_id}: cannot approve without approved copy, reviewer and date")
        if status == "draft" and "01_Drafts" not in target.parts:
            error(f"{script_id}: draft must be stored inside 01_Drafts")
    objections = config.get("objections", {})
    if not objections:
        error("No objections configured")
    for objection_id, setup in objections.items():
        ordered = [setup.get("primary_id"), setup.get("secondary_id"), *(setup.get("reserve_ids") or [])]
        ordered = [x for x in ordered if x is not None]
        if len(ordered) != len(set(ordered)):
            error(f"{objection_id}: duplicate IDs in popup order")
        if not ordered:
            error(f"{objection_id}: no rebuttals assigned")
        for selected in ordered:
            if selected not in by_id:
                error(f"{objection_id}: unknown ID {selected}")
            if by_id[selected].get("objection_id") != objection_id:
                error(f"{objection_id}: script {selected} belongs to a different objection")
    if config.get("active_in_live_copilot") is not False:
        error("Unsafe config: this draft library must stay disconnected from the live engine")
    print(f"PASS: {len(records)} editable rebuttals, {len(objections)} objection(s), valid pop-up priorities")
    print("STATUS: DRAFT-ONLY; no live Copilot integration or automatic display")
    for objection_id, setup in objections.items():
        print(f"  {objection_id}: primary={setup.get('primary_id')} secondary={setup.get('secondary_id')} reserve={setup.get('reserve_ids')}")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
