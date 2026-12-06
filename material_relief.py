"""Original periodic relief fields and precomputed tangent-space shading.

These are texture-space normal-derived details, not runtime PBR normal maps.
All fields wrap, preserve the underlying color pattern and require no new pass.
"""
import numpy as np

MATERIALS=("ceramic","concrete","tread","terrazzo","carpet","wallpaper")

def height_field(material,size):
    if material not in MATERIALS or size<16 or size%16:
        raise ValueError("material and size must support periodic relief")
    y,x=np.indices((size,size),dtype=float)
    u=x/size; v=y/size
    rng=np.random.default_rng(5400+MATERIALS.index(material))
    grain=rng.random((size,size))-.5
    if material=="ceramic":
        edge=np.minimum.reduce((u*4%1,1-u*4%1,v*4%1,1-v*4%1))
        return .9*np.clip((edge-.045)/.10,0,1)+.025*grain
    if material=="concrete":
        edge=np.minimum.reduce((u*2%1,1-u*2%1,v*2%1,1-v*2%1))
        pits=np.where(grain<-.46,-.24,0.)
        return .42*np.clip(edge*20,0,1)+pits+.11*grain+.07*np.cos(2*np.pi*(3*u+2*v))
    if material=="tread":
        return .36*np.cos(2*np.pi*v*(size//8))+.12*grain
    if material=="terrazzo":
        edge=np.minimum.reduce((u*2%1,1-u*2%1,v*2%1,1-v*2%1))
        return .3*np.clip(edge*28,0,1)+.07*grain
    if material=="carpet":
        return .15*np.sin(2*np.pi*u*(size//4))*np.cos(2*np.pi*v*(size//4))+.09*grain
    return .12*np.cos(2*np.pi*u*(size//8))+.08*np.cos(2*np.pi*v*(size//4))+.04*grain

def normals_from_height(height):
    h=np.asarray(height,dtype=float)
    if h.ndim!=2 or not np.isfinite(h).all():
        raise ValueError("finite two-dimensional height field required")
    dx=(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))*.5
    dy=(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))*.5
    n=np.stack((-dx,-dy,np.ones_like(h)),axis=-1)
    return n/np.linalg.norm(n,axis=-1,keepdims=True)

def relief_pixels(pixels,material):
    """Baked soft directional response with small bounded contrast."""
    a=np.asarray(pixels)
    if a.ndim!=3 or a.shape[0]!=a.shape[1] or a.shape[2]!=3:
        raise ValueError("square RGB source required")
    h=height_field(material,a.shape[0])
    n=normals_from_height(h)
    light=np.array([-.48,.36,.80])
    light/=np.linalg.norm(light)
    diffuse=np.sum(n*light,axis=-1)-light[2]
    # Retain albedo and overall brightness: fine surface relief only.
    gain=np.clip(1.+.48*(diffuse-diffuse.mean()),.82,1.12)
    return np.clip(np.rint(a.astype(float)*gain[:,:,None]),0,255).astype(np.uint8)
