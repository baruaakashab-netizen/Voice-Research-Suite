"""Recording-level personalized acoustic classifier. No clinical interpretation."""
import io
import numpy as np
from scipy import signal, fft
from scipy.io import wavfile
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.neighbors import NearestCentroid
from sklearn.metrics import classification_report, confusion_matrix, balanced_accuracy_score
from sklearn.model_selection import LeaveOneGroupOut
from time import perf_counter

def decode(data):
    sr, x = wavfile.read(io.BytesIO(data))
    if sr<1000 or sr>192000: raise ValueError("Unsupported sample rate.")
    if x.dtype.kind in 'iu':
        info=np.iinfo(x.dtype)
        scale = float(2 ** (info.bits - 1))
        x = (x.astype(float) - (scale if info.min == 0 else 0)) / scale
    x=np.asarray(x,dtype=float)
    if x.ndim==2: x=x.mean(axis=1)
    if not np.isfinite(x).all() or len(x)<sr//4 or len(x)>sr*60:
        raise ValueError('Use a finite WAV recording between 0.25 and 60 seconds.')
    return signal.resample_poly(x,16000, sr),16000

def features(x,sr=16000):
    if len(x)<512: raise ValueError('Recording too short')
    frames=np.lib.stride_tricks.sliding_window_view(x,512)[::160]
    rms=np.sqrt(np.mean(frames**2,axis=1))
    active=rms>max(.001,np.max(rms)*.08)
    quality=dict(duration=len(x)/sr,clipping=float(np.mean(abs(x)>=.99)),activity=float(active.mean()),noise_floor_db=float(20*np.log10(np.percentile(rms,10)+1e-10)))
    if active.sum()<5 or quality['clipping']>.05: raise ValueError('Insufficient active audio or excessive clipping')
    f=frames[active]*np.hanning(512)
    p=abs(np.fft.rfft(f))**2+1e-12
    hz=np.fft.rfftfreq(512,1/sr)
    mel=lambda h:2595*np.log10(1+h/700)
    edges=700*(10**(np.linspace(mel(50),mel(sr/2),28)/2595)-1)
    bank=np.array([np.maximum(0,np.minimum((hz-a)/(b-a),(c-hz)/(c-b))) for a,b,c in zip(edges,edges[1:],edges[2:])])
    mfcc=fft.dct(np.log(p@bank.T+1e-12),type=2,axis=1,norm='ortho')[:,:13]
    cent=(p@hz)/p.sum(axis=1)
    roll=hz[np.argmax(np.cumsum(p,axis=1)>=.85*p.sum(axis=1)[:,None],axis=1)]
    tilt=np.log(p[:,1:])@ (np.log(hz[1:])-np.log(hz[1:]).mean()) / np.sum((np.log(hz[1:])-np.log(hz[1:]).mean())**2)
    ac=np.fft.irfft(abs(np.fft.rfft(f,n=1024))**2)[:,:512]
    ac=ac/(ac[:,0:1]+1e-12)
    lo,hi=sr//450,sr//65
    lag=np.argmax(ac[:,lo:hi],axis=1)+lo
    corr=ac[np.arange(len(ac)),lag]
    voiced=corr>.3
    pitch=np.where(voiced,sr/lag,0)
    hnr=10*np.log10(np.clip(corr,.001,.999)/(1-np.clip(corr,.001,.999)))
    cep=np.fft.irfft(np.log(p),n=512)
    # Experimental unsmoothed CPP-like peak above linear quefrency baseline.
    q=np.arange(lo,hi); cp=cep[:,lo:hi]; baseline=cp.mean(axis=1)
    cpp=cp.max(axis=1)-baseline
    a=np.column_stack([mfcc,cent,roll,tilt,pitch,hnr,cpp,20*np.log10(rms[active]+1e-12)])
    return np.r_[a.mean(axis=0),a.std(axis=0)],quality

def model(name='svm'):
    estimator={'svm':SVC(kernel='rbf',probability=False),'logistic':LogisticRegression(max_iter=1000),'forest':RandomForestClassifier(n_estimators=100,random_state=42),'prototype':NearestCentroid()}[name]
    return make_pipeline(StandardScaler(),estimator)

def fit(rows,name='svm'):
    if len(set(r['label'] for r in rows))<2: raise ValueError('Enroll at least two classes.')
    return model(name).fit([r['features'] for r in rows],[r['label'] for r in rows])

def predict(m,x):
    start=perf_counter()
    z=m[0].transform([x]); est=m[-1]
    label=str(m.predict([x])[0])
    if hasattr(est,'decision_function'):
        score=np.asarray(est.decision_function(z)).ravel()
        margin=abs(score[0]) if len(score)==1 else np.sort(score)[-1]-np.sort(score)[-2]
        uncertain=margin<.15
    elif hasattr(est,'predict_proba'):
        score=np.sort(est.predict_proba(z)[0]); margin=score[-1]-score[-2]; uncertain=margin<.2
    else:
        d=np.sort(np.linalg.norm(est.centroids_-z,axis=1)); margin=(d[1]-d[0])/(d[1]+1e-9); uncertain=margin<.1
    return dict(label='uncertain' if uncertain else label,raw_label=label,margin=float(margin),latency_ms=(perf_counter()-start)*1000)

def evaluate(rows,name):
    X=np.array([r['features'] for r in rows]); y=np.array([r['label'] for r in rows]); groups=np.array([r['session'] for r in rows])
    if len(set(groups))<2: raise ValueError('Need separate recording sessions.')
    actual=[]; predicted=[]; lat=[]; accepted=[]
    for tr,te in LeaveOneGroupOut().split(X,y,groups):
        if len(set(y[tr]))!=len(set(y)): raise ValueError('Every class must occur in multiple sessions.')
        m=model(name).fit(X[tr],y[tr])
        for i in te:
            p=predict(m,X[i]); actual.append(y[i]); predicted.append(p['raw_label']); lat.append(p['latency_ms']); accepted.append(p['label'] != 'uncertain')
    labels=sorted(set(y))
    keep = np.asarray(accepted, dtype=bool)
    correct = np.asarray(actual) == np.asarray(predicted)
    return dict(coverage=float(keep.mean()), uncertain_count=int((~keep).sum()), accepted_accuracy=float(correct[keep].mean()) if keep.any() else None, balanced_accuracy=balanced_accuracy_score(actual,predicted),report=classification_report(actual,predicted,output_dict=True,zero_division=0),labels=labels,confusion=confusion_matrix(actual,predicted,labels=labels).tolist(),mean_classifier_latency_ms=float(np.mean(lat)),sessions=len(set(groups)))
