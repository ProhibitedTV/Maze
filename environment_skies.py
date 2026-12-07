"""Original spherical sky panoramas; baked once, not sampled from external imagery."""
import math
import numpy as np

SKIES=("twilight","sanctuary","overgrowth","observatory")

def _smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)

def _noise(x,y,z,scale,seed):
    # Continuous value noise in direction space, including the longitude seam.
    rng=np.random.default_rng(seed)
    n=int(scale)*2+5
    grid=rng.random((n,n,n),dtype=np.float32)
    p=[(v+1)*scale+1 for v in (x,y,z)]
    i=[np.floor(v).astype(np.int32) for v in p]
    f=[_smooth(0,1,v-k) for v,k in zip(p,i)]
    out=np.zeros_like(x,dtype=np.float32)
    for a in (0,1):
        for b in (0,1):
            for c in (0,1):
                out+=grid[i[0]+a,i[1]+b,i[2]+c]*(f[0] if a else 1-f[0])*(f[1] if b else 1-f[1])*(f[2] if c else 1-f[2])
    return out

def panorama(theme,width=2048,height=1024):
    if theme not in SKIES+('jungle','redwood','desert','swamp','bamboo') or width<64 or height<32:
        raise ValueError("unsupported panorama")
    lon=(np.arange(width,dtype=np.float32)/width-.5)*math.tau
    lat=(np.arange(height,dtype=np.float32)/(height-1)-.5)*math.pi
    x=np.cos(lat)[:,None]*np.cos(lon)[None,:]
    z=np.cos(lat)[:,None]*np.sin(lon)[None,:]
    y=np.broadcast_to(np.sin(lat)[:,None],x.shape)
    up=_smooth(-.06,.87,y)
    index=(SKIES+('jungle','redwood','desert','swamp','bamboo')).index(theme)
    seed=4100+index*100
    # Separate horizons and zeniths establish each world's own time of day.
    horizon,zenith,ground,cloud_dark,cloud_light=(
        ((99,91,130),(16,25,61),(35,36,53),(32,39,70),(137,121,151)),
        ((241,158,99),(70,107,153),(82,59,48),(114,79,90),(255,218,164)),
        ((178,192,183),(78,123,145),(51,74,63),(92,117,122),(226,235,218)),
        ((24,32,62),(5,10,29),(9,13,30),(13,22,52),(80,89,134)),
        ((201,218,174),(99,161,188),(38,70,43),(108,146,137),(246,242,208)),
        ((198,204,186),(111,142,157),(60,75,61),(111,128,128),(224,226,206)),
        ((249,189,121),(78,130,188),(147,99,59),(174,122,106),(255,224,177)),
        ((175,183,155),(91,125,126),(48,64,43),(92,116,106),(205,213,187)),
        ((213,226,174),(113,167,177),(58,76,43),(129,155,119),(242,244,202))
    )[index]
    pix=np.asarray(horizon,dtype=np.float32)[None,None,:]*(1-up[:,:,None])+np.asarray(zenith,dtype=np.float32)[None,None,:]*up[:,:,None]
    n=sum(w*_noise(x,y,z,s,seed+s) for s,w in ((3,.52),(7,.25),(15,.14),(31,.06),(63,.03)))
    fine=_noise(x,y,z,23,seed+71)
    if theme=="observatory":
        band=np.exp(-((y-.30*x+.16*z)/.19)**2)
        pix+=band[:,:,None]*(.2+n[:,:,None])*np.array([27,40,74])
        pix+=band[:,:,None]*_smooth(.44,.72,n)[:,:,None]*np.array([45,19,48])
    else:
        cloud=_smooth(.43 if theme in ("overgrowth","jungle","redwood","swamp","bamboo") else .51,.73,n+.06*(fine-.5))
        cloud*= _smooth(-.025,.19,y)*(1-.35*_smooth(.75,1,y))
        tone=_smooth(.35,.72,n+.12*fine)
        tint=np.asarray(cloud_dark)[None,None,:]*(1-tone[:,:,None])+np.asarray(cloud_light)[None,None,:]*tone[:,:,None]
        pix=pix*(1-cloud[:,:,None]*.87)+tint*cloud[:,:,None]*.87
    # Soft atmospheric aureole and a small directional disc. Overcast has
    # only a broad, diffuse bright patch; the observatory has no daylight.
    if theme!="observatory":
        az,alt=((-1.1,.35),(-1.25,.13),(.9,.57),(0.,0.),(.55,.82),(-.65,.42),(-1.1,.20),(.2,.32),(.75,.66))[index]
        dot=np.clip(x*math.cos(alt)*math.cos(az)+y*math.sin(alt)+z*math.cos(alt)*math.sin(az),-1,1)
        angle=np.arccos(dot)
        glow=np.exp(-(angle/(.23 if theme in ("overgrowth","jungle","redwood","swamp","bamboo") else .19))**2)
        disk=_smooth(.024,.016,angle) if theme not in ("overgrowth","jungle","redwood","swamp","bamboo") else 0.
        pix+=glow[:,:,None]*np.array((26,31,49) if theme=="twilight" else (72,41,17) if theme in ("sanctuary","desert") else (35,39,29))
        if theme not in ("overgrowth","jungle","redwood","swamp","bamboo"):
            c=np.array((217,226,246) if theme=="twilight" else (255,244,196))
            pix=pix*(1-disk[:,:,None])+c*disk[:,:,None]
    if theme in ("twilight","observatory"):
        rng=np.random.default_rng(seed+99)
        for _ in range(width*height//(660 if theme=="observatory" else 3500)):
            sy=int(rng.integers(height//2+12,height-2))
            sx=int(rng.integers(0,width))
            intensity=float(rng.uniform(25,205 if theme=="observatory" else 100))
            pix[sy,sx]+=intensity*np.array([.88,.95,1.])
            if intensity>170:
                pix[sy,(sx+1)%width]+=intensity*.18
                pix[sy,(sx-1)%width]+=intensity*.18
                pix[sy+1,sx]+=intensity*.15
                pix[sy-1,sx]+=intensity*.15
    below=(1-_smooth(-.36,-.02,y))[:,:,None]
    pix=pix*(1-below)+np.asarray(ground)*below
    return np.clip(pix,0,255).astype(np.uint8)
