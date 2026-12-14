import json
from pathlib import Path
import pandas as pd
import streamlit as st
import torch
from secondlife import RGCN, graph_tensors, biological_graph, explain
st.set_page_config(page_title='SecondLife AI',page_icon='🧬',layout='wide')
st.title('SecondLife AI | Research explorer')
st.caption('Explainable drug repurposing • research only • not a clinical recommendation')
p=Path('results')
if not (p/'model.pt').exists():
    st.info('No trained scientific model found. Download official datasets and run python secondlife.py first.'); st.stop()
@st.cache_resource
def load():
    nodes=pd.read_csv(p/'nodes.csv'); rows=list(pd.read_csv(p/'graph.csv').itertuples(index=False,name=None)); ck=torch.load(p/'model.pt',map_location='cpu',weights_only=True); rels,adj=graph_tensors(rows,len(nodes)); assert rels==ck['rels']; m=RGCN(ck['n'],len(rels)); m.load_state_dict(ck['state']); m.eval()
    with torch.no_grad(): z=m.encode(adj)
    return nodes,m,z,biological_graph(rows)
nodes,m,z,g=load()
train=pd.read_csv(p/'train.csv'); val=pd.read_csv(p/'val.csv'); test=pd.read_csv(p/'test.csv'); known=pd.concat([train,val,test]); diseases=nodes[nodes.kind=='Disease']; drugs=nodes[nodes.kind=='Compound']; labels=dict(zip(nodes.index,nodes.name))
tab,evaltab=st.tabs(['Candidate explorer','Evaluation'])
with tab:
    disease=st.selectbox('Disease',diseases.index,format_func=lambda i:labels[i]); hide=st.checkbox('Hide pairs with recorded repoDB labels',True)
    candidates=drugs.index.to_numpy()
    if hide: candidates=[i for i in candidates if i not in set(known[known.disease==disease].drug)]
    if not len(candidates): st.warning('No candidates'); st.stop()
    with torch.no_grad(): s=m.score(z,torch.tensor([[int(i),int(disease)] for i in candidates])).sigmoid().numpy()
    table=pd.DataFrame({'drug_id':candidates,'model_score':s}).sort_values('model_score',ascending=False).head(20); table['Drug']=table.drug_id.map(labels)
    st.dataframe(table[['Drug','model_score']],hide_index=True); st.caption('Scores are uncalibrated ranking outputs, not probabilities of clinical success. Unknown pairs are not validated treatments.')
    drug=st.selectbox('Inspect biological evidence',table.drug_id,format_func=lambda i:labels[i]); paths=explain(g,nodes,int(drug),int(disease))
    if not paths: st.write('No supported short meta-path found.')
    for path in paths: st.write(' → '.join(path['nodes'])); st.caption(' / '.join(path['relations']))
    st.caption('Graph-supported associations are not causal or independent clinical validation.')
with evaltab:
    st.dataframe(pd.DataFrame(json.loads((p/'metrics.json').read_text())).T); st.line_chart(pd.read_csv(p/'history.csv').set_index('epoch')[['loss','val_AP']]); st.json(json.loads((p/'explanations.json').read_text())); st.warning('Local controls only. Published baseline reproduction is pending.')
