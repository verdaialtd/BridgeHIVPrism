# BRIDGE-HIV Prism: Data library, Associations and STRING network

Patient stratification for effective response to intervention. Developer: Verdaia Consulting Ltd.

Offline: no internet or GitHub needed for the Data library and Associations. STRING needs internet once per network; the result is then saved in the workspace and opens offline.

## What it does

1. Data library: add datasets one after another (csv, tsv, txt, xlsx, zip or a folder). Each is stored in this browser and included when you press Save work to a file.
2. Associations: choose Set A and Set B, read the overlap report first, then test every chosen column in A against every chosen column in B.
3. STRING network: build a protein interaction network from a typed list, dataset column names, Prism marker names mapped to genes, or the hits of the last association run.

## Steps

1. Open BridgeHIVPrismDemo.html in Chrome and sign in with a demo login.
2. Data library: type a name, choose files (or Choose a folder), press Add to library. Repeat for each dataset (for example hormones, proteomics, laboratory export, clinical data).
3. Associations: choose Set A and Set B. The overlap report shows matched participants by code, how many are only in A or only in B, and whether shared columns agree. Fewer than 10 matches means the codes differ between files.
4. Select columns (All numeric selects every numeric column), choose Spearman or Pearson, an optional log2 transform, and optional covariates such as age, sex and time on ART. Press Run associations.
5. Read the heat map and table. Download all results as CSV or the heat map as SVG.
6. Press Send hits to STRING network, check the identifier list, press Build network.
7. Download the dense and clean networks as PNG or SVG, and the edges as CSV.
8. Save work to a file on the Data capture page keeps datasets and STRING results for another computer.

## Matching rules

Participants are matched by code, ignoring capital letters and spaces. The code column is found by its name (StudyID, Participant ID, PID and similar), or type its name in the code column box. A long laboratory export with TestCode and Result columns is pivoted to one column per test. Values such as <5 or not detected are read as the number given (for example 5) and are not removed.

## Statistics

Spearman rank correlation by default. Covariates are removed by regression on the ranks before correlating (partial correlation). The p value is two sided. The false discovery rate (FDR) uses Benjamini and Hochberg across all pairs tested. When no pair passes FDR below 0.05, results are shown as exploratory trends.

## STRING settings

Human (9606). Dense network: minimum score 0.4 (0.15 or 0.7 available). Clean network: 0.7 or 0.9. Extra partners: none, up to 5 or up to 10. Partners are proteins STRING adds because they interact with several proteins in your list; they are drawn with a dashed ring. Pathway enrichment compares your list with the whole genome.

If the browser cannot reach STRING, export the network from string-db.org as a tsv file and load it with Or load a STRING tsv file.

## Symbols and notation

- Node: one protein. Size grows with the number of connections (degree).
- Edge: a STRING interaction. Line width and darkness grow with the combined score (0 to 1).
- Score 0.4 medium, 0.7 high, 0.9 highest confidence.
- Colour: cluster of closely connected proteins (label propagation).
- Dashed ring: partner added by STRING.
- rho: correlation. n: participants in the pair. p: nominal p value. FDR: adjusted p value.
- Heat map: red positive, blue negative. Bold number: nominal p below 0.05. Outlined cell: FDR below 0.05. Grey: not tested.

## Analytics, machine learning and deep learning

Analytics page (outcome, data to analyse, method):

* Group comparison: Mann-Whitney U (two groups) or Kruskal-Wallis (more), Welch t as a cross check, difference in means, rank effect size, FDR, volcano figure.
* Adjusted regression per feature: linear for a number, logistic for two groups, adjusted for chosen covariates, FDR.
* Principal components: scores plot by group and the features driving PC1.
* Clustering: k-means for k from 2 to 5, best k by silhouette, clusters against outcome.

Machine and deep learning page (two outcome groups needed, at least 5 per group):

* Compare all models: random forest, penalised logistic regression (elastic net), nearest neighbours and a neural network (deep learning).
* Single model pages: each with ROC curve, feature importance where the model gives one, and for the neural network a training loss curve.
* Autoencoder embedding (deep learning): squeezes the 100 most variable features into 2 numbers, compared with 2 principal components. It does not use the outcome.

How results are protected from over claiming: feature selection (top 40 by group difference) and scaling are redone inside every training fold; five fold cross validation repeated 3 times (5 on Thorough); the same pipeline is run on shuffled group labels and the result is reported next to the real one; small samples are flagged as exploratory. A neural network is not assumed better than a simple model. Nothing here is validated in an independent cohort.

Outcome choices: a category column as groups, or a number split at the median, lowest third against highest third, a cut off value, or kept as a number (regression and principal components).

## What was tested

Tested with generated participants and a simulated STRING response: dataset adding, pivot of long laboratory data, matching, covariate adjustment, heat map, network drawing, workspace save, and every analytics and machine learning method. Also tested on the Zambia trial files in README Real data demo. Live STRING queries were not run in the build environment; the first live query happens on your computer.
