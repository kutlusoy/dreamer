import json,numpy as np,onnxruntime
from dreamer import score
from scipy.io.wavfile import write
onnxruntime.set_default_logger_severity(4)
for name in ['ensemble','choir']:
 p=json.load(open('../../examples/'+name+'.json'))
 for mode in ['piper-world','classic']:
  s=p['score']
  s['vocal_engine']=mode
  score.validate(s)
  x=score.vocals(p,s)
  print(name,mode,len(x),np.max(abs(x)),np.std(x),flush=True)
  assert np.isfinite(x).all() and x.std() > .01
  write(name+'-'+mode+'.wav',48000,(x*min(.1/x.std(),.97/max(abs(x)))*32767).astype('int16'))
