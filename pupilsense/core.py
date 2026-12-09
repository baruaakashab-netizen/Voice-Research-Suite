"""Timestamp-preserving pupil preprocessing; units seconds and diameter mm."""
import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter1d

def process(df,velocity=12,margin=.08,max_gap=.35,sigma=.04,baseline=.5):
    if not all(np.isfinite([velocity,margin,max_gap,sigma,baseline])) or velocity<=0 or margin<0 or max_gap<0 or sigma<0 or baseline<=0: raise ValueError("Invalid processing parameters.")
    df=df.copy()
    t=pd.to_numeric(df['time'],errors='raise').to_numpy(float)
    if len(t)<3 or not np.isfinite(t).all() or np.any(np.diff(t)<=0): raise ValueError('Timestamps must be finite and strictly increasing.')
    dt=np.median(np.diff(t))
    if np.max(abs(np.diff(t)-dt))>dt*.25: raise ValueError('Resample irregular timestamps before filtering.')
    for eye in ('left','right'):
        if eye not in df: continue
        raw=pd.to_numeric(df[eye],errors='coerce').to_numpy(float)
        bad=~np.isfinite(raw)|(raw<1)|(raw>9)
        if eye+'_valid' in df: bad|=df[eye+'_valid'].to_numpy()!=1
        speed=abs(np.diff(raw)/np.diff(t)); idx=np.where(speed>velocity)[0]
        bad[idx]=True; bad[idx+1]=True
        for i in np.flatnonzero(bad.copy()):
            bad[np.searchsorted(t,t[i]-margin):np.searchsorted(t,t[i]+margin,side='right')]=True
        clean=raw.copy(); clean[bad]=np.nan
        edges=np.flatnonzero(np.diff(np.r_[False,bad,False]))
        for a,b in zip(edges[::2],edges[1::2]):
            if a>0 and b<len(t) and t[b]-t[a-1]<=max_gap:
                clean[a:b]=np.interp(t[a:b],t[[a-1,b]],clean[[a-1,b]])
        if sigma>0:
            good=np.isfinite(clean); borders=np.flatnonzero(np.diff(np.r_[False,good,False]))
            for a,b in zip(borders[::2],borders[1::2]): clean[a:b]=gaussian_filter1d(clean[a:b],sigma/dt)
        df[eye+'_artifact']=bad; df[eye+'_clean']=clean
        groups=df.groupby('trial',sort=False).indices if 'trial' in df else {'all':np.arange(len(t))}
        sub=np.full(len(t),np.nan); div=sub.copy()
        for ix in groups.values():
            vals=clean[ix[t[ix]-t[ix[0]]<baseline]]
            base=np.mean(vals[np.isfinite(vals)]) if np.isfinite(vals).any() else np.nan
            sub[ix]=clean[ix]-base; div[ix]=clean[ix]/base if base>0 else np.nan
        df[eye+'_subtract']=sub;df[eye+'_divide']=div
    if not any(e in df for e in ('left','right')): raise ValueError('Need left or right diameter column.')
    return df
