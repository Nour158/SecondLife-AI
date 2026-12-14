# Preliminary literature checks of actual model explanations
All paths below are from the held-out test set. Ablation delta is original score minus score after removing path edges. These checks are not a comprehensive or blinded validation, nor proof of a new indication.

| Path | Delta | Evidence and limitation |
|---|---:|---|
| Tiaprofenic acid — PTGS2 — rheumatoid arthritis | +0.02654 | PMID 3162870 (https://pubmed.ncbi.nlm.nih.gov/3162870/) reports decreased synovial PGE2 synthesis following tiaprofenic acid. PMID 2544031 supports reduced eicosanoids. Supports pathway plausibility, not selective PTGS2 binding or causality. |
| Triamcinolone — NR3C1 — rheumatoid arthritis | +0.00167 | PMID 39105347 (https://pubmed.ncbi.nlm.nih.gov/39105347/) reports glucocorticoid receptor expression in rheumatoid synovium; PMID 19099567 (https://pubmed.ncbi.nlm.nih.gov/19099567/) studies triamcinolone in RA synovial tissue. Supports biological relevance, not a novel indication or direct binding measurement. |
| Norepinephrine — ADRB2 — asthma | +0.00106 | UniProt P07550 (https://www.uniprot.org/uniprotkb/P07550/entry/) documents norepinephrine binding and asthma-associated variation. Association is not evidence of clinical benefit. |

Other six explanations remain unreviewed. Negative ablation deltas are retained rather than hidden. None of the scores should guide clinical decisions. 
