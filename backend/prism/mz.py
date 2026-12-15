"""BRIDGE-HIV Prism Mile Zero Point of Care: worklist rules, visit records and exchange messages for national systems.
All thresholds are demonstration defaults. National guidelines and the treating clinician decide the real values."""
import os, json, urllib.request, urllib.error

DEFAULTS = {"vl_unsuppressed": 1000, "vl_low_level": 200, "cd4_low": 200, "adherence_low": 80, "tracing_days": 28}


def flags(rec, cfg=None):
    """Plain reasons a person needs attention, each with a suggested next step for the clinician to confirm."""
    c = {**DEFAULTS, **(cfg or {})}; out = []
    vl, cd4, ad = rec.get("viral_load"), rec.get("cd4"), rec.get("art_adherence")
    if vl is not None and vl >= c["vl_unsuppressed"]:
        out.append({"code": "vl_high", "level": "high", "reason": "Viral load %s copies/mL" % int(vl), "step": "Review adherence and barriers, then repeat viral load as the guideline advises"})
    elif vl is not None and vl >= c["vl_low_level"]:
        out.append({"code": "vl_low_level", "level": "medium", "reason": "Low level viral load %s copies/mL" % int(vl), "step": "Check adherence and repeat viral load at the next visit"})
    if cd4 is not None and cd4 < c["cd4_low"]:
        out.append({"code": "cd4_low", "level": "high", "reason": "CD4 %s cells/uL" % int(cd4), "step": "Screen for advanced disease and opportunistic infection as the guideline advises"})
    if ad is not None and ad < c["adherence_low"]:
        out.append({"code": "adherence", "level": "medium", "reason": "Adherence %s percent" % int(ad), "step": "Offer adherence support and consider a community refill point"})
    return out


def status(rec, cfg=None):
    f = flags(rec, cfg)
    return "action" if any(x["level"] == "high" for x in f) else "watch" if f else "stable"


def worklist(records, cfg=None, limit=100):
    rows = []
    for r in records:
        f = flags(r, cfg)
        if not f: continue
        score = sum(3 if x["level"] == "high" else 1 for x in f)
        rows.append({"participant_id": r["participant_id"], "age": r.get("age"), "sex": r.get("sex"), "facility": r.get("facility"), "status": status(r, cfg), "score": score, "flags": f})
    rows.sort(key=lambda x: (-x["score"], str(x["participant_id"])))
    return {"total": len(rows), "rows": rows[:limit], "rules": {**DEFAULTS, **(cfg or {})},
            "note": "Rule based list with the reason shown. Suggested steps are for the clinician to confirm. Decision support, not a diagnosis or a prescription."}


# ---------- exchange messages (HL7 FHIR R4 and DHIS2 data value sets); codes mapped to national terminology before live use
def fhir_bundle(rec, visits=()):
    pid = rec["participant_id"]; res = [{"resourceType": "Patient", "id": pid, "identifier": [{"system": "urn:bridge-hiv-prism:pseudonymous-code", "value": pid}],
                                          "gender": {"male": "male", "female": "female"}.get(str(rec.get("sex")).lower(), "unknown")}]
    def obs(i, code, display, val, unit, date=None):
        o = {"resourceType": "Observation", "id": i, "status": "final", "code": {"coding": [{"system": "http://loinc.org", "code": code, "display": display}]},
             "subject": {"reference": "Patient/" + pid}, "valueQuantity": {"value": val, "unit": unit}}
        if date: o["effectiveDateTime"] = date
        return o
    if rec.get("viral_load") is not None: res.append(obs(pid + "-vl", "20447-9", "HIV 1 RNA [#/volume] in Serum or Plasma by NAA with probe detection", rec["viral_load"], "copies/mL"))
    if rec.get("cd4") is not None: res.append(obs(pid + "-cd4", "24467-3", "CD4 cells [#/volume] in Blood", rec["cd4"], "cells/uL"))
    for k, v in enumerate(visits):
        d = v.get("date")
        if v.get("viral_load") is not None: res.append(obs("%s-vl-v%d" % (pid, k), "20447-9", "HIV 1 RNA", v["viral_load"], "copies/mL", d))
        if v.get("cd4") is not None: res.append(obs("%s-cd4-v%d" % (pid, k), "24467-3", "CD4 cells", v["cd4"], "cells/uL", d))
    return {"resourceType": "Bundle", "type": "collection", "entry": [{"resource": r} for r in res]}


def dhis2_valueset(records, period, org_unit, data_elements=None, cfg=None):
    """De-identified counts only. data_elements maps count names to DHIS2 data element ids supplied by the Ministry."""
    de = data_elements or {"on_art": "DE_ON_ART", "vl_tested": "DE_VL_TESTED", "vl_suppressed": "DE_VL_SUPPRESSED", "vl_unsuppressed": "DE_VL_UNSUPPRESSED"}
    c = {**DEFAULTS, **(cfg or {})}
    tested = [r for r in records if r.get("viral_load") is not None]; sup = [r for r in tested if r["viral_load"] < c["vl_unsuppressed"]]
    vals = {"on_art": len(records), "vl_tested": len(tested), "vl_suppressed": len(sup), "vl_unsuppressed": len(tested) - len(sup)}
    return {"dataSet": os.environ.get("PRISM_DHIS2_DATASET", "DATASET_ID"), "period": period, "orgUnit": org_unit,
            "dataValues": [{"dataElement": de[k], "value": str(v)} for k, v in vals.items()]}


SYSTEMS = [
    {"id": "smartcare", "name": "SmartCare Pro", "role": "Patient record", "env": "PRISM_SMARTCARE_URL", "direction": "two way (FHIR)"},
    {"id": "disa", "name": "DISA LAB", "role": "Viral load and infant diagnosis results", "env": "PRISM_DISA_URL", "direction": "read only"},
    {"id": "dhis2", "name": "DHIS2", "role": "National reporting", "env": "PRISM_DHIS2_URL", "direction": "counts out (no identifiers)"},
    {"id": "elmis", "name": "eLMIS", "role": "Medicine and test kit stock", "env": "PRISM_ELMIS_URL", "direction": "read only"},
    {"id": "chip", "name": "CHIP", "role": "Community follow up", "env": "PRISM_CHIP_URL", "direction": "referrals out"},
    {"id": "mydoctor", "name": "My Doctor", "role": "Consult and pay (no prescribing)", "env": "PRISM_MYDOCTOR_URL", "direction": "links"},
    {"id": "mymilezero", "name": "My MileZero", "role": "Patient next step and reminders", "env": "PRISM_MYMILEZERO_URL", "direction": "links"},
]


def systems_status():
    out = []
    for s in SYSTEMS:
        url = os.environ.get(s["env"], "")
        out.append({**{k: s[k] for k in ("id", "name", "role", "direction")}, "configured": bool(url), "url": url or None,
                    "state": "configured, sends from the outbox" if url else "not connected (needs a data sharing agreement and an address)"})
    return out


def deliver(system_id, payload, timeout=8):
    """Send one message to a configured system. Returns (ok, detail). Never raises."""
    s = next((x for x in SYSTEMS if x["id"] == system_id), None)
    url = os.environ.get(s["env"], "") if s else ""
    if not url: return False, "not configured"
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + os.environ["PRISM_%s_TOKEN" % system_id.upper()]} if os.environ.get("PRISM_%s_TOKEN" % system_id.upper()) else {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: return 200 <= r.status < 300, "HTTP %d" % r.status
    except (urllib.error.URLError, OSError, ValueError) as e:
        return False, str(e)[:120]
