import io
from prism import ingest, lisimport, datadict

def test_aliases_mapped_and_bad_rows_rejected():
    rows = [{"Study ID": "A001", "Age (years)": "34", "Gender": "F", "CD4 count": "420", "Viral load": "<20"},
            {"Study ID": "", "Age (years)": "40", "Gender": "M", "CD4 count": "300", "Viral load": "100"}]
    rep, acc = ingest.import_rows(rows)
    assert rep["accepted"] == 1 and rep["n_rejected"] == 1
    assert acc[0]["participant_id"] == "A001"

def test_out_of_range_value_dropped_not_stored():
    rep, acc = ingest.import_rows([{"participant_id": "A1", "age": "250", "cd4": "400"}])
    assert "age" not in acc[0] and rep["n_value_issues"] == 1

def test_no_id_column_rejects_everything():
    rep, acc = ingest.import_rows([{"age": "30", "cd4": "400"}])
    assert acc == [] and rep["n_rejected"] == 1

def test_viral_load_censoring():
    assert lisimport.num("< 20") == (20.0, 1)
    assert lisimport.num("Target not detected") == (None, 1)
    assert lisimport.num("1,5") == (1.5, 0)

def test_geotag_filled_from_district():
    clean, errs, miss = datadict.validate_record({"participant_id": "Z1", "country": "Zambia", "province": "Copperbelt", "district": "Kitwe"})
    assert clean["geotag_source"] == "district centre" and -13 < clean["lat"] < -12 and 28 < clean["lon"] < 29

def test_area_type_suburban_accepted():
    clean, errs, miss = datadict.validate_record({"participant_id": "Z2", "area_type": "Suburban"})
    assert clean["area_type"] == "suburban" and not errs


def test_omics_fields_validate():
    from prism import datadict as d
    v, e = d.coerce("omics_proteomics", "1")
    assert v == 1.0 and e is None
    assert d.coerce("omics_genomics", "2")[1] == "above 1"
