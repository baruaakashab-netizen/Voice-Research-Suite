"""Local-only research server. Run on localhost; no public deployment with personal data."""
from pathlib import Path
import io,json,uuid,math
import pandas as pd
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, Response
from voiceadapt.core import decode,features,fit,predict,evaluate
from pupilsense.core import process
from demo import voice_demo,pupil_demo
app=FastAPI(title='Voice Research Suite')
ROOT=Path(__file__).parent
rows=[]; audio={}; models={}; sessions=[]
def safe(fn):
    try:return fn()
    except (ValueError,KeyError,TypeError,OverflowError,EOFError) as e:raise HTTPException(400,str(e))
@app.get('/',response_class=HTMLResponse)
def home():return (ROOT/'static/index.html').read_text()
@app.get('/example.wav')
def example_clip():
    """Independent synthetic A test clip for a microphone-free walkthrough."""
    import numpy as np
    from scipy.io import wavfile
    t = np.arange(32000) / 16000
    rng = np.random.default_rng(4200)
    f = 140 + rng.uniform(-10, 10)
    x = .2*np.sin(2*np.pi*f*t) + .12*np.sin(6*np.pi*f*t) + rng.normal(0,.015,len(t))
    buf = io.BytesIO()
    wavfile.write(buf, 16000, np.rint(x*32767).astype(np.int16))
    return Response(buf.getvalue(), media_type="audio/wav")

@app.get('/samples')
def samples():return [{k:v for k,v in r.items() if k!='features'} for r in rows]
@app.post('/enroll')
async def enroll(file:UploadFile=File(...),label:str=Form(...),session:str=Form(...)):
    data=await file.read(25_000_001)
    if len(data)>25_000_000: raise HTTPException(413,"File exceeds 25 MB")
    def work():
        if not label.strip() or not session.strip(): raise ValueError("Label and session are required.")
        if any(r.get("synthetic") for r in rows): raise ValueError("Delete synthetic demo data before enrolling human recordings.")
        x,sr=decode(data);v,q=features(x,sr);id=uuid.uuid4().hex
        rows.append(dict(id=id,label=label,session=session,features=v.tolist(),quality=q));audio[id]=data;models.clear()
        return q
    return safe(work)
@app.get('/audio/{id}')
def playback(id:str):
    if id not in audio: raise HTTPException(404)
    return Response(audio[id],media_type='audio/wav')
@app.delete('/samples/{id}')
def delete(id:str):
    rows[:]=[r for r in rows if r['id']!=id];audio.pop(id,None);models.clear();return {'ok':True}
@app.post('/demo')
def load_demo():
    rows.clear();audio.clear();models.clear()
    for r in voice_demo():r['id']=uuid.uuid4().hex;r['synthetic']=True;rows.append(r)
    return {'samples':len(rows),'warning':'Synthetic signals, not human speech'}
@app.post('/train')
def train(name:str='svm'):
    def work():
        models[name]=fit(rows,name);return {'samples':len(rows),'labels':list(models[name].classes_)}
    return safe(work)
@app.post('/evaluate')
def evaluation(name:str='svm'):return safe(lambda:evaluate(rows,name))
@app.post('/analyze')
async def analyze(file:UploadFile=File(...),name:str=Form('svm')):
    data=await file.read(25_000_001)
    if len(data)>25_000_000: raise HTTPException(413,"File exceeds 25 MB")
    def work():
        x,sr=decode(data);v,q=features(x,sr)
        return dict(quality=q,waveform=x[::max(1,len(x)//600)].tolist(),prediction=predict(models[name],v) if name in models else None)
    return safe(work)
@app.post('/pupil')
async def pupil(file:UploadFile=File(None),velocity:float=Form(12),margin:float=Form(.08),max_gap:float=Form(.35),sigma:float=Form(.04),baseline:float=Form(.5)):
    data=await file.read(25_000_001) if file else None
    if data is not None and len(data)>25_000_000: raise HTTPException(413,"File exceeds 25 MB")
    def work():
        df=pd.read_csv(io.BytesIO(data),sep=None,engine='python') if data else pupil_demo()
        result=process(df,velocity,margin,max_gap,sigma,baseline)
        return {'synthetic':data is None,'csv':result.to_csv(index=False),'rows':json.loads(result.to_json(orient='records'))}
    return safe(work)
@app.post('/practice')
def practice(record:dict):
    keys=['mental','vocal','confidence','frustration','motivation','commitment']
    if any(not isinstance(record.get(k),(int,float)) or not math.isfinite(record[k]) or not 1<=record[k]<=7 for k in keys): raise HTTPException(400,"Ratings must be between 1 and 7.")
    d=record.get('duration')
    if not isinstance(d,(int,float)) or not math.isfinite(d) or d<0: raise HTTPException(400,"Duration must be nonnegative.")
    sessions.append({k:record[k] for k in ['duration',*keys]});return {'count':len(sessions)}
@app.get('/practice')
def history():return sessions
@app.delete('/all')
def clear():rows.clear();audio.clear();models.clear();sessions.clear();return {'ok':True}
