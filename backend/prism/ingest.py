"""CSV import with automatic column mapping and a validation report, plus a FHIR bundle reader for SmartCare style exports."""
import csv, io, hashlib, math
from datetime import date
from .datadict import map_columns, validate_record, BY_NAME

def read_csv_text(text):
    text = text.lstrip("﻿")
    sample = text[:4096]
    try: dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error: dialect = csv.excel
    return list(csv.DictReader(io.StringIO(text), dialect=dialect))

def import_rows(rows, mapping_override=None, strict=False, default_origin="real", source="CSV upload"):
    if not rows: return {"ok": False, "error": "The file has no rows."}, []
    cols = list(rows[0].keys())
    mapping, unmapped = map_columns(cols)
    if mapping_override:
        for src, dst in mapping_override.items():
            if dst in BY_NAME: mapping[src] = dst
            elif dst in ("", None): mapping.pop(src, None)
        unmapped = [c for c in cols if c not in mapping]
    accepted, rejected, errs = [], [], []
    core_missing_total = {}
    for i, r in enumerate(rows, start=2):
        rec = {dst: r.get(src) for src, dst in mapping.items()}
        clean, e, missing = validate_record(rec)
        if "participant_id" not in clean:
            rejected.append({"row": i, "reason": "no participant code"}); continue
        for m in missing: core_missing_total[m] = core_missing_total.get(m, 0) + 1
        if strict and missing:
            rejected.append({"row": i, "reason": "missing core fields: " + ", ".join(missing)}); continue
        clean.setdefault("data_origin", default_origin); clean.setdefault("data_source", source)
        for x in e[:3]: errs.append({"row": i, "issue": x})
        accepted.append(clean)
    ids = [a["participant_id"] for a in accepted]
    dup = len(ids) - len(set(ids))
    report = {"ok": True, "rows": len(rows), "accepted": len(accepted), "rejected": rejected[:50], "n_rejected": len(rejected), "mapped": mapping, "unmapped": unmapped,
              "value_issues": errs[:50], "n_value_issues": len(errs), "core_missing": core_missing_total, "duplicate_ids_in_file": dup,
              "note": "Values that failed a check were left empty. Unmapped columns were ignored."}
    return report, accepted

# FHIR (HL7) reader. Codes must be confirmed against the SmartCare Pro terminology service before live use.
LOINC = {"20447-9": "viral_load", "25836-8": "viral_load", "24467-3": "cd4", "8480-6": "sbp", "39156-5": "bmi", "2345-7": "glucose", "2339-0": "glucose"}

def pseudo(pid, salt=""):
    return "SC-" + hashlib.sha256((salt + str(pid)).encode()).hexdigest()[:10].upper()

def fhir_to_records(bundle, salt=""):
    pats, obs = {}, {}
    for e in bundle.get("entry", []):
        r = e.get("resource", {}); t = r.get("resourceType")
        if t == "Patient":
            pid = pseudo(r.get("id"), salt); rec = pats.setdefault(pid, {"participant_id": pid, "data_source": "SmartCare", "data_origin": "real"})
            if r.get("gender") in ("female", "male"): rec["sex"] = r["gender"]
            bd = r.get("birthDate")
            if bd:
                try: rec["age"] = date.today().year - int(bd[:4])
                except ValueError: pass
        elif t == "Observation":
            ref = (r.get("subject") or {}).get("reference", "").split("/")[-1]
            pid = pseudo(ref, salt)
            for c in (r.get("code") or {}).get("coding", []):
                f = LOINC.get(c.get("code"))
                vq = r.get("valueQuantity") or {}
                if f and "value" in vq:
                    rec = obs.setdefault(pid, {}); v = float(vq["value"])
                    when = r.get("effectiveDateTime", "")
                    if f not in rec or when >= rec[f][1]: rec[f] = (v, when)
    out = []
    for pid, rec in pats.items():
        for f, (v, _) in obs.get(pid, {}).items(): rec[f] = v
        out.append(rec)
    for pid, o in obs.items():
        if pid not in pats:
            rec = {"participant_id": pid, "data_source": "SmartCare", "data_origin": "real"}; rec.update({f: v for f, (v, _) in o.items()}); out.append(rec)
    return out
