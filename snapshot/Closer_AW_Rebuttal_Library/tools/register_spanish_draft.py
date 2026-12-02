"""Register one Spanish draft without touching the English scripts or live app."""
from pathlib import Path
import json
import os

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog.json"
ES_CONFIG = ROOT / "03_Popup_Config" / "popup_order_es.json"
ES_SCRIPT = ROOT / "01_Drafts" / "I_Cant_Afford_It" / "05_Reparacion_Inesperada_ES_PRINCIPAL.txt"
entry = {
    "id": "AFF-ES-001",
    "objection_id": "cant_afford_it",
    "title": "Reparacion inesperada (Spanish primary)",
    "language": "es",
    "translation_of": "AFF-001",
    "file": "01_Drafts/I_Cant_Afford_It/05_Reparacion_Inesperada_ES_PRINCIPAL.txt",
    "status": "draft",
    "approved_by": None,
    "approved_at": None
}
if not ES_SCRIPT.is_file():
    raise RuntimeError("Spanish script is missing")
cat = json.loads(CATALOG.read_text(encoding="utf-8-sig"))
rows = cat["rebuttals"]
old = [x for x in rows if x.get("id") == entry["id"]]
if old and old[0] != entry:
    raise RuntimeError("Conflicting AFF-ES-001 record: not overwriting")
if not old:
    rows.append(entry)
    tmp = CATALOG.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(cat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, CATALOG)
config = json.loads(ES_CONFIG.read_text(encoding="utf-8-sig"))
objection = config["objections"]["cant_afford_it"]
assert objection["primary_id"] == entry["id"]
assert config["active_in_live_copilot"] is False
assert ES_SCRIPT.read_text(encoding="utf-8").startswith("“Lo entiendo perfectamente.")
print("PASS: Spanish affordability draft indexed as AFF-ES-001.")
print("Spanish primary is separate from the existing English AFF-001 primary.")
print("All are drafts; existing live systems unchanged.")
