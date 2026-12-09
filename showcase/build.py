from pathlib import Path
import sys
import numpy as np,json
from scipy.io.wavfile import write
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from demo import voice_demo,pupil_demo
from voiceadapt.core import evaluate,fit,predict,features
from pupilsense.core import process
D=Path(__file__).resolve().parent; rows=voice_demo(); models=['svm','logistic','forest','prototype']
res={k:evaluate(rows,k) for k in models}; fitted={k:fit(rows,k) for k in models}; clips=[]
for i in range(4):
 rng=np.random.default_rng(4200+i);t=np.arange(32000)/16000; f=140+rng.uniform(-10,10);b=i%2
 x=.2*np.sin(2*np.pi*f*t)+(.02 if b else .12)*np.sin(6*np.pi*f*t)+rng.normal(0,.07 if b else .015,len(t)); pcm=np.rint(x*32767).astype('int16');write(D/f'clip{i}.wav',16000,pcm);v,q=features(pcm.astype(float)/32768); clips.append(dict(wave=x[::32].tolist(),pred={k:predict(m,v) for k,m in fitted.items()}))
ps={}
for gap in [0,.35,1.5]:
 df=process(pupil_demo(),max_gap=gap);df.to_csv(D/f'pupil-{gap}.csv',index=False)
 ps[str(gap)]=json.loads(df[['time','left','left_clean']].to_json(orient='values'))
(D/'data.js').write_text('const DATA='+json.dumps(dict(metrics=res,clips=clips,pupil=ps),allow_nan=False)+';')
