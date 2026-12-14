"""Research-only R-GCN drug repurposing. Run from project root."""
import argparse, json, random
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch import nn
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, average_precision_score, f1_score
from sklearn.linear_model import LogisticRegression
import networkx as nx

RELATIONS={'CbG','CuG','CdG','DaG','GpPW','GiG'}

def prepare(nodes_file, edges_file, repo_file):
    nodes=pd.read_csv(nodes_file,sep='\t',dtype=str).dropna(subset=['id','name','kind'])
    nodes=nodes[nodes.kind.isin(['Compound','Disease','Gene','Pathway'])].reset_index(drop=True)
    ids={s:i for i,s in enumerate(nodes.id)}
    edges=pd.read_csv(edges_file,sep='\t',dtype=str)
    if not {'source','target','metaedge'}.issubset(edges.columns):
        raise ValueError('Expected Hetionet SIF header: source, metaedge, target')
    edges=edges[edges.metaedge.isin(RELATIONS)&edges.source.isin(ids)&edges.target.isin(ids)].drop_duplicates()
    rows=[]
    for s,r,t in edges[['source','metaedge','target']].itertuples(index=False,name=None):
        rows.extend([(ids[s],r,ids[t]),(ids[t],r+'_rev',ids[s])])
    if not rows: raise ValueError('No retained biological edges')
    repo=pd.read_csv(repo_file,dtype=str)
    repo.columns=repo.columns.str.strip().str.lower()
    required={'drug_id','ind_name','status'}
    if not required.issubset(repo.columns): raise ValueError(f'Expected repoDB columns {required}; found {list(repo.columns)}')
    norm=lambda x: ' '.join(str(x).casefold().split())
    diseases=nodes[nodes.kind=='Disease'].copy(); diseases['key']=diseases.name.map(norm)
    diseases=diseases[~diseases.key.duplicated(keep=False)]
    disease_map=dict(zip(diseases.key,diseases.id))
    # Optional reviewed crosswalk from UMLS indication ID to Hetionet Disease ID.
    cross=Path('data/disease_crosswalk.csv')
    mapping={}
    if cross.exists():
        c=pd.read_csv(cross,dtype=str); mapping=dict(zip(c.ind_id,c.hetionet_id))
    records=[]
    for row in repo.fillna('').to_dict('records'):
        drug='Compound::'+row['drug_id'].strip()
        disease=mapping.get(row.get('ind_id',''),disease_map.get(norm(row['ind_name'])))
        status=norm(row['status'])
        # Suspended trials are excluded: ambiguous status is not a negative label.
        label=1 if status=='approved' else 0 if status in {'terminated','withdrawn'} else None
        if drug in ids and disease in ids and label is not None:
            records.append((ids[drug],ids[disease],label))
    pairs=pd.DataFrame(records,columns=['drug','disease','label']).drop_duplicates()
    conflict=pairs.groupby(['drug','disease']).label.transform('nunique')>1
    pairs=pairs[~conflict].reset_index(drop=True)
    if pairs.label.nunique()!=2 or pairs.label.value_counts().min()<10: raise ValueError('Insufficient mapped labels; review disease crosswalk')
    print(f'Mapped unique nonconflicting pairs: {len(pairs)} of {len(repo)} raw rows')
    return nodes, rows, pairs

def graph_tensors(rows,n):
    rels=sorted({r for _,r,_ in rows}); out=[]
    for r in rels:
        e=np.array([(s,t) for s,k,t in rows if k==r],dtype=np.int64)
        # Sparse adjacency: destination rows, source columns, relation-specific mean aggregation.
        count=np.bincount(e[:,1],minlength=n)
        out.append(torch.sparse_coo_tensor(torch.tensor(e[:,[1,0]].T),torch.tensor(1/count[e[:,1]],dtype=torch.float32),(n,n)).coalesce())
    return rels,out

class RGCNLayer(nn.Module):
    def __init__(self,d,nr):
        super().__init__(); self.weights=nn.ModuleList(nn.Linear(d,d,bias=False) for _ in range(nr)); self.self_loop=nn.Linear(d,d)
    def forward(self,x,adj):
        y=self.self_loop(x)
        for a,w in zip(adj,self.weights): y=y+w(torch.sparse.mm(a,x))
        return y

class RGCN(nn.Module):
    def __init__(self,n,nr,d=32):
        super().__init__(); self.emb=nn.Embedding(n,d); self.layers=nn.ModuleList([RGCNLayer(d,nr),RGCNLayer(d,nr)]); self.decoder=nn.Sequential(nn.Linear(4*d,d),nn.ReLU(),nn.Linear(d,1)); self.drop=nn.Dropout(.15)
    def encode(self,adj):
        x=self.emb.weight
        for layer in self.layers: x=self.drop(torch.relu(layer(x,adj)))
        return x
    def score(self,z,p):
        a,b=z[p[:,0]],z[p[:,1]]
        return self.decoder(torch.cat([a,b,a*b,abs(a-b)],1)).squeeze(1)

def split_pairs(pairs,seed):
    train,other=train_test_split(pairs,test_size=.30,random_state=seed,stratify=pairs.label)
    val,test=train_test_split(other,test_size=.50,random_state=seed,stratify=other.label)
    return train,val,test

def tensor_pairs(df): return torch.tensor(df[['drug','disease']].to_numpy(),dtype=torch.long)
def metrics(df,s,threshold=.5):
    y=df.label.to_numpy(); return {'AUROC':float(roc_auc_score(y,s)),'AUPRC_AP':float(average_precision_score(y,s)),'F1':float(f1_score(y,s>=threshold,zero_division=0))}
def choose_threshold(df,s): return max(np.linspace(.05,.95,19),key=lambda t:f1_score(df.label,s>=t,zero_division=0))

def biological_graph(rows):
    g=nx.Graph()
    for s,r,t in rows:
        if not r.endswith('_rev'): g.add_edge(s,t,relation=r if not g.has_edge(s,t) else g[s][t]['relation']+'|'+r)
    return g

def path_features(g,pairs):
    result=[]
    for d,t in pairs[['drug','disease']].itertuples(index=False,name=None):
        a=set(g[d]) if d in g else set(); b=set(g[t]) if t in g else set()
        result.append([np.log1p(len(a)),np.log1p(len(b)),np.log1p(len(a&b)),len(a&b)/max(1,len(a|b))])
    return np.array(result)

def explain(g,nodes,drug,disease,limit=5):
    if drug not in g or disease not in g: return []
    paths=[]
    for gene in sorted(set(g[drug])&set(g[disease])):
        if nodes.iloc[gene].kind=='Gene': paths.append([drug,gene,disease])
    if not paths:
        # Bounded biological paths: drug-gene-gene-disease.
        for a in sorted(g[drug]):
            if nodes.iloc[a].kind!='Gene': continue
            for b in sorted(set(g[a])&set(g[disease])):
                if nodes.iloc[b].kind=='Gene' and a!=b: paths.append([drug,a,b,disease])
                if len(paths)>=limit: break
            if len(paths)>=limit: break
    return [{'node_ids':p,'nodes':[nodes.iloc[i]['name'] for i in p],'relations':[g[a][b]['relation'] for a,b in zip(p,p[1:])]} for p in paths[:limit]]

def run(nodes,rows,pairs,epochs=30,seed=42,out='results'):
    torch.manual_seed(seed); random.seed(seed); np.random.seed(seed); torch.set_num_threads(min(4,torch.get_num_threads()))
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    train,val,test=split_pairs(pairs,seed)
    for name,df in [('train',train),('val',val),('test',test)]: df.to_csv(out/f'{name}.csv',index=False)
    rels,adj=graph_tensors(rows,len(nodes)); model=RGCN(len(nodes),len(rels)); opt=torch.optim.Adam(model.parameters(),lr=.005,weight_decay=1e-5)
    y=torch.tensor(train.label.to_numpy(),dtype=torch.float32); best=-1; state=None; history=[]
    def scores(df):
        model.eval()
        with torch.no_grad(): return model.score(model.encode(adj),tensor_pairs(df)).sigmoid().numpy()
    for ep in range(epochs):
        model.train(); opt.zero_grad(); logits=model.score(model.encode(adj),tensor_pairs(train)); loss=nn.functional.binary_cross_entropy_with_logits(logits,y); loss.backward(); opt.step()
        ap=average_precision_score(val.label,scores(val)); history.append({'epoch':ep+1,'loss':float(loss.detach()),'val_AP':float(ap)})
        if ap>best: best=ap; state={k:v.detach().clone() for k,v in model.state_dict().items()}
    model.load_state_dict(state); model.eval(); sv=scores(val); st=scores(test); threshold=choose_threshold(val,sv)
    results={'RGCN':metrics(test,st,threshold)}
    g=biological_graph(rows)
    lr=LogisticRegression(max_iter=1000).fit(path_features(g,train),train.label)
    results['local_path_logistic_control']=metrics(test,lr.predict_proba(path_features(g,test))[:,1],choose_threshold(val,lr.predict_proba(path_features(g,val))[:,1]))
    # Embedding-only ablation, trained on precisely the same split.
    control=RGCN(len(nodes),0); optimizer=torch.optim.Adam(control.parameters(),lr=.005)
    for _ in range(epochs):
        control.train(); optimizer.zero_grad(); loss=nn.functional.binary_cross_entropy_with_logits(control.score(control.encode([]),tensor_pairs(train)),y); loss.backward(); optimizer.step()
    control.eval()
    with torch.no_grad():
        z=control.encode([]); cv=control.score(z,tensor_pairs(val)).sigmoid().numpy(); ct=control.score(z,tensor_pairs(test)).sigmoid().numpy()
    results['local_embedding_ablation']=metrics(test,ct,choose_threshold(val,cv))
    test.assign(score=st).to_csv(out/'predictions.csv',index=False); pd.DataFrame(history).to_csv(out/'history.csv',index=False)
    nodes.to_csv(out/'nodes.csv',index=False); pd.DataFrame(rows,columns=['source','relation','target']).to_csv(out/'graph.csv',index=False)
    torch.save({'state':model.state_dict(),'rels':rels,'n':len(nodes)},out/'model.pt')
    # Score change from removing supporting path edges (signed, not assumed positive).
    evidence=[]
    for row in test.assign(score=st).sort_values('score',ascending=False).head(5).itertuples():
        paths=explain(g,nodes,row.drug,row.disease)
        for path in paths[:2]:
            p=path['node_ids']; removed={frozenset((a,b)) for a,b in zip(p,p[1:])}
            filtered=[(s,r,t) for s,r,t in rows if frozenset((s,t)) not in removed]
            rr,aa=graph_tensors(filtered,len(nodes)); byrel=dict(zip(rr,aa)); aa=[byrel.get(r,torch.sparse_coo_tensor(torch.empty((2,0),dtype=torch.long),torch.empty(0),(len(nodes),len(nodes))).coalesce()) for r in rels]
            with torch.no_grad(): ablated=float(model.score(model.encode(aa),torch.tensor([[row.drug,row.disease]])).sigmoid().item())
            evidence.append({'drug':nodes.iloc[row.drug]['name'],'disease':nodes.iloc[row.disease]['name'],'score':float(row.score),'path':path,'score_without_path':ablated,'delta':float(row.score)-ablated})
    (out/'explanations.json').write_text(json.dumps(evidence,indent=2)); (out/'metrics.json').write_text(json.dumps(results,indent=2)); print(json.dumps(results,indent=2)); return results

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--nodes',default='data/hetionet-v1.0-nodes.tsv'); p.add_argument('--edges',default='data/hetionet-v1.0-edges.sif.gz'); p.add_argument('--repo',default='data/repodb.csv'); p.add_argument('--epochs',type=int,default=30); p.add_argument('--seed',type=int,default=42); p.add_argument('--out',default='results'); a=p.parse_args(); run(*prepare(a.nodes,a.edges,a.repo),a.epochs,a.seed,a.out)
