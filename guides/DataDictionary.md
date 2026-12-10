# Data dictionary

Generated from backend/prism/datadict.py. Tier: core means the minimum for a record, rec recommended, opt optional. Fields starting x_ or exvivo_ are custom and pass through.

| Field | Label | Group | Type | Tier | Allowed or range |
|---|---|---|---|---|---|
| participant_id | Participant code (pseudonymous) | Recruitment and mapping | str | core |  |
| data_origin | Data origin | Recruitment and mapping | cat | core | generated, real |
| data_source | Data source | Recruitment and mapping | cat | rec | SmartCare, manual entry, cohort, laboratory, CSV upload |
| facility | Health centre or facility | Recruitment and mapping | str | rec |  |
| institution | Institution | Recruitment and mapping | str | rec |  |
| institution_type | Institution type | Recruitment and mapping | cat | rec | academic, research, clinic, non-academic, community |
| cohort | Cohort | Recruitment and mapping | str | core |  |
| programme | Programme | Recruitment and mapping | str | rec |  |
| study_type | Study type | Recruitment and mapping | cat | rec | routine care, observational, interventional |
| recruitment_channel | Recruitment channel | Recruitment and mapping | cat | opt | clinic referral, SmartCare extract, community outreach, self referral, existing cohort |
| consent | Consent given | Recruitment and mapping | cat | rec | research, broad, routine only |
| enrol_year | Enrolment year | Recruitment and mapping | num | opt | 1995 to 2035 |
| country | Country | Geography and livelihood | cat | rec | Zambia, Uganda, South Africa |
| province | Province or region | Geography and livelihood | str | rec |  |
| district | District | Geography and livelihood | str | rec |  |
| area_name | Name of area | Geography and livelihood | str | opt |  |
| area_type | Urban, peri-urban, suburban or rural | Geography and livelihood | cat | rec | urban, peri-urban, suburban, rural |
| development_level | Development level of area | Geography and livelihood | cat | rec | low, medium, high |
| lat | Latitude | Geography and livelihood | num | opt | -35 to 5 |
| geotag_source | How the location was set | Geography and livelihood | cat | opt | district centre, area gazetteer, device GPS, manual |
| lon | Longitude | Geography and livelihood | num | opt | 10 to 40 |
| livelihood | Livelihood | Geography and livelihood | cat | rec | subsistence farming, informal trade, formal employment, casual labour, student, unemployed, other |
| income_band | Household income band (1 low to 5 high) | Geography and livelihood | num | rec | 1 to 5 |
| food_insecure | Food insecure (0 or 1) | Geography and livelihood | num | opt | 0 to 1 |
| distance_km | Distance to facility | Geography and livelihood | num | rec | 0 to 300 |
| age | Age | Demographics | num | core | 0 to 100 |
| sex | Sex | Demographics | cat | core | female, male |
| contraceptive_use | Contraceptive use (women) | Demographics | cat | opt | none, oral, injectable, implant, IUD, condom only, not applicable |
| pregnant | Pregnant (0 or 1) | Demographics | num | opt | 0 to 1 |
| hiv_subtype | HIV-1 subtype | Routine care history | cat | rec | A, C, D, other |
| years_since_dx | Years since HIV diagnosis | Routine care history | num | rec | 0 to 45 |
| years_on_art | Years on ART | Routine care history | num | rec | 0 to 40 |
| art_regimen | ART regimen | Routine care history | cat | rec | TLD, TLE, AZT-3TC-NVP, second line, other |
| art_adherence | ART adherence | Routine care history | num | rec | 0 to 100 |
| viral_load | Viral load (latest) | Routine care history | num | core | 0 to 10000000.0 |
| cd4 | CD4 count (latest) | Routine care history | num | core | 0 to 3000 |
| cd4_pct | CD4 % of lymphocytes | Routine care history | num | opt | 0 to 100 |
| cd8_abs | CD8 absolute count | Routine care history | num | opt | 0 to 5000 |
| cd8_pct | CD8 % of lymphocytes | Routine care history | num | opt | 0 to 100 |
| wbc | White cell count | Routine care history | num | opt | 0 to 100 |
| hgb | Haemoglobin | Routine care history | num | opt | 2 to 25 |
| plt | Platelet count | Routine care history | num | opt | 0 to 1500 |
| neut_abs | Neutrophils (absolute) | Routine care history | num | opt | 0 to 50 |
| lymph_abs | Lymphocytes (absolute) | Routine care history | num | opt | 0 to 50 |
| mono_abs | Monocytes (absolute) | Routine care history | num | opt | 0 to 20 |
| time_suppressed | Years with viral load below 1000 | Routine care history | num | rec | 0 to 40 |
| vl_censored | Viral load below detection limit (0 or 1) | Routine care history | num | opt | 0 to 1 |
| visit_count | Number of clinic or lab visits on record | Routine care history | num | opt | 0 to 500 |
| cd4_nadir | CD4 nadir | Routine care history | num | rec | 0 to 3000 |
| who_stage | WHO clinical stage at start | Routine care history | num | opt | 1 to 4 |
| tb_history | Tuberculosis history (0 or 1) | Routine care history | num | opt | 0 to 1 |
| hypertension | Hypertension (0 or 1) | NCDs and co-infections | num | rec | 0 to 1 |
| diabetes | Diabetes (0 or 1) | NCDs and co-infections | num | rec | 0 to 1 |
| ckd | Chronic kidney disease (0 or 1) | NCDs and co-infections | num | opt | 0 to 1 |
| cvd | Cardiovascular disease (0 or 1) | NCDs and co-infections | num | opt | 0 to 1 |
| bmi | Body mass index | NCDs and co-infections | num | rec | 10 to 60 |
| sbp | Systolic blood pressure | NCDs and co-infections | num | opt | 60 to 260 |
| glucose | Fasting glucose | NCDs and co-infections | num | opt | 2 to 30 |
| coinfection_count | Number of co-infections (HBV, HCV, TB, other) | NCDs and co-infections | num | opt | 0 to 6 |
| sample_types | Samples held | Laboratory and experimental | str | rec |  |
| batch_id | Processing batch | Laboratory and experimental | str | rec |  |
| assay_platform | Measurement platform | Laboratory and experimental | str | rec |  |
| reagent_lot | Reagent lot | Laboratory and experimental | str | opt |  |
| sample_quality | Sample quality | Laboratory and experimental | cat | rec | good, acceptable, poor |
| sample_transport_hours | Hours from collection to processing | Laboratory and experimental | num | opt | 0 to 240 |
| smoking | Smoking (0 or 1) | NCDs and co-infections | num | opt | 0 to 1 |
| medications_other | Other medications | NCDs and co-infections | str | opt |  |
| total_dna_log | Total HIV DNA (log10 copies per million cells) | Laboratory and experimental | num | rec | 0 to 7 |
| intact_dna_log | Intact proviral DNA (log10 per million cells) | Laboratory and experimental | num | rec | -1 to 6 |
| ca_rna_log | Cell-associated HIV RNA (log10) | Laboratory and experimental | num | rec | 0 to 7 |
| inducible_log | Inducible reservoir, msRNA (log10) | Laboratory and experimental | num | rec | -1 to 6 |
| il6 | Interleukin 6 | Laboratory and experimental | num | rec | 0 to 200 |
| crp | C-reactive protein | Laboratory and experimental | num | opt | 0 to 300 |
| scd14 | Soluble CD14 | Laboratory and experimental | num | opt | 0 to 10000 |
| cd4cd8_ratio | CD4:CD8 ratio | Laboratory and experimental | num | rec | 0 to 5 |
| cd8_act | Activated CD8 T cells (HLA-DR+CD38+) | Laboratory and experimental | num | rec | 0 to 100 |
| pd1_cd4 | PD-1 on CD4 T cells | Laboratory and experimental | num | opt | 0 to 100 |
| cxcr3_tcm | CXCR3+ central memory CD4 T cells | Laboratory and experimental | num | opt | 0 to 100 |
| exvivo_BL | Ex vivo reservoir reduction, BL | Laboratory and experimental | num | opt | -50 to 100 |
| exvivo_LRA | Ex vivo reservoir reduction, LRA | Laboratory and experimental | num | opt | -50 to 100 |
| exvivo_TV | Ex vivo reservoir reduction, TV | Laboratory and experimental | num | opt | -50 to 100 |
| exvivo_GT | Ex vivo reservoir reduction, GT | Laboratory and experimental | num | opt | -50 to 100 |
| exvivo_LA | Ex vivo reservoir reduction, LA | Laboratory and experimental | num | opt | -50 to 100 |
| intervention_assigned | Intervention assigned | Trial and outcome | cat | rec | BL, LRA, TV, GT, LA |
| outcome_week | Outcome assessed at week | Trial and outcome | num | rec | 0 to 300 |
| outcome_response | Responder at endpoint (0 or 1) | Trial and outcome | num | rec | 0 to 1 |
| outcome_delta | Change in inducible reservoir at endpoint | Trial and outcome | num | opt | -100 to 300 |
| omics_genomics | Host or viral genome data available (0 or 1) | Omics layers | num | opt | 0 to 1 |
| omics_transcriptomics | Transcriptome data available (0 or 1) | Omics layers | num | opt | 0 to 1 |
| omics_proteomics | Proteome data available (0 or 1) | Omics layers | num | opt | 0 to 1 |
| omics_microbiome | Microbiome data available (0 or 1) | Omics layers | num | opt | 0 to 1 |
| omics_sample_id | Sample code in the omics repository | Omics layers | str | opt |  |
