"""Reproduce the software-verification tables using synthetic inputs only."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from demo import voice_demo,pupil_demo
from voiceadapt.core import evaluate
from pupilsense.core import process
import numpy as np
rows=voice_demo()
metrics={m:evaluate(rows,m) for m in ['svm','logistic','forest','prototype']}
rng=np.random.default_rng(2026); scores=[]
for _ in range(100):
    shuffled=[dict(r) for r in rows]
    for s in sorted({r['session'] for r in rows}):
        subset=[r for r in shuffled if r['session']==s]
        for r,label in zip(subset,rng.permutation([r['label'] for r in subset])):r['label']=label
    scores.append(evaluate(shuffled,'svm')['balanced_accuracy'])
results=dict(models=metrics,shuffled_svm=dict(repetitions=len(scores),mean=np.mean(scores),range=[min(scores),max(scores)]),pupil={})
for gap in (0,.35,1.5):
    df=process(pupil_demo(),max_gap=gap)
    results['pupil'][str(gap)]={'flagged':int(df.left_artifact.sum()),'missing':int(df.left_clean.isna().sum())}
Path(__file__).with_name('results.json').write_text(json.dumps(results,indent=2)+'\n')
