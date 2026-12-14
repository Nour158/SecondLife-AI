"""Evaluate independently produced predictions on the local test set only."""
import argparse
import pandas as pd
from secondlife import metrics, choose_threshold
p=argparse.ArgumentParser(); p.add_argument('validation_predictions'); p.add_argument('test_predictions'); a=p.parse_args()
def align(split,path):
    base=pd.read_csv(f'results/{split}.csv'); pred=pd.read_csv(path); keys=['drug','disease']
    if pred.duplicated(keys).any() or len(pred)!=len(base): raise ValueError('Prediction rows must exactly match split')
    merged=base.merge(pred[keys+['score']],on=keys,how='left',validate='one_to_one')
    if merged.score.isna().any() or not merged.score.between(0,1).all(): raise ValueError('Missing or invalid prediction scores')
    return merged
v=align('val',a.validation_predictions); t=align('test',a.test_predictions)
print(metrics(t,t.score.to_numpy(),choose_threshold(v,v.score.to_numpy())))
