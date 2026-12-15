"""Rebuild the decorative surface behind the interactive eight-position dial.
Optional dependencies are NumPy, Pillow and SciPy. Only the numbered outer dial
represents the half-period example. The surface is parametric artwork.
"""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image
root=Path(__file__).resolve().parents[1]
def main():
    size=2080
    field=np.zeros((size,size,3),dtype='float32')
    a=np.linspace(0,2*np.pi,3200,endpoint=False)[None,:]
    b=np.arange(166)[:,None]*(2*np.pi/166)
    def torus(u,v):
        # A corrugated tube projected onto a tilted circular path.
        base=127+19*np.sin(3*u+0.5)+9*np.cos(2*u)
        twist=v+u*3+.68*np.sin(3*u+0.8)
        r=base+(48+18*np.sin(2*u-0.8))*np.cos(twist)
        z=60*np.sin(twist)+43*np.cos(2*u+.33)
        x=r*np.cos(u)
        y=r*np.sin(u)*.86+z*.5
        angle=-.68
        return (np.cos(angle)*x-np.sin(angle)*y,np.sin(angle)*x+np.cos(angle)*y,z)
    def add(x,y,z,lum):
        d=np.clip((x-.3*y+125)/250+.19*np.sin(.048*z),0,1)
        tone=np.column_stack([np.interp(d.ravel(),[0,.23,.5,.75,1],p) for p in ([.016,.03,.20,.60,.82],[.81,.43,.115,.09,.23],[1,1,1,1,.95])])
        strength=(np.broadcast_to(lum,x.shape)*(.69+.34*np.sin(z/62))).ravel()
        ix=(x.ravel()*4+size/2).astype(int);iy=(y.ravel()*4+size/2).astype(int)
        np.add.at(field,(iy,ix),tone*strength[:,None])
    x,y,z=torus(a,b)
    add(x,y,z,1.3*(.72+.35*np.sin(b*35)))
    u=np.arange(136)[:,None]*2*np.pi/136
    vx=np.arange(1350)[None,:]*2*np.pi/1350
    x,y,z=torus(u+vx*.065,vx)
    add(x,y,z,.32)
    # Radial particles and dotted trajectories
    r=np.random.default_rng(42)
    a=r.uniform(0,2*np.pi,10500); b=r.uniform(0,2*np.pi,10500)
    x,y,z=torus(a,b); x+=r.normal(0,17,len(a));y+=r.normal(0,17,len(a))
    add(x,y,z,r.uniform(0,4,len(a)))
    def glow(arr,scale):return gaussian_filter(arr,(scale,scale,0))
    fine=glow(field,1.03)
    base=field.reshape(size//4,4,size//4,4,3).mean(axis=(1,3))
    light=glow(base,1.8)*.58+glow(base,7)*.51+glow(base,26)*.65
    light=np.asarray(Image.fromarray((np.clip(light,0,1)*255).astype('uint8')).resize((size,size),Image.Resampling.BICUBIC))/255
    rgb=1-np.exp(-(fine*1.04+light*.64))
    alpha=np.clip(rgb.max(axis=-1,keepdims=True)*1.3,1e-8,1)
    image=Image.fromarray(np.uint8(np.clip(np.concatenate([rgb/alpha,alpha],axis=2),0,1)*255))
    image.resize((1456,1456),Image.Resampling.LANCZOS).save(root/'docs'/'surface.webp',quality=94,method=6)
if __name__=='__main__':main()
