"""Intervention catalogue with target product profiles (TPPs). All entries are ILLUSTRATIVE defaults.
Each site edits the catalogue to the interventions it can actually offer; they evolve as research moves."""

def R(field, op, value, label):
    return {"field": field, "op": op, "value": value, "label": label}

DEFAULT_INTERVENTIONS = [
 {"code": "BL", "name": "Block-and-lock candidate", "category": "Reservoir silencing",
  "mechanism": "Deep, durable silencing of transcriptionally active proviruses",
  "target": "Active (inducible) reservoir with chronic immune activation",
  "stage": "Preclinical to phase 1", "cost_usd": 1800, "available": True,
  "eligibility": [R("viral_load", "<", 1000, "Viral load below 1000 copies/mL"), R("years_on_art", ">=", 2, "At least 2 years on ART"),
                  R("age", ">=", 18, "Adult"), R("pregnant", "!=", 1, "Not pregnant")],
  "endpoints": ["inducible_log", "ca_rna_log", "il6"]},
 {"code": "LRA", "name": "Latency reversal with clearance", "category": "Kick and kill",
  "mechanism": "Reactivate latent provirus then clear infected cells",
  "target": "Inducible reservoir with preserved immune function",
  "stage": "Phase 1 to 2", "cost_usd": 2400, "available": True,
  "eligibility": [R("viral_load", "<", 200, "Viral load below 200 copies/mL"), R("cd4", ">=", 350, "CD4 at least 350"),
                  R("age", ">=", 18, "Adult"), R("pregnant", "!=", 1, "Not pregnant")],
  "endpoints": ["inducible_log", "intact_dna_log", "cd8_act"]},
 {"code": "TV", "name": "Therapeutic vaccine", "category": "Immune boosting",
  "mechanism": "Prime HIV-specific T cell responses to control rebound",
  "target": "Preserved CD4 and low exhaustion",
  "stage": "Phase 1 to 2", "cost_usd": 900, "available": True,
  "eligibility": [R("viral_load", "<", 200, "Viral load below 200 copies/mL"), R("cd4", ">=", 400, "CD4 at least 400"),
                  R("age", ">=", 18, "Adult")],
  "endpoints": ["cd4cd8_ratio", "cd8_act", "inducible_log"]},
 {"code": "GT", "name": "Gene therapy", "category": "Reservoir elimination",
  "mechanism": "Edit or protect cells to remove or resist infection",
  "target": "Low intact reservoir, younger adults",
  "stage": "Preclinical to phase 1", "cost_usd": 20000, "available": False,
  "eligibility": [R("viral_load", "<", 50, "Viral load below 50 copies/mL"), R("age", "<=", 50, "Age 50 or below"),
                  R("ckd", "!=", 1, "No chronic kidney disease"), R("pregnant", "!=", 1, "Not pregnant")],
  "endpoints": ["intact_dna_log", "total_dna_log"]},
 {"code": "LA", "name": "Long-acting ART", "category": "Treatment optimisation",
  "mechanism": "Injectable ART removing the daily pill burden",
  "target": "Adherence or access barriers",
  "stage": "Approved elsewhere, roll-out planning", "cost_usd": 700, "available": True,
  "eligibility": [R("viral_load", "<", 1000, "Viral load below 1000 copies/mL"), R("age", ">=", 18, "Adult"),
                  R("pregnant", "!=", 1, "Not pregnant")],
  "endpoints": ["viral_load", "art_adherence"]},
]

OPS = {"<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, ">=": lambda a, b: a >= b,
       "==": lambda a, b: a == b, "!=": lambda a, b: a != b}

def screen(participant, intervention):
    """Run the TPP eligibility rules. Missing data means 'unknown', never silently eligible."""
    results, eligible, unknown = [], True, False
    for r in intervention["eligibility"]:
        v = participant.get(r["field"])
        if v is None:
            # a missing 'not pregnant' style flag is treated as not flagged
            if r["op"] == "!=":
                results.append({**r, "value_seen": None, "pass": True, "note": "not recorded, assumed not flagged"}); continue
            results.append({**r, "value_seen": None, "pass": None, "note": "missing"}); unknown = True; continue
        ok = OPS[r["op"]](v, r["value"])
        results.append({**r, "value_seen": v, "pass": bool(ok)})
        if not ok: eligible = False
    status = "ineligible" if not eligible else ("needs data" if unknown else "eligible")
    return {"status": status, "criteria": results}
