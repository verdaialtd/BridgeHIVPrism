# BRIDGE-HIV Prism: Data library, Associations, Analytics and STRING network

Patient stratification for effective response to intervention. Developer: Verdaia Consulting Ltd.

The Data library, Associations, Analytics and Machine and deep learning pages work offline. STRING needs internet once per network; the result is then saved in the workspace and opens offline.

## Steps

1. Open docs/index.html (or the offline HTML file) in Chrome and sign in with a demo login.
2. 2. Data library: type a name, choose files (or a folder), press Add to library. Repeat for each dataset.
   3. 3. Associations: choose Set A and Set B. The overlap report shows matched participants by code. Fewer than 10 matches means the codes differ between files.
      4. 4. Select columns, choose Spearman or Pearson, an optional log2 transform and optional covariates, then press Run associations.
         5. 5. Read the heat map and table. Download the results as CSV or the heat map as SVG.
            6. 6. Press Send hits to STRING network, check the identifier list, press Build network.
               7. 7. Download the dense and clean networks as PNG or SVG and the edges as CSV.
                  8. 8. Save work to a file on the Data capture page keeps datasets and STRING results for another computer.
                    
                     9. ## Matching rules
                    
                     10. Participants are matched by code, ignoring capital letters and spaces. A long export with a test column and a result column is pivoted to one column per test. A file with values split over two group columns is joined into one column plus a group column. The row filter keeps only rows where a column equals a value, for example cohort=Zambia.
                    
                     11. ## Statistics
                    
                     12. Spearman rank correlation by default. Covariates are removed by regression on the ranks before correlating. The p value is two sided. The false discovery rate (FDR) uses Benjamini and Hochberg across all pairs tested. When no pair passes FDR below 0.05, results are shown as exploratory trends.
                    
                     13. ## Analytics, machine learning and deep learning
                    
                     14. Analytics page: group comparison (Mann-Whitney, Kruskal-Wallis, Welch t, volcano), adjusted regression per feature (linear or logistic, FDR), principal components and k-means clustering.
                    
                     15. Machine and deep learning page (two outcome groups, at least 5 per group): random forest, penalised logistic regression, nearest neighbours, neural network and an autoencoder embedding against two principal components.
                    
                     16. Protection against over claiming: feature selection and scaling are redone inside every training fold; repeated stratified five fold cross validation; the same pipeline is run on shuffled labels and reported next to the real result; small samples are flagged as exploratory. Nothing here is validated in an independent cohort.
                    
                     17. ## What was tested
                    
                     18. Tested with generated participants and a simulated STRING response. Live STRING queries were not run in the build environment.
                    
                     19. ## Data and privacy
                    
                     20. Never add real participant data to this repository. Real data stay in the browser or on a private drive.
                     21. 
