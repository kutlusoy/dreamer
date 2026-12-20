"""Rescore the 30 second cut from the dry orchestral and blade stems."""
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

def master(music, blades, sr):
    rng = np.random.default_rng(625)
    s = np.arange(sr*30)/sr
    u = np.where(s<25.25,s-3,22.25+(s-25.25)*.5)
    def ramp(x):
        return np.clip(x,0,1)
    def sample(data):
        return np.stack([np.interp(u,np.arange(len(data))/sr,ch,left=0,right=0)
                         for ch in data.T],axis=1)
    def air(cut):
        a = sosfilt(butter(2,cut,fs=sr,output='sos'),rng.normal(size=s.size))
        return a/a.std()
    # Pull the orchestra down before the final clash and let the room tail decay.
    duck = 1-.94*ramp((s-23.9)/.89)
    out = sample(music)*duck[:,None]+sample(blades)*ramp(s-3.54)[:,None]
    bed = (.03*np.sin(2*np.pi*38*s)+.018*np.sin(2*np.pi*56.6*s)+.018*air(180))
    out += (bed*ramp(28-s))[:,None]
    for k,start in enumerate([3.54,4.44]):
        t = s-start
        v = np.maximum(0,t)
        phase = 2*np.pi*(79*v+71*(1-np.exp(-6*v)))
        ignition = (.21*np.sin(phase)+.095*air(3400))*np.exp(-5*v)*ramp(t*100)
        out[:,k] += ignition
        out[:,1-k] += .56*ignition
    for start in [5.5,11.5,16.5,23,25.25,27.67]:
        v = np.maximum(s-start,0)
        impact = (.32*np.sin(2*np.pi*(43*v+4*(1-np.exp(-21*v))))+.09*air(370))
        out += (impact*ramp((s-start)*155)*np.exp(-v*(2.5 if start>25 else 6)))[:,None]
    for k in range(2):
        t = np.arange(2*sr)/sr
        ir = rng.normal(size=t.size)*np.exp(-3.7*t)*ramp((t-.05)*45)
        out[:,k] += .21*fftconvolve(out[:,k],ir/np.linalg.norm(ir))[:len(s)]
    return np.tanh(1.46*out)*ramp(s*2)[:,None]*ramp(30-s)[:,None]
