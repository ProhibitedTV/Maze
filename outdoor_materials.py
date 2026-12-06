"""Original sky-matched baked wall shading and masonry."""
import math
import numpy as np

# Match the directional discs in environment_skies. Color is a stylized
# ambient/direct mixture, not a shadow map or physically calibrated lighting.
PROFILES={
    "twilight": ((.46,.62,.91),(.72,.83,1.),-1.1,.35),
    "sanctuary": ((.64,.49,.39),(1.,.76,.49),-1.25,.13),
    "overgrowth": ((.75,.85,.77),(.87,.96,.85),.9,.57),
    "observatory": ((.50,.58,.83),(.69,.78,1.),0.,.8),
}

def wall_light(theme,dx,dz,height):
    ambient,direct,az,alt=PROFILES[theme]
    facing=max(0.,dx*math.cos(az)+dz*math.sin(az))*math.cos(alt)
    weight=.18+.50*facing
    sky=.72+.28*min(1.,max(0.,height/1.4))
    return tuple(min(1.,sky*(a*(1-weight)+d*weight)*1.28) for a,d in zip(ambient,direct))

def masonry_pixels(theme,size=256):
    if theme not in ("twilight","sanctuary") or size<32 or size%32:
        raise ValueError("unsupported masonry")
    y,x=np.indices((size,size))
    rng=np.random.default_rng(6240 if theme=="twilight" else 6241)
    row=y//(size//4)
    u=(x+(row%2)*(size//4))%(size//2)
    v=y%(size//4)
    edge=np.minimum.reduce((u,v,size//2-1-u,size//4-1-v))
    stone=rng.uniform(-11,11,(4,2))[row,((x+(row%2)*(size//4))//(size//2))%2]
    grain=rng.normal(0,2.8,(size,size))
    mottling=4*np.sin(x*math.tau/size*3+y*math.tau/size*2)+3*np.cos(y*math.tau/size*5-x*math.tau/size)
    base=np.array([131.,151.,176.] if theme=="twilight" else [182.,147.,105.])
    pixels=base+(stone+grain+mottling)[:,:,None]
    pixels=np.where((edge<2)[:,:,None],pixels*.57,pixels)
    pixels=np.where((edge==2)[:,:,None],pixels*.78,pixels)
    pixels=np.where(((u==3)|(v==3))[:,:,None],pixels*1.09,pixels)
    return np.clip(pixels,0,255).astype(np.uint8)
