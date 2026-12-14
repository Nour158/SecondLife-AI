# Discussion guide
1. Why drug repurposing? Reuse existing molecules as hypotheses for new indications; experimental validation is indispensable.
2. Why a knowledge graph? Different biological relations carry different semantics.
3. Why R-GCN rather than GCN? Each relation has its own transformation matrix; reverse edges permit bidirectional message passing.
4. What is the loss? Binary cross-entropy of approved versus operational failed labels.
5. What is leakage? The graph might directly reveal the answer; remove all drug-disease edges before training and evaluation. Random pair split still allows shared drugs/diseases; not zero-shot.
6. What is AUROC? Ability to rank a positive above a negative. AP summarizes precision/recall at different thresholds. F1 is harmonic mean of precision and recall.
7. What is XAI? Extract an actual graph path via known genes; remove its edges and measure the score change. This is not proof of mechanism.
8. Why two local controls? Test whether graph propagation adds value beyond node identities and simple shared neighbors. They do not fulfill the published baseline requirement.
9. What is incomplete? Published paper split reproduction and comprehensive independent validation. The real dataset run is complete; local test AUROC 0.7955, AP 0.9338, F1 0.8533. Be transparent.

Team roles (up to five): data and ontology mapping; model and training; evaluation and baseline reproduction; XAI and literature validation; dashboard and slides. Each member should run the code and understand the end-to-end flow.
