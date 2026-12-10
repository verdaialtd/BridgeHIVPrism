"""Data dictionary: every field the platform captures, grouped by the three pillars.
tier: core = bare minimum for a trial run, rec = recommended, opt = optional."""
import re

INTERVENTION_CODES = ["BL", "LRA", "TV", "GT", "LA"]

def F(name, label, group, typ="num", tier="opt", unit="", allowed=None, lo=None, hi=None, aliases=(), pillar="routine"):
    return dict(name=name, label=label, group=group, type=typ, tier=tier, unit=unit,
                allowed=allowed, min=lo, max=hi, aliases=list(aliases), pillar=pillar)

SEX = ["female", "male"]
SUBTYPES = ["A", "C", "D", "other"]
FIELDS = [
 # Recruitment and mapping categories
 F("participant_id", "Participant code (pseudonymous)", "Recruitment and mapping", "str", "core", aliases=["id", "pid", "subject_id", "study_id", "ptid"], pillar="mapping"),
 F("data_origin", "Data origin", "Recruitment and mapping", "cat", "core", allowed=["generated", "real"], aliases=["origin"], pillar="mapping"),
 F("data_source", "Data source", "Recruitment and mapping", "cat", "rec", allowed=["SmartCare", "manual entry", "cohort", "laboratory", "CSV upload"], aliases=["source"], pillar="mapping"),
 F("facility", "Health centre or facility", "Recruitment and mapping", "str", "rec", aliases=["clinic", "health_centre", "health_center", "site"], pillar="mapping"),
 F("institution", "Institution", "Recruitment and mapping", "str", "rec", aliases=["lab", "hospital"], pillar="mapping"),
 F("institution_type", "Institution type", "Recruitment and mapping", "cat", "rec", allowed=["academic", "research", "clinic", "non-academic", "community"], aliases=["inst_type"], pillar="mapping"),
 F("cohort", "Cohort", "Recruitment and mapping", "str", "core", aliases=["study", "cohort_name"], pillar="mapping"),
 F("programme", "Programme", "Recruitment and mapping", "str", "rec", aliases=["program"], pillar="mapping"),
 F("study_type", "Study type", "Recruitment and mapping", "cat", "rec", allowed=["routine care", "observational", "interventional"], aliases=["design"], pillar="mapping"),
 F("recruitment_channel", "Recruitment channel", "Recruitment and mapping", "cat", "opt", allowed=["clinic referral", "SmartCare extract", "community outreach", "self referral", "existing cohort"], aliases=["recruitment"], pillar="mapping"),
 F("consent", "Consent given", "Recruitment and mapping", "cat", "rec", allowed=["research", "broad", "routine only"], aliases=["consent_status"], pillar="mapping"),
 F("enrol_year", "Enrolment year", "Recruitment and mapping", "num", "opt", lo=1995, hi=2035, aliases=["enrollment_year"], pillar="mapping"),
 # Geography and livelihood layers
 F("country", "Country", "Geography and livelihood", "cat", "rec", allowed=["Zambia", "Uganda", "South Africa"], aliases=["nation"], pillar="mapping"),
 F("province", "Province or region", "Geography and livelihood", "str", "rec", aliases=["region", "state"], pillar="mapping"),
 F("district", "District", "Geography and livelihood", "str", "rec", aliases=["subdistrict"], pillar="mapping"),
 F("area_name", "Name of area", "Geography and livelihood", "str", "opt", aliases=["ward", "compound", "village", "location"], pillar="mapping"),
 F("area_type", "Urban, peri-urban, suburban or rural", "Geography and livelihood", "cat", "rec", allowed=["urban", "peri-urban", "suburban", "rural"], aliases=["setting", "residence", "urbanicity"], pillar="mapping"),
 F("development_level", "Development level of area", "Geography and livelihood", "cat", "rec", allowed=["low", "medium", "high"], aliases=["dev_level"], pillar="mapping"),
 F("lat", "Latitude", "Geography and livelihood", "num", "opt", lo=-35, hi=5, aliases=["latitude"], pillar="mapping"),
 F("geotag_source", "How the location was set", "Geography and livelihood", "cat", "opt", allowed=["district centre", "area gazetteer", "device GPS", "manual"], pillar="mapping"),
 F("lon", "Longitude", "Geography and livelihood", "num", "opt", lo=10, hi=40, aliases=["longitude", "lng"], pillar="mapping"),
 F("livelihood", "Livelihood", "Geography and livelihood", "cat", "rec", allowed=["subsistence farming", "informal trade", "formal employment", "casual labour", "student", "unemployed", "other"], aliases=["occupation", "employment"], pillar="mapping"),
 F("income_band", "Household income band (1 low to 5 high)", "Geography and livelihood", "num", "rec", lo=1, hi=5, aliases=["income", "wealth_quintile", "ses"], pillar="mapping"),
 F("food_insecure", "Food insecure (0 or 1)", "Geography and livelihood", "num", "opt", lo=0, hi=1, aliases=["food_insecurity"], pillar="mapping"),
 F("distance_km", "Distance to facility", "Geography and livelihood", "num", "rec", "km", lo=0, hi=300, aliases=["distance", "dist_to_clinic"], pillar="mapping"),
 # Demographics
 F("age", "Age", "Demographics", "num", "core", "years", lo=0, hi=100, aliases=["age_years", "age_at_enrolment"]),
 F("sex", "Sex", "Demographics", "cat", "core", allowed=SEX, aliases=["gender"]),
 F("contraceptive_use", "Contraceptive use (women)", "Demographics", "cat", "opt", allowed=["none", "oral", "injectable", "implant", "IUD", "condom only", "not applicable"], aliases=["contraception", "family_planning"]),
 F("pregnant", "Pregnant (0 or 1)", "Demographics", "num", "opt", lo=0, hi=1, aliases=["pregnancy"]),
 # Pillar 1: routine care
 F("hiv_subtype", "HIV-1 subtype", "Routine care history", "cat", "rec", allowed=SUBTYPES, aliases=["subtype", "clade"]),
 F("years_since_dx", "Years since HIV diagnosis", "Routine care history", "num", "rec", "years", lo=0, hi=45, aliases=["time_since_diagnosis"]),
 F("years_on_art", "Years on ART", "Routine care history", "num", "rec", "years", lo=0, hi=40, aliases=["art_duration", "years_on_treatment", "art_years"]),
 F("art_regimen", "ART regimen", "Routine care history", "cat", "rec", allowed=["TLD", "TLE", "AZT-3TC-NVP", "second line", "other"], aliases=["regimen", "art"]),
 F("art_adherence", "ART adherence", "Routine care history", "num", "rec", "%", lo=0, hi=100, aliases=["adherence", "adherence_pct"]),
 F("viral_load", "Viral load (latest)", "Routine care history", "num", "core", "copies/mL", lo=0, hi=1e7, aliases=["vl", "hiv_rna", "viral_load_copies", "plasma_vl"]),
 F("cd4", "CD4 count (latest)", "Routine care history", "num", "core", "cells/uL", lo=0, hi=3000, aliases=["cd4_count", "cd4_cells"]),
 F("cd4_pct", "CD4 % of lymphocytes", "Routine care history", "num", "opt", "%", lo=0, hi=100, aliases=["cd4r", "cd4_percent"]),
 F("cd8_abs", "CD8 absolute count", "Routine care history", "num", "opt", "cells/uL", lo=0, hi=5000, aliases=["cd8a", "cd8_count"]),
 F("cd8_pct", "CD8 % of lymphocytes", "Routine care history", "num", "opt", "%", lo=0, hi=100, aliases=["cd8r", "cd8_percent"]),
 F("wbc", "White cell count", "Routine care history", "num", "opt", "x10^9/L", lo=0, hi=100, aliases=["white_cell_count"]),
 F("hgb", "Haemoglobin", "Routine care history", "num", "opt", "g/dL", lo=2, hi=25, aliases=["hemoglobin", "haemoglobin"]),
 F("plt", "Platelet count", "Routine care history", "num", "opt", "x10^9/L", lo=0, hi=1500, aliases=["platelets", "platelet_count"]),
 F("neut_abs", "Neutrophils (absolute)", "Routine care history", "num", "opt", "x10^9/L", lo=0, hi=50, aliases=["neua", "neutrophils"]),
 F("lymph_abs", "Lymphocytes (absolute)", "Routine care history", "num", "opt", "x10^9/L", lo=0, hi=50, aliases=["lyma", "lymphocytes"]),
 F("mono_abs", "Monocytes (absolute)", "Routine care history", "num", "opt", "x10^9/L", lo=0, hi=20, aliases=["mona", "monocytes"]),
 F("time_suppressed", "Years with viral load below 1000", "Routine care history", "num", "rec", "years", lo=0, hi=40, aliases=["time_on_art_1000", "time_suppressed_years"]),
 F("vl_censored", "Viral load below detection limit (0 or 1)", "Routine care history", "num", "opt", lo=0, hi=1, aliases=["vl_ldl"]),
 F("visit_count", "Number of clinic or lab visits on record", "Routine care history", "num", "opt", lo=0, hi=500, aliases=["visits"]),
 F("cd4_nadir", "CD4 nadir", "Routine care history", "num", "rec", "cells/uL", lo=0, hi=3000, aliases=["nadir_cd4"]),
 F("who_stage", "WHO clinical stage at start", "Routine care history", "num", "opt", lo=1, hi=4, aliases=["who"]),
 F("tb_history", "Tuberculosis history (0 or 1)", "Routine care history", "num", "opt", lo=0, hi=1, aliases=["tb"]),
 # NCDs and co-infections
 F("hypertension", "Hypertension (0 or 1)", "NCDs and co-infections", "num", "rec", lo=0, hi=1, aliases=["htn"]),
 F("diabetes", "Diabetes (0 or 1)", "NCDs and co-infections", "num", "rec", lo=0, hi=1, aliases=["dm"]),
 F("ckd", "Chronic kidney disease (0 or 1)", "NCDs and co-infections", "num", "opt", lo=0, hi=1, aliases=["kidney_disease"]),
 F("cvd", "Cardiovascular disease (0 or 1)", "NCDs and co-infections", "num", "opt", lo=0, hi=1, aliases=["heart_disease"]),
 F("bmi", "Body mass index", "NCDs and co-infections", "num", "rec", "kg/m2", lo=10, hi=60, aliases=["body_mass_index"]),
 F("sbp", "Systolic blood pressure", "NCDs and co-infections", "num", "opt", "mmHg", lo=60, hi=260, aliases=["systolic"]),
 F("glucose", "Fasting glucose", "NCDs and co-infections", "num", "opt", "mmol/L", lo=2, hi=30, aliases=["fasting_glucose", "fbg"]),
 F("coinfection_count", "Number of co-infections (HBV, HCV, TB, other)", "NCDs and co-infections", "num", "opt", lo=0, hi=6, aliases=["coinfections"]),
 # Pillar 3: laboratory and experimental
 F("sample_types", "Samples held", "Laboratory and experimental", "str", "rec", aliases=["samples"], pillar="lab"),
 F("batch_id", "Processing batch", "Laboratory and experimental", "str", "rec", aliases=["batch", "run_id"], pillar="lab"),
 F("assay_platform", "Measurement platform", "Laboratory and experimental", "str", "rec", aliases=["platform", "assay_method"], pillar="lab"),
 F("reagent_lot", "Reagent lot", "Laboratory and experimental", "str", "opt", aliases=["lot", "kit_lot"], pillar="lab"),
 F("sample_quality", "Sample quality", "Laboratory and experimental", "cat", "rec", allowed=["good", "acceptable", "poor"], aliases=["quality"], pillar="lab"),
 F("sample_transport_hours", "Hours from collection to processing", "Laboratory and experimental", "num", "opt", "h", lo=0, hi=240, aliases=["transport_hours", "time_to_processing"], pillar="lab"),
 F("smoking", "Smoking (0 or 1)", "NCDs and co-infections", "num", "opt", lo=0, hi=1, aliases=["smoker"]),
 F("medications_other", "Other medications", "NCDs and co-infections", "str", "opt", aliases=["comedication", "concomitant_medication"]),
 F("total_dna_log", "Total HIV DNA (log10 copies per million cells)", "Laboratory and experimental", "num", "rec", "log10", lo=0, hi=7, aliases=["total_hiv_dna", "total_dna"], pillar="lab"),
 F("intact_dna_log", "Intact proviral DNA (log10 per million cells)", "Laboratory and experimental", "num", "rec", "log10", lo=-1, hi=6, aliases=["intact_dna", "ipda", "intact_ipda"], pillar="lab"),
 F("ca_rna_log", "Cell-associated HIV RNA (log10)", "Laboratory and experimental", "num", "rec", "log10", lo=0, hi=7, aliases=["ca_rna", "carna"], pillar="lab"),
 F("inducible_log", "Inducible reservoir, msRNA (log10)", "Laboratory and experimental", "num", "rec", "log10", lo=-1, hi=6, aliases=["inducible", "tilda", "msrna", "squhivla"], pillar="lab"),
 F("il6", "Interleukin 6", "Laboratory and experimental", "num", "rec", "pg/mL", lo=0, hi=200, aliases=["il_6"], pillar="lab"),
 F("crp", "C-reactive protein", "Laboratory and experimental", "num", "opt", "mg/L", lo=0, hi=300, aliases=["hscrp"], pillar="lab"),
 F("scd14", "Soluble CD14", "Laboratory and experimental", "num", "opt", "ng/mL", lo=0, hi=10000, aliases=["sCD14"], pillar="lab"),
 F("cd4cd8_ratio", "CD4:CD8 ratio", "Laboratory and experimental", "num", "rec", lo=0, hi=5, aliases=["cd4_cd8", "cd4_cd8_ratio"], pillar="lab"),
 F("cd8_act", "Activated CD8 T cells (HLA-DR+CD38+)", "Laboratory and experimental", "num", "rec", "%", lo=0, hi=100, aliases=["cd8_activation"], pillar="lab"),
 F("pd1_cd4", "PD-1 on CD4 T cells", "Laboratory and experimental", "num", "opt", "%", lo=0, hi=100, aliases=["pd1"], pillar="lab"),
 F("cxcr3_tcm", "CXCR3+ central memory CD4 T cells", "Laboratory and experimental", "num", "opt", "%", lo=0, hi=100, aliases=["cxcr3"], pillar="lab"),
] + [
 F("exvivo_" + c, "Ex vivo reservoir reduction, " + c, "Laboratory and experimental", "num", "opt", "%", lo=-50, hi=100, aliases=["exvivo" + c], pillar="lab")
 for c in INTERVENTION_CODES
] + [
 # Trial and outcome
 F("intervention_assigned", "Intervention assigned", "Trial and outcome", "cat", "rec", allowed=INTERVENTION_CODES, aliases=["arm", "intervention", "treatment_arm"], pillar="trial"),
 F("outcome_week", "Outcome assessed at week", "Trial and outcome", "num", "rec", "weeks", lo=0, hi=300, aliases=["endpoint_week"], pillar="trial"),
 F("outcome_response", "Responder at endpoint (0 or 1)", "Trial and outcome", "num", "rec", lo=0, hi=1, aliases=["responder", "response", "outcome"], pillar="trial"),
 F("outcome_delta", "Change in inducible reservoir at endpoint", "Trial and outcome", "num", "opt", "%", lo=-100, hi=300, aliases=["delta_reservoir", "outcome_delta_pct"], pillar="trial"),
 # Omics layers (atlas): which molecular layers exist for a person, linked to the repository by sample code
 F("omics_genomics", "Host or viral genome data available (0 or 1)", "Omics layers", "num", "opt", lo=0, hi=1, aliases=["has_genomics"], pillar="lab"),
 F("omics_transcriptomics", "Transcriptome data available (0 or 1)", "Omics layers", "num", "opt", lo=0, hi=1, aliases=["has_rna"], pillar="lab"),
 F("omics_proteomics", "Proteome data available (0 or 1)", "Omics layers", "num", "opt", lo=0, hi=1, aliases=["has_proteomics"], pillar="lab"),
 F("omics_microbiome", "Microbiome data available (0 or 1)", "Omics layers", "num", "opt", lo=0, hi=1, aliases=["has_microbiome"], pillar="lab"),
 F("omics_sample_id", "Sample code in the omics repository", "Omics layers", "str", "opt", aliases=["biobank_id", "omics_id"], pillar="lab"),
]

BY_NAME = {f["name"]: f for f in FIELDS}
CORE = [f["name"] for f in FIELDS if f["tier"] == "core"]

# Numeric model features (order is fixed; the demo exports the same list)
STD_FEATURES = ["age", "female", "years_on_art", "years_since_dx", "time_suppressed", "art_adherence", "vl_log", "cd4", "cd4_nadir",
                "cd4_pct", "cd8_abs", "cd8_pct", "cd4cd8_ratio", "wbc", "hgb", "plt", "neut_abs", "lymph_abs", "mono_abs",
                "bmi", "sbp", "glucose", "ncd_count", "coinfection_count", "total_dna_log",
                "intact_dna_log", "ca_rna_log", "inducible_log", "il6", "crp", "scd14", "cd8_act", "pd1_cd4",
                "cxcr3_tcm", "distance_km", "income_band", "food_insecure",
                "subtype_A", "subtype_C", "subtype_D", "area_rural", "area_peri", "area_urban"]
NUM_FEATURES = STD_FEATURES + ["exvivo_" + c for c in INTERVENTION_CODES]

def norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

def alias_map():
    m = {}
    for f in FIELDS:
        m[norm(f["name"])] = f["name"]
        for a in f["aliases"]:
            m.setdefault(norm(a), f["name"])
    return m

def map_columns(columns):
    am = alias_map()
    mapping, unmapped = {}, []
    for c in columns:
        t = am.get(norm(c))
        if not t and (str(c).startswith("x_") or str(c).startswith("exvivo_")): t = str(c)
        if t and t not in mapping.values():
            mapping[c] = t
        else:
            unmapped.append(c)
    return mapping, unmapped

def is_custom(name):
    return name.startswith("x_") or (name.startswith("exvivo_") and name not in BY_NAME)

def coerce_custom(name, value):
    s = str(value).strip()
    if s == "" or s.lower() in ("na", "n/a", "nan", "null", "none", "."): return None, None
    try: return float(s.replace(",", ".")), None
    except ValueError: return s[:200], None

def coerce(field, value):
    """Return (value, error)."""
    if field not in BY_NAME and is_custom(field): return coerce_custom(field, value)
    if value is None or (isinstance(value, float) and value != value):
        return None, None
    s = str(value).strip()
    if s == "" or s.lower() in ("na", "n/a", "nan", "null", "none", "."):
        return None, None
    f = BY_NAME[field]
    if f["type"] == "num":
        try:
            v = float(s.replace(",", "").replace("<", "").replace(">", ""))
        except ValueError:
            return None, "not a number"
        if f["min"] is not None and v < f["min"]: return None, "below %s" % f["min"]
        if f["max"] is not None and v > f["max"]: return None, "above %s" % f["max"]
        return v, None
    if f["type"] == "cat":
        for a in f["allowed"]:
            if a.lower() == s.lower():
                return a, None
        syn = {"f": "female", "m": "male", "woman": "female", "man": "male", "1": "female"}
        if field == "sex" and s.lower() in ("f", "m", "woman", "man"):
            return syn[s.lower()], None
        if field == "hiv_subtype":
            u = s.upper().replace("SUBTYPE", "").strip()
            if u in ("A", "A1", "C", "D"): return u[0], None
            return "other", None
        if field == "area_type":
            l = s.lower()
            if l.startswith("peri"): return "peri-urban", None
            if l.startswith("sub"): return "suburban", None
        return None, "not an allowed value"
    return s, None

def validate_record(rec):
    """Clean a record dict; return (clean, errors, missing_core)."""
    clean, errors = {}, []
    for k, v in rec.items():
        if k not in BY_NAME and not is_custom(k):
            continue
        cv, err = coerce(k, v)
        if err: errors.append("%s: %s (%r)" % (k, err, v))
        elif cv is not None: clean[k] = cv
    if "lat" not in clean and "lon" not in clean:
        from .geodata import GEO
        ll = GEO.get(clean.get("country"), {}).get(clean.get("province"), {}).get(clean.get("district"))
        if ll: clean["lat"], clean["lon"], clean["geotag_source"] = ll[0], ll[1], "district centre"
    missing = [c for c in CORE if c not in clean]
    return clean, errors, missing

def dictionary_payload():
    return {"fields": FIELDS, "core": CORE, "interventions": INTERVENTION_CODES}
