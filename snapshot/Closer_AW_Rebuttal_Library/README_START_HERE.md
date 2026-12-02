# Closer AW — Rebuttal Library

**A reusable folder for your objection scripts and future pop-up choices.**

## Your current objection
**I can't afford it**
- **Primary** — AFF-001, Unexpected Repair
- **Secondary** — AFF-002, Paycheck-to-Paycheck
- **Reserve** — AFF-003, $200 Deductible Comparison
- **Reserve** — AFF-004, Cost of Waiting

Each spoken rebuttal is in its own editable **.txt** file under `01_Drafts/I_Cant_Afford_It`. There are no “Acknowledge,” “Credibility,” “Financial Impact,” or “Closing” labels inside those spoken scripts.

## How to edit a rebuttal
1. Open its `.txt` file in Notepad and edit the wording.
2. Save it. Do not modify the `catalog.json` file path unless you rename the file.
3. Run `python tools/validate_library.py` from this folder to check the library.
4. The file is still a **draft**. Editing does **not** alter live AW Copilot or the JimsCRM extension.

## How to change which one would pop up first
Open `03_Popup_Config/popup_order.json` in a text editor.
- `primary_id` is the first choice.
- `secondary_id` is the alternative.
- `reserve_ids` are the additional draft choices.

Use IDs from `catalog.json`. The current example is AFF-001 primary, AFF-002 secondary. **This selection config is prepared for future integration only. Changing it will NOT automatically alter the existing live app.**

## How to add a new objection
1. Create a folder under `01_Drafts` (example: `Not_Interested`).
2. Duplicate `05_Templates/NEW_REBUTTAL_TEMPLATE.txt`, remove the instructional placeholder, and write the complete spoken rebuttal.
3. Add a unique ID, objection name and file path to `catalog.json` (status must be `draft`).
4. Add the objection and ordered IDs to `03_Popup_Config/popup_order.json`.
5. Run `python tools/validate_library.py`.

## Approval and safe deployment
- `02_Approved` is empty intentionally. **No script is approved.**
- To approve for production later, verify all contract terms, pricing, deductibles and vehicle-specific factual claims with an authorized reviewer. Store an approved snapshot in `02_Approved`, update its catalog status and approval details, then run tests.
- The live objection engine must allow **approved-only** scripts, respect customer refusals/opt-outs, and must never automatically deploy drafts.
- Statements about repair costs, failure likelihood and service-contract coverage need current evidence. A NHTSA owner complaint is not proof that a vehicle will break down.
- If a customer cannot afford the plan, respect that decision; do not imply coverage includes repairs the contract excludes.

## Folder map
- `01_Drafts/` — editable working scripts.
- `02_Approved/` — frozen approved copies, once approved.
- `03_Popup_Config/` — selection order for future popup integration.
- `04_Archive/` — dated earlier drafts; original saved source is here.
- `05_Templates/` — copy to start a new objection.
- `catalog.json` — unique IDs, locations and approval status.
- `tools/validate_library.py` — local consistency checker.

**Status:** Draft library, NOT connected to active VICIdial / JimsCRM / AW Copilot pop-up.
