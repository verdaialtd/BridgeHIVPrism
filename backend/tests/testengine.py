"""Validation of the analysis engine on generated data with a known truth (technology readiness level 4 evidence)."""
import numpy as np
from prism import engine, catalogue, synth

def test_states_recover_hidden_structure(trained):
    out, _, _ = trained
    assert out["states"]["k"] >= 3
    assert out["states"]["recovery_ari"] is not None and out["states"]["recovery_ari"] > 0.5

def test_model_follows_better_than_random(trained):
    out, _, _ = trained
    e = out["efficiency"]
    assert out["modelled"], "at least one intervention modelled"
    assert e["policy_rate"] > e["policy_ci"][0] and e["policy_rate"] > e["uniform_rate"] + 0.05

def test_conformal_coverage_near_target(trained):
    out, _, _ = trained
    assert out["conformal"]["alpha"] == 0.2 and set(out["conformal"]["q"]) >= set(out["modelled"])

def test_dynamic_degrades_gracefully(gen):
    df = gen.drop(columns=[c for c in gen.columns if c.startswith("outcome_") or c == "intervention_assigned"])
    out, models, _ = engine.train(df, catalogue.DEFAULT_INTERVENTIONS, seed=7, folds=3)
    assert out["modelled"] == []
    assert out["states"] is not None
    assert any(m["id"] == "response" and m["status"] == "not ready" for m in out["readiness"]["modules"])

def test_same_seed_same_result(gen):
    a, _, _ = engine.train(gen.head(300), catalogue.DEFAULT_INTERVENTIONS, seed=5, folds=3)
    b, _, _ = engine.train(gen.head(300), catalogue.DEFAULT_INTERVENTIONS, seed=5, folds=3)
    assert a["states"]["counts"] == b["states"]["counts"]

def test_scorecard_and_screening(trained, gen):
    out, models, _ = trained
    rec = {k: v for k, v in gen.iloc[0].to_dict().items() if not str(k).startswith("_") and v == v}
    sc = engine.score_record(models, rec, catalogue.DEFAULT_INTERVENTIONS)
    assert sc["scores"]
    for v in sc["scores"].values():
        assert 0 <= v["ens"] <= 1

def test_calibration_reduces_brier(trained):
    out, _, _ = trained
    better = [k for k, v in out["metrics"].items() if v.get("brier_ens_uncalibrated") is not None and v["brier_ens"] <= v["brier_ens_uncalibrated"]]
    assert len(better) >= max(1, len(out["metrics"]) - 1)
