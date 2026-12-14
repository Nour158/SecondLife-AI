"""Synthetic software test ONLY; never a scientific benchmark."""
import tempfile
import pandas as pd
from secondlife import run

def test_pipeline():
    nodes=pd.DataFrame([{'id':str(i),'name':f'Synthetic {i}','kind':('Compound' if i<10 else 'Disease' if i<20 else 'Gene')} for i in range(30)])
    rows=[]
    for i in range(20):
        r='CbG' if i<10 else 'DaG'; j=20+i%10
        rows.extend([(i,r,j),(j,r+'_rev',i)])
    pairs=pd.DataFrame([(i,10+j,int(i==j or (i+j)%3==0)) for i in range(10) for j in range(10)],columns=['drug','disease','label'])
    with tempfile.TemporaryDirectory() as d:
        result=run(nodes,rows,pairs,epochs=3,out=d)
        assert all(0<=v<=1 for m in result.values() for v in m.values())
        assert set(result)=={'RGCN','local_path_logistic_control','local_embedding_ablation'}
if __name__=='__main__': test_pipeline(); print('Synthetic pipeline smoke test passed; no scientific results produced.')
