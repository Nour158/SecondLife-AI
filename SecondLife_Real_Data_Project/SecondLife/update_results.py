from pathlib import Path
import json, pandas as pd, matplotlib.pyplot as plt
from sklearn.metrics import roc_curve,precision_recall_curve
from pptx import Presentation
from pptx.util import Inches
p=Path('results'); h=pd.read_csv(p/'history.csv'); t=pd.read_csv(p/'predictions.csv'); m=json.loads((p/'metrics.json').read_text())
for name,x,y,xl,yl in [('roc',*roc_curve(t.label,t.score)[:2],'False positive rate','True positive rate'),('precision_recall',*precision_recall_curve(t.label,t.score)[:2][::-1],'Recall','Precision')]:
    fig,ax=plt.subplots(figsize=(6,4)); ax.plot(x,y); ax.set(xlabel=xl,ylabel=yl,title=name.replace('_',' ').title()); ax.grid(alpha=.2); fig.tight_layout(); fig.savefig(p/f'{name}.png',dpi=160); plt.close(fig)
fig,ax=plt.subplots(figsize=(7,4)); ax.plot(h.epoch,h.loss,label='Training loss'); ax.plot(h.epoch,h.val_AP,label='Validation AP'); ax.axvline(8,ls='--',label='Selected epoch'); ax.legend(); ax.set_xlabel('Epoch'); fig.tight_layout(); fig.savefig(p/'training.png',dpi=160); plt.close(fig)
pd.DataFrame(m).T.to_csv(p/'metrics.csv')
prs=Presentation('SecondLife_Presentation.pptx')
repl={0:{3:'Project 2 • Real-data experiment • Research prototype'},2:{3:'RepoDB: 10,800 original records.\nHetionet: 47,031 nodes; 2,250,197 edges.\nSelected graph: 24,456 nodes; 295,588 edges before reverse links.'},3:{3:'Exact normalized disease names + DrugBank IDs.\n285 unique nonconflicting pairs: 212 approved, 73 failed.\nAll treatment edges excluded; train/val/test: 199/43/43.'},5:{3:'Tiaprofenic acid → PTGS2 → rheumatoid arthritis.\nScore 0.8826 → 0.8561 after path removal.\nPMID 3162870 supports prostaglandin inhibition in RA, not COX-2 specificity.\nBiological evidence is supportive, not causal proof.'},6:{2:'Real results — local held-out split',3:'Model                 AUROC     AP        F1\nR-GCN                 0.7955   0.9338   0.8533\nPath logistic          0.6222   0.8378   0.8378\nEmbedding only    0.6818   0.8512   0.8533\n30 epochs; checkpoint 8; test n=43.'},9:{2:'Real-data run complete; paper comparisons pending',3:'Official datasets integrated; R-GCN trained and evaluated.\nNine graph-path ablations; preliminary literature checks.\nSmall matched subset and class imbalance limit conclusions.\nTxGNN and KG-Predict reproduction remains outstanding.'}}
for i,changes in repl.items():
    shapes=[s for s in prs.slides[i].shapes if s.has_text_frame]
    for j,new in changes.items():
        tf=shapes[j].text_frame; paragraphs=tf.paragraphs; fmt=paragraphs[0].runs[0] if paragraphs[0].runs else None
        # Preserve existing paragraph formatting; use one run with line breaks.
        if fmt:
            fmt.text=new
            for r in paragraphs[0].runs[1:]:r.text=''
            for pp in paragraphs[1:]:
                for r in pp.runs:r.text=''
        else:tf.text=new
prs.save('SecondLife_Presentation_Results.pptx')
