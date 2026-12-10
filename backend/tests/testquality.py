"""Planted error tests: the quality control layer must catch what we put in."""
import numpy as np
from prism import quality

def test_planted_range_and_inconsistency_found(gen):
    df = gen.copy()
    df.loc[df.index[0], "cd4"] = 5000
    df.loc[df.index[1], "age"] = 150
    rg = {r["field"]: r for r in quality.ranges(df)}
    assert "age" in rg and df.loc[df.index[1], "participant_id"] in rg["age"]["ids"]
    cons = quality.consistency(df)
    assert any(c["flagged"] >= 1 for c in cons if c["rule"].startswith("CD4 count"))

def test_code_variants_linked(gen):
    df = gen.copy().head(200); df.loc[df.index[5], "participant_id"] = "gen zm 0001"
    df.loc[df.index[6], "participant_id"] = "GEN-ZM-0001"
    cols = ["age", "cd4"]
    X = df[cols].apply(lambda c: (c - c.mean()) / c.std()).fillna(0).values
    L = quality.linking(df, X, cols)
    assert any(v["a"] and v["b"] for v in L["code_variants"])
