# SecondLife AI
Research prototype for Project 2: Knowledge Graph Drug Repurposing with Biological Meta-Path Explanations.

## Status
Official user-provided RepoDB and Hetionet datasets integrated; real-data training complete (seed 42, 30 epochs). R-GCN test AUROC 0.7955, AP 0.9338, F1 0.8533. Local controls only; published baseline reproduction remains outstanding. Preliminary literature checks are in BIOLOGICAL_VALIDATION.md.

## Windows setup (Python 3.11 recommended)
Open PowerShell in this directory:
```
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe download.py
```
Download full repoDB CSV from https://unmtid-shinyapps.net/shiny/repodb/ and rename it `data/repodb.csv`. If the graph downloader fails or downloads a Git LFS pointer, manually obtain the nodes TSV and edges SIF gzip from https://github.com/hetio/hetionet/tree/main/hetnet/tsv (use the actual raw/LFS download). Keep filenames as in download.py. Then:
```
.\.venv\Scripts\python.exe test_smoke.py
.\.venv\Scripts\python.exe secondlife.py --epochs 30
.\.venv\Scripts\python.exe -m streamlit run app.py
```
On macOS/Linux use `python3 -m venv .venv` and `.venv/bin/python` instead. For a quick real-data trial use `--epochs 3 --out trial_results`; do not use trial outputs to tune test performance.

## Data and leakage control
DrugBank IDs map to Hetionet compound IDs; disease names are matched exactly after whitespace/case normalization, excluding ambiguous names. Optionally supply `data/disease_crosswalk.csv` with `ind_id,hetionet_id` verified against ontology references. Report mapping coverage; do not claim full dataset coverage. Approved = positive; terminated/withdrawn = operational negative, not proof of inefficacy. Suspended, unknown, conflicting labels excluded. All drug-disease edges are removed from message passing, including treatment and palliation. The 70/15/15 stratified pair split is a local transductive benchmark, not an official paper split or a zero-shot disease split. Seed 42. Repeated seeds are recommended. Validation AP selects checkpoint; validation F1 selects threshold. Test used for reporting only. AUPRC_AP is average precision (not trapezoidal PR area). No ranking metric is implemented because the labeled subset does not define a full candidate ranking ground truth.

## Model and explanations
Two R-GCN layers with relation-specific normalized sparse adjacency, trainable node embeddings, MLP link decoder, BCE loss. Local controls: path-feature logistic regression and no-message-passing neural ablation. These are NOT TxGNN or KG-Predict. Graph-backed paths C-G-D and C-G-G-D use known gene associations; signed score changes after path removal assess sensitivity, not causal evidence. Preliminary literature checks are included; comprehensive independent biological validation remains outstanding. The dashboard ranks hypotheses only; uncalibrated scores are not medical probabilities. Novelty is only with respect to mapped repoDB pairs, not all known drug indications.

## Baseline requirement: outstanding
TxGNN (Nature Medicine 2024) uses its own KG and disease holdout protocol: https://github.com/mims-harvard/TxGNN and https://doi.org/10.7910/DVN/IXA7BM. KG-Predict (Journal of Biomedical Informatics 2022, not Briefings in Bioinformatics as the assignment labels it) uses GP-KG and cross-validation: http://nlp.case.edu/public/data/GPKG-Predict/ . To satisfy strict comparison, reproduce each official split, label definition, candidate universe and metric convention, adapt SecondLife to the same graph/IDs, and evaluate both models on identical test pairs. A shared custom split can compare rerun implementations but does not reproduce the paper split. Do not claim the requirement is met by local controls or published scores. `compare_external.py` checks prediction pair alignment for a shared local split only; it does not establish paper reproduction.

## References
- Brown & Patel (2017), Scientific Data 4:170029. https://doi.org/10.1038/sdata.2017.29. Cite repoDB, AACT, DrugCentral and UMLS per portal requirements; original paper also cites DrugBank.
- Himmelstein et al. (2017), eLife 6:e26726. https://doi.org/10.7554/eLife.26726
- Huang et al. (2024), Nature Medicine. https://doi.org/10.1038/s41591-024-03233-x
- Gao, Ding & Xu (2022), Journal of Biomedical Informatics. https://doi.org/10.1016/j.jbi.2022.104133
- Schlichtkrull et al. (2018), Modeling Relational Data with Graph Convolutional Networks. https://arxiv.org/abs/1703.06103

## Outputs
`results/`: split CSVs, metrics.json, history.csv, predictions.csv, explanations.json, graph.csv, nodes.csv, model.pt. Real-run outputs are included. Review the dataset licenses before redistribution. Do not include synthetic test outputs in the academic results.
