import json
from pathlib import Path
import numpy as np
import pandas as pd
from voiceadapt.core import features,evaluate
from pupilsense.core import process
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
def voice_demo():
    rows=[]
    for session in range(5):
        for label in ['synthetic A','synthetic B']:
            for j in range(3):
                rng=np.random.default_rng(session*30+j+(1000 if label.endswith('B') else 0))
                t=np.arange(32000)/16000
                f=140+rng.uniform(-10,10)
                x=.2*np.sin(2*np.pi*f*t)+(.12 if label.endswith('A') else .02)*np.sin(2*np.pi*3*f*t)+rng.normal(0,.015 if label.endswith('A') else .07,len(t))
                vec,q=features(x);rows.append(dict(label=label,session=str(session),features=vec.tolist()))
    return rows
def pupil_demo():
    t=np.arange(0,12,.01); rng=np.random.default_rng(8)
    x=4+.15*np.sin(t)+rng.normal(0,.025,len(t));x[200:215]=np.nan;x[600:690]=np.nan
    return pd.DataFrame(dict(time=t,left=x,right=x+rng.normal(0,.02,len(t)),trial=np.where(t<6,'one','two'),condition=np.where(t<6,'A','B')))
if __name__=='__main__':
    out=Path('outputs');out.mkdir(exist_ok=True)
    rows=voice_demo(); results={m:evaluate(rows,m) for m in ['svm','logistic','forest','prototype']}
    (out/'synthetic_voice_metrics.json').write_text(json.dumps(results,indent=2))
    df=process(pupil_demo());df.to_csv(out/'synthetic_pupil_processed.csv',index=False)
    fig,ax=plt.subplots(figsize=(10,4));ax.plot(df.time,df.left,label='raw',alpha=.5);ax.plot(df.time,df.left_clean,label='processed');ax.set(title='Synthetic pupil signal — short gap filled, long gap preserved',xlabel='Seconds',ylabel='Diameter (mm)');ax.legend();fig.tight_layout();fig.savefig(out/'pupil_demo.png',dpi=150)
    fig,ax=plt.subplots(figsize=(7,4));ax.bar(results.keys(),[v['balanced_accuracy'] for v in results.values()]);ax.set(ylim=(0,1.05),ylabel='Balanced accuracy',title='Synthetic signal sanity check, not human voice validation');fig.tight_layout();fig.savefig(out/'voice_demo.png',dpi=150)
    print({m:round(v['balanced_accuracy'],3) for m,v in results.items()});print('Pupil remaining missing:',int(df.left_clean.isna().sum()))
