# Atlas concepts for BRIDGE-HIV Prism

## What the African cancer atlas projects do

The African Cancer Atlas (Yemaachi and Roche, from February 2025) and the CSIR Clin-MAP platform are mapping DNA, RNA, proteins and gut microbes for up to 7,500 African patients, so that biomarkers and drug targets reflect African populations. Their stated principles are a layered, growing data resource; ethical stewardship and data sovereignty; grouping people by geography and clinical subtype rather than simple ancestry labels; agreed pilots under a memorandum of understanding; and, later, AI analysis on top of the data. Source: CSIR news item, March 2026, https://www.csir.co.za/media-hub/news/african-researchers-to-map-biodata-of-african-cancer-patients

## The same principles, applied to HIV in Prism

| Principle | What Prism already does | What was added or is planned |
|---|---|---|
| Layered resource | Three pillars: routine care, stratification core, experimental data | Omics layer fields (genome, transcriptome, proteome, microbiome) with a sample code that links to the repository; template PrismTemplateOmicsLayers; readiness line for multi-omics |
| Biomarker and target discovery | Biomarker importance per intervention, persistence states | Planned: rank omics features once real layers are loaded, with batch effect checks |
| Subtypes without ancestry labels | Persistence states, geography, livelihood, area type | Model card now states that no ancestry or ethnicity labels are used |
| Data sovereignty | Offline first, data stay on the device or Zambia server, real data never in the repository | Planned: data access agreements and an access log per batch (batch labels are already recorded) |
| Pilot by agreement | Level 4 protocol and level 5 requirements in TRLEvidence.md | Planned: a pilot at one named site with an agreement |
| AI on top of the atlas | Machine learning and deep learning on uploaded data | Planned: a batch correcting autoencoder across omics layers, then response models |
| Ex vivo and organoid models | Ex vivo response columns per intervention | Planned: link organoid or ex vivo assay results by sample code |

## What does not change

HIV remains the focus. Nothing already built was removed. The omics fields are optional and the existing models ignore them until real omics data are loaded.
