import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
from prism import synth, engine, catalogue

@pytest.fixture(scope="session")
def gen():
    return synth.generate(700, seed=3)

@pytest.fixture(scope="session")
def trained(gen):
    out, models, X = engine.train(gen, catalogue.DEFAULT_INTERVENTIONS, seed=7, folds=3)
    return out, models, X
