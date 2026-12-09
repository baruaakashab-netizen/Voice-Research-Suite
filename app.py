"""Local-only research server. Run on localhost; no public deployment with personal data."""
from pathlib import Path
from urllib.parse import urlsplit
from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from session_store import Workspaces
import io,json,uuid,math
import pandas as pd
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, Response
from voiceadapt.core import decode,features,fit,predict,evaluate
from pupilsense.core import process
from demo import voice_demo,pupil_demo
app=FastAPI(title='Voice Research Suite')
ROOT=Path(__file__).parent
workspaces = Workspaces()

@app.middleware("http")
async def private_workspace(request, call_next):
    # A browser may submit multipart forms cross-origin even without CORS.
    origin = request.headers.get("origin")
    if request.method not in {"GET", "HEAD", "OPTIONS"} and (
        request.headers.get("sec-fetch-site") == "cross-site" or
        (origin and urlsplit(origin).netloc != request.headers.get("host"))
    ):
        return JSONResponse({"detail": "Cross-origin write rejected"}, status_code=403)
    incoming = request.cookies.get("voice_workspace")
    try:
        key, state = workspaces.acquire(incoming)
    except OverflowError as exc:
        return JSONResponse({"detail": str(exc)}, status_code=503)
    try:
        async with state.lock:
            request.state.workspace = state
            response = await call_next(request)
        if key != incoming:
            response.set_cookie("voice_workspace", key, httponly=True, samesite="strict",
                                secure=request.url.scheme == "https")
        response.headers["Cache-Control"] = "no-store"
        return response
    finally:
        workspaces.release(state)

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
def samples(request: Request):
    state = request.state.workspace
    return [{k:v for k,v in r.items() if k!='features'} for r in state.rows]
@app.post('/enroll')
async def enroll(request: Request, file:UploadFile=File(...),label:str=Form(...),session:str=Form(...)):
    state = request.state.workspace
    data=await file.read(25_000_001)
    if len(data)>25_000_000: raise HTTPException(413,"File exceeds 25 MB")
    def work():
        if not label.strip() or not session.strip(): raise ValueError("Label and session are required.")
        if any(r.get("synthetic") for r in state.rows): raise ValueError("Delete synthetic demo data before enrolling human recordings.")
        if len(state.rows) >= 150 or len(data) + sum(map(len, state.audio.values())) > 32_000_000:
            raise ValueError("Workspace limit reached. Delete recordings before enrolling more.")
        x,sr=decode(data);v,q=features(x,sr);id=uuid.uuid4().hex
        state.rows.append(dict(id=id,label=label,session=session,features=v.tolist(),quality=q));state.audio[id]=data;state.models.clear()
        return q
    return safe(work)
@app.get('/audio/{id}')
def playback(request: Request, id:str):
    state = request.state.workspace
    if id not in state.audio: raise HTTPException(404)
    return Response(state.audio[id],media_type='audio/wav')
@app.delete('/samples/{id}')
def delete(request: Request, id:str):
    state = request.state.workspace
    state.rows[:]=[r for r in state.rows if r['id']!=id];state.audio.pop(id,None);state.models.clear();return {'ok':True}
@app.post('/demo')
def load_demo(request: Request):
    state = request.state.workspace
    state.rows.clear();state.audio.clear();state.models.clear()
    for r in voice_demo():r['id']=uuid.uuid4().hex;r['synthetic']=True;state.rows.append(r)
    return {'samples':len(state.rows),'warning':'Synthetic signals, not human speech'}
@app.post('/train')
def train(request: Request, name:str='svm'):
    state = request.state.workspace
    def work():
        state.models[name]=fit(state.rows,name);return {'samples':len(state.rows),'labels':list(state.models[name].classes_)}
    return safe(work)
@app.post('/evaluate')
def evaluation(request: Request, name:str='svm'):
    state = request.state.workspace
    return safe(lambda:evaluate(state.rows,name))
@app.post('/analyze')
async def analyze(request: Request, file:UploadFile=File(...),name:str=Form('svm')):
    state = request.state.workspace
    data=await file.read(25_000_001)
    if len(data)>25_000_000: raise HTTPException(413,"File exceeds 25 MB")
    def work():
        x,sr=decode(data);v,q=features(x,sr)
        return dict(quality=q,waveform=x[::max(1,len(x)//600)].tolist(),prediction=predict(state.models[name],v) if name in state.models else None)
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
def practice(request: Request, record:dict):
    state = request.state.workspace
    keys=['mental','vocal','confidence','frustration','motivation','commitment']
    if any(not isinstance(record.get(k),(int,float)) or not math.isfinite(record[k]) or not 1<=record[k]<=7 for k in keys): raise HTTPException(400,"Ratings must be between 1 and 7.")
    d=record.get('duration')
    if not isinstance(d,(int,float)) or not math.isfinite(d) or d<0: raise HTTPException(400,"Duration must be nonnegative.")
    if len(state.sessions) >= 500: raise HTTPException(400, 'Export and clear the diary before adding entries.')
    state.sessions.append({k:record[k] for k in ['duration',*keys]});return {'count':len(state.sessions)}
@app.get('/practice')
def history(request: Request):
    state = request.state.workspace
    return state.sessions
@app.delete('/all')
def clear(request: Request):
    state = request.state.workspace
    state.rows.clear();state.audio.clear();state.models.clear();state.sessions.clear();return {'ok':True}

# The mobile companion performs its own processing entirely on the device.
app.mount('/mobile', StaticFiles(directory=ROOT / 'mobile', html=True), name='mobile')
