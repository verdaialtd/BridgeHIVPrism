"""Generated (synthetic) participants for demonstration and tests. Never real people.
Latent persistence states drive biology; intervention response depends on state and features,
so models have real heterogeneity to find. Everything is marked data_origin = generated."""
import numpy as np
from .datadict import INTERVENTION_CODES
from .geodata import GEO, AREAS

STATES = ["Quiescent, low reservoir", "Inducible and inflamed", "Intact dominant, deeply latent", "Exhausted with NCD burden"]
SITES = [  # generated Zambian sites: (cohort, provinces, share)
    ("Lusaka site", ["Lusaka", "Central", "Southern"], 0.45),
    ("Copperbelt site", ["Copperbelt", "North-Western", "Luapula"], 0.30),
    ("Northern and Eastern site", ["Northern", "Muchinga", "Eastern", "Western"], 0.25),
]
SEXMOD = {"BL": 0.0, "LRA": 0.0, "TV": 0.0, "GT": 0.0, "LA": 0.0}
sig = lambda x: 1 / (1 + np.exp(-x))

def logits(df):
    """True (hidden) response logit per intervention, as a DataFrame-like dict of arrays."""
    s = df["_state"].values
    z = lambda c: (df[c].values)
    age, ad, dist = z("age"), z("art_adherence"), z("distance_km")
    il6, ca, intact = z("il6"), z("ca_rna_log"), z("intact_dna_log")
    ratio, pd1, ncd = z("cd4cd8_ratio"), z("pd1_cd4"), z("ncd_count")
    fem = (df["sex"].values == "female")
    subD = (df["hiv_subtype"].values == "D")
    L = {}
    L["BL"] = -0.9 + np.select([s == 1, s == 3], [1.9, 0.3], 0) + 0.45 * (ca - 3.0) + 0.05 * (il6 - 6)
    L["LRA"] = -0.9 + np.select([s == 0, s == 2, s == 1], [1.3, 0.6, -0.9], 0) - 0.04 * (pd1 - 25) + 0.5 * (ratio - 1.0) - 0.3 * fem * subD
    L["TV"] = -0.8 + np.select([s == 0, s == 2, s == 3], [1.1, 0.8, -1.4], 0) + 0.9 * (ratio - 1.0) - 0.04 * (pd1 - 25) - 0.7 * (fem & subD)
    L["GT"] = -1.0 + np.select([s == 0, s == 2], [1.1, -1.2], 0) - 0.035 * (age - 40) - 0.4 * (intact - 2.5) - 0.3 * ncd
    L["LA"] = -0.2 + 0.4 * (s == 3) + 0.035 * (80 - ad) + 0.012 * dist
    return L

def generate(n=1500, seed=7, trial_share=0.7, exvivo_share=0.55):
    import pandas as pd
    rng = np.random.default_rng(seed)
    rows = []
    shares = np.array([x[2] for x in SITES])
    cidx = rng.choice(len(SITES), size=n, p=shares / shares.sum())
    for i in range(n):
        c = "Zambia"; site = SITES[cidx[i]]
        prov = rng.choice(site[1]); dist = rng.choice(list(GEO[c][prov]))
        la, lo = GEO[c][prov][dist]
        rural_p = {"Zambia": [0.45, 0.25, 0.30], "Uganda": [0.5, 0.2, 0.3], "South Africa": [0.4, 0.2, 0.4]}[c]
        area = rng.choice(["rural", "peri-urban", "suburban", "urban"], p=[0.40, 0.20, 0.15, 0.25])
        dev = {"rural": "low", "peri-urban": "medium", "suburban": "medium", "urban": "high"}[area]
        if rng.random() < 0.15: dev = rng.choice(["low", "medium", "high"])
        sex = rng.choice(["female", "male"], p=[0.62, 0.38])
        subtype = rng.choice(["A", "C", "D", "other"], p={"Zambia": [0.03, 0.92, 0.01, 0.04], "Uganda": [0.45, 0.02, 0.45, 0.08], "South Africa": [0.01, 0.97, 0.0, 0.02]}[c])
        age = float(np.clip(rng.normal(41 if c != "Uganda" else 45, 10), 19, 72))
        state = int(rng.choice(4, p=[0.30, 0.28, 0.24, 0.18]))
        if age > 52 and rng.random() < 0.4: state = 3
        yoa = float(np.clip(rng.gamma(3.0, 2.2) + 1, 1, min(age - 18, 24)))
        ydx = yoa + float(rng.exponential(0.8))
        adher = float(np.clip(rng.normal(88 if area == "urban" else 80, 12), 30, 100))
        d = {"participant_id": "GEN-%s-%04d" % ({"Zambia": "ZM", "Uganda": "UG", "South Africa": "ZA"}[c], i + 1),
             "data_origin": "generated", "country": c, "province": prov, "district": dist, "lat": la + rng.normal(0, .05), "lon": lo + rng.normal(0, .05),
             "area_type": area, "development_level": dev, "sex": sex, "hiv_subtype": subtype, "age": round(age), "_state": state,
             "years_on_art": round(yoa, 1), "years_since_dx": round(ydx, 1), "art_adherence": round(adher), "area_name": (AREAS.get(dist) or [dist + " ward " + str(rng.integers(1, 9))])[int(rng.integers(0, len(AREAS.get(dist) or [0])))]}
        coh = (site[0], "BRIDGE-HIV", "Generated demonstration site", "research")
        d.update({"cohort": coh[0], "programme": coh[1], "institution": coh[2], "institution_type": coh[3],
                  "facility": "Demo facility %s %d" % (dist, rng.integers(1, 3)), "study_type": rng.choice(["observational", "interventional", "routine care"], p=[.35, .5, .15]),
                  "data_source": rng.choice(["SmartCare", "cohort", "manual entry", "CSV upload"], p=[.3, .45, .15, .1]),
                  "recruitment_channel": rng.choice(["clinic referral", "SmartCare extract", "community outreach", "existing cohort"]),
                  "consent": "research", "enrol_year": int(rng.integers(2018, 2027)),
                  "livelihood": rng.choice(["subsistence farming", "informal trade", "formal employment", "casual labour", "student", "unemployed"], p=[.2, .25, .2, .15, .05, .15]),
                  "income_band": int(np.clip(rng.normal({"rural": 2, "peri-urban": 2.6, "suburban": 3.0, "urban": 3.4}[area], 1), 1, 5).round()),
                  "food_insecure": int(rng.random() < {"rural": .4, "peri-urban": .3, "suburban": .22, "urban": .15}[area]),
                  "distance_km": round(float(rng.gamma(2, {"rural": 14, "peri-urban": 6, "suburban": 4, "urban": 2.5}[area])), 1),
                  "art_regimen": rng.choice(["TLD", "TLE", "second line", "other"], p=[.7, .12, .12, .06]),
                  "sample_types": "PBMC; plasma" + ("; tissue" if rng.random() < .1 else ""),
                  "contraceptive_use": rng.choice(["none", "oral", "injectable", "implant", "IUD", "condom only"]) if sex == "female" else "not applicable",
                  "pregnant": int(sex == "female" and age < 40 and rng.random() < 0.04)})
        # biology by state
        mu = {0: dict(tot=2.4, intact=1.6, ca=2.2, ind=1.2, il6=3.5, crp=2, scd=1500, ratio=1.4, act=8, pd1=18, cx=9, cd4=620),
              1: dict(tot=3.2, intact=2.3, ca=3.6, ind=2.9, il6=9, crp=6, scd=2300, ratio=0.9, act=18, pd1=28, cx=16, cd4=480),
              2: dict(tot=3.5, intact=3.1, ca=2.4, ind=1.5, il6=4.5, crp=3, scd=1700, ratio=1.1, act=11, pd1=22, cx=11, cd4=540),
              3: dict(tot=3.1, intact=2.4, ca=3.0, ind=2.2, il6=12, crp=9, scd=2900, ratio=0.6, act=26, pd1=42, cx=13, cd4=360)}[state]
        n_ = rng.normal
        d["total_dna_log"] = round(max(.5, n_(mu["tot"], .35)), 2); d["intact_dna_log"] = round(max(-.5, n_(mu["intact"], .35)), 2)
        d["ca_rna_log"] = round(max(.5, n_(mu["ca"], .4)), 2); d["inducible_log"] = round(max(-.5, n_(mu["ind"], .4)), 2)
        d["il6"] = round(max(.5, n_(mu["il6"], mu["il6"] * .25)), 1); d["crp"] = round(max(.1, n_(mu["crp"], mu["crp"] * .35)), 1)
        d["scd14"] = round(max(500, n_(mu["scd"], 350))); d["cd4cd8_ratio"] = round(max(.15, n_(mu["ratio"], .2)), 2)
        d["cd8_act"] = round(float(np.clip(n_(mu["act"], 4), 1, 80)), 1); d["pd1_cd4"] = round(float(np.clip(n_(mu["pd1"], 6), 2, 90)), 1)
        d["cxcr3_tcm"] = round(float(np.clip(n_(mu["cx"], 3), 1, 60)), 1)
        d["cd4"] = int(max(80, n_(mu["cd4"], 120))); d["cd4_nadir"] = int(max(5, d["cd4"] - abs(n_(250, 120))))
        pct = float(np.clip(n_(36 + (d["cd4cd8_ratio"] - 1) * 8, 5), 8, 70)); lym = d["cd4"] / (pct / 100) / 1000
        d["cd4_pct"] = round(pct, 1); d["lymph_abs"] = round(lym, 2); d["cd8_abs"] = int(d["cd4"] / d["cd4cd8_ratio"]); d["cd8_pct"] = round(min(80, d["cd8_abs"] / (lym * 1000) * 100), 1)
        d["wbc"] = round(lym / 0.3, 2); d["hgb"] = round(float(n_(13 if sex == "female" else 15, 1.4)), 1); d["plt"] = int(max(60, n_(270, 60)))
        d["time_suppressed"] = round(max(0.0, yoa - float(rng.exponential(0.8))), 1)
        sup = rng.random() < 0.93
        d["viral_load"] = int(rng.choice([20, 40, 49, 30]) if sup else rng.integers(200, 20000))
        d["bmi"] = round(float(np.clip(n_(25 + (state == 3) * 3 + (area == "urban") * 1.5, 4.2), 15, 45)), 1)
        d["sbp"] = int(np.clip(n_(122 + (state == 3) * 14 + (age - 40) * .4, 14), 90, 210))
        d["glucose"] = round(float(np.clip(n_(5.2 + (state == 3) * .9, .8), 3.5, 20)), 1)
        d["hypertension"] = int(d["sbp"] > 140 or rng.random() < 0.05)
        d["diabetes"] = int(d["glucose"] > 7 or rng.random() < 0.02)
        d["ckd"] = int(rng.random() < 0.03 + (state == 3) * .06); d["cvd"] = int(rng.random() < 0.02 + (state == 3) * .05)
        d["coinfection_count"] = int(rng.poisson(0.3 + (state == 3) * .4)); d["who_stage"] = int(rng.choice([1, 2, 3, 4], p=[.35, .3, .25, .1])); d["tb_history"] = int(rng.random() < .15)
        d["batch_id"] = "B%02d" % int(rng.integers(1, 9)); d["assay_platform"] = rng.choice(["ddPCR", "ddPCR", "qPCR"], p=[.6, .25, .15])
        d["reagent_lot"] = "L%d" % int(rng.integers(1, 5)); d["sample_quality"] = rng.choice(["good", "acceptable", "poor"], p=[.7, .22, .08])
        d["sample_transport_hours"] = round(float(rng.gamma(2, 3)), 1); d["smoking"] = int(rng.random() < (0.22 if sex == "male" else 0.04))
        rows.append(d)
    df = pd.DataFrame(rows)
    # batch effects on lab values: a small shift per batch (the kind of confounder a model must not learn)
    bshift = {b: float(rng.normal(0, 0.25)) for b in sorted(df["batch_id"].unique())}
    sh = df["batch_id"].map(bshift).values
    for c in ("inducible_log", "ca_rna_log", "total_dna_log"):
        df[c] = (df[c] + sh).round(2)
    df["il6"] = (df["il6"] * np.exp(sh)).round(1)
    df["ncd_count"] = df[["hypertension", "diabetes", "ckd", "cvd"]].sum(axis=1)
    L = logits(df)
    in_trial = rng.random(n) < trial_share
    arm = rng.choice(INTERVENTION_CODES, size=n)
    ev_mask = rng.random(n) < exvivo_share
    for c in INTERVENTION_CODES:
        ev = 22 + 14 * (L[c] + 0.9) + rng.normal(0, 9, n)
        df["exvivo_" + c] = np.where(ev_mask, np.round(np.clip(ev, -20, 98), 1), np.nan)
    resp = np.zeros(n); delta = np.zeros(n)
    for c in INTERVENTION_CODES:
        m = arm == c
        p = sig(L[c])[m]
        r = (rng.random(m.sum()) < p).astype(int)
        resp[m] = r
        delta[m] = np.round(np.where(r == 1, rng.normal(-55, 18, m.sum()), rng.normal(-5, 20, m.sum())), 1)
    df["intervention_assigned"] = np.where(in_trial, arm, None)
    df["outcome_week"] = np.where(in_trial, 24, np.nan)
    df["outcome_response"] = np.where(in_trial, resp, np.nan)
    df["outcome_delta"] = np.where(in_trial, delta, np.nan)
    for c in INTERVENTION_CODES: df["_true_" + c] = sig(L[c]).round(3)
    return df
