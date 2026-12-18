"""Separate method of lines reference for a sloping, partly dry 2D grid."""
import numpy as np,json
from scipy.integrate import solve_ivp
from solver import advance
z=np.array([[.18,.15,.14],[.14,.11,.09],[.08,.04,0.]])
start=np.zeros_like(z);start[0,0]=.06
def rhs(t,y):
    eta=z.ravel()+np.maximum(y,0)
    result=np.zeros(9)
    for i,j in ((i,j) for i in range(9) for j in range(i+1,9) if j-i==3 or (j-i==1 and j%3)):
        head=eta[i]-eta[j]
        h=max(0,max(eta[i],eta[j])-max(z.flat[i],z.flat[j]))
        flux=np.copysign(h**(5/3)*np.sqrt(abs(head))/.035,head)
        result[i]-=flux;result[j]+=flux
    return result
times=np.arange(.5,4.1,.5)
reference=solve_ivp(rhs,(0,4),start.ravel(),method='DOP853',t_eval=times,atol=1e-11,rtol=1e-9)
assert reference.success
errors=[]
for step in [.05,.025,.0125,.00625]:
    v=start.copy();o=np.zeros_like(v);a=np.ones_like(v);frames=[]
    for t in times:
        advance(z,a,a*.035,a[:,:-1],a[:-1],o,o,o,o,o,o,.5,step,1.,v,o.copy())
        assert abs(v.sum()-.06)<1e-10 and v.min()>=0
        frames.append(v.ravel().copy())
    errors.append(float(abs(np.array(frames)-reference.y.T).max()))
print(errors)
assert all(y<x for x,y in zip(errors,errors[1:])) and errors[-1]<.001
open('results/reference.json','w').write(json.dumps(dict(steps=[.05,.025,.0125,.00625],max_depth_error_m=errors,reference=reference.y.tolist()),indent=2))
