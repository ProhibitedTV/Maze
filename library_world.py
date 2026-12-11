"""Original endless library: wall-recessed bookcases, warm wood and reading bays."""
import math
import random
import numpy as np
from jungle import boundary_faces,region

CEILING=2.65
TALL_CEILING=3.45
MAX_DETAIL=420
CASE_VARIANTS=8
CASE_TILE=256
CASE_PAD=4
SHELF_LEVELS=(.19,.61,1.03,1.45,1.87,2.29)
COLORS=((.36,.13,.10),(.19,.29,.20),(.19,.23,.33),(.49,.35,.17),(.36,.27,.23),(.25,.20,.29))

def ceiling_plan(maze):
    return {(x,z):TALL_CEILING if sum(not maze[z+dz][x+dx] for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)))>=3 else CEILING
            for z,row in enumerate(maze) for x,v in enumerate(row) if not v}

VAULT_RISE=.32
MAX_VAULTS=192
VAULT_STEPS=8

def vault_cells(heights):
    """Bounded tall-bay detail, nearest the entrance first."""
    cells=[p for p,h in heights.items() if h==TALL_CEILING]
    cells.sort(key=lambda p:(abs(p[0]-1)+abs(p[1]-1),p[1],p[0]))
    return frozenset(cells[:MAX_VAULTS])

def vault_height(u,v):
    """Square domical vault; every edge meets the original flat spring line."""
    return TALL_CEILING+VAULT_RISE*(1.-(2.*max(abs(u),abs(v)))**2)

def vault_plaster_color(u,v,light=0.):
    """Continuous baked plaster shading at a mesh vertex.

    Shared edges use identical values; the lamp contribution is supplied
    by the existing world-space fixture pool. No extra geometry or pass.
    """
    crown=max(0.,min(1.,(vault_height(u,v)-TALL_CEILING)/VAULT_RISE))
    light=max(0.,min(1.,light))
    shade=.83+.17*crown
    return (.70*shade+.075*light,.61*shade+.052*light,.48*shade+.025*light)

def vault_quads(x,z):
    """Static curved plaster panels and diagonal timber ribs, in local cell bounds."""
    def point(u,v,offset=0.):
        return x+u,vault_height(u,v)-offset,z+v
    steps=VAULT_STEPS
    for i in range(steps):
        u=-.5+i/steps
        for j in range(steps):
            v=-.5+j/steps
            corners=((u,v),(u+1/steps,v),(u+1/steps,v+1/steps),(u,v+1/steps))
            # Slightly darker spring lines and warmer crown; no extra light pass.
            shade=.80+.20*(vault_height(u+.5/steps,v+.5/steps)-TALL_CEILING)/VAULT_RISE
            yield (.70*shade,.61*shade,.48*shade),tuple(point(a,b) for a,b in corners)
    for sign in (-1,1):
        for i in range(steps):
            a=-.5+i/steps
            b=-.5+(i+1)/steps
            # Narrow tapered ribbons stay inside the cell even at corners.
            wa=min(.034,.5-abs(a))
            wb=min(.034,.5-abs(b))
            # Use the lower plaster edge for both sides of each timber
            # section. Following the ideal curve independently at each edge
            # lets the ribbon cut through the coarser, tessellated plaster.
            def rib_station(u,width):
                lo,hi=sign*u-width,sign*u+width
                y=min(vault_height(u,lo),vault_height(u,hi))-.075
                return (x+u,y,z+lo),(x+u,y,z+hi)
            a0,a1=rib_station(a,wa)
            b0,b1=rib_station(b,wb)
            yield (.39,.24,.12),(a0,b0,b1,a1)


RIB_DEPTH=.025
SPRINGLINE_WIDTH=.045
SPRINGLINE_DEPTH=.06

def detailed_vault_quads(x,z):
    """Static plaster, profiled timber and a mitered spring-line cornice.

    Retain the tested ribbon clearance and extrude only into the room.
    The bounded mesh adds no render pass or navigation geometry.
    """
    for i,(color,q) in enumerate(vault_quads(x,z)):
        if i<VAULT_STEPS**2:
            yield color,q
            continue
        a,b,c,d=q
        aa,bb,cc,dd=((px,py-RIB_DEPTH,pz) for px,py,pz in q)
        yield color,(aa,bb,cc,dd)
        yield tuple(v*.75 for v in color),(a,b,bb,aa)
        yield tuple(min(1.,v*1.15) for v in color),(d,dd,cc,c)
    outer=((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))
    inner=tuple((a*(1-2*SPRINGLINE_WIDTH),b*(1-2*SPRINGLINE_WIDTH)) for a,b in outer)
    h=TALL_CEILING
    def p(v,y):
        return x+v[0],y,z+v[1]
    for i in range(4):
        j=(i+1)%4
        yield (.32,.20,.11),tuple(p(v,h-SPRINGLINE_DEPTH) for v in (outer[i],outer[j],inner[j],inner[i]))
        yield (.43,.29,.16),(p(inner[i],h-SPRINGLINE_DEPTH),p(inner[j],h-SPRINGLINE_DEPTH),p(inner[j],h),p(inner[i],h))

MAX_TRANSITION_ARCHES=96
ARCH_STEPS=8
ARCH_DEPTH=.065

def transition_arches(steps):
    """Select a bounded set of tall-side decorative arches near the entrance."""
    return tuple(sorted(steps,key=lambda s:(abs(s[0]-1)+abs(s[1]-1),
                                            s[1],s[0],s[2],s[3]))[:MAX_TRANSITION_ARCHES])

def transition_arch_quads(x,z,dx,dz,low,high):
    """Segmental timber molding over the sealed ceiling step.

    All geometry sits on the tall side and above the lower ceiling.
    The original closure remains intact; this is not a new opening.
    """
    rise=min(.30,(high-low)*.5)
    width=min(.075,(high-low)*.2)
    def point(u,depth,y):
        return x+dx*(.5+depth)-dz*u,y,z+dz*(.5+depth)+dx*u
    def height(u):
        return low+.025+rise*(1.-(2*u)**2)
    for i in range(ARCH_STEPS):
        a=-.5+i/ARCH_STEPS
        b=-.5+(i+1)/ARCH_STEPS
        ya,yb=height(a),height(b)
        # Front face, soffit and top return share stations exactly.
        af,bf=point(a,ARCH_DEPTH,ya),point(b,ARCH_DEPTH,yb)
        at,bt=point(a,ARCH_DEPTH,ya+width),point(b,ARCH_DEPTH,yb+width)
        yield (.42,.27,.14),(af,bf,bt,at)
        yield (.28,.17,.085),(point(a,0.,ya),point(b,0.,yb),bf,af)
        yield (.49,.33,.18),(at,bt,point(b,0.,yb+width),point(a,0.,ya+width))
    for u in (-.5,.5):
        y=height(u)
        yield (.34,.21,.11),(point(u,0.,y),point(u,ARCH_DEPTH,y),
                              point(u,ARCH_DEPTH,y+width),point(u,0.,y+width))

def fixture_cells(heights):
    """Use the same deterministic locations for fixtures and their baked pools."""
    return {(x,z):h for (x,z),h in heights.items()
            if (x+2*z)%5==1 or (h>CEILING and (x+z)%2==0)}


def fixture_pool(x,z,fixtures):
    """Continuous world-space falloff; shared tile vertices get the same light."""
    cx,cz=round(x),round(z)
    peak=0.
    for lz in range(cz-1,cz+2):
        for lx in range(cx-1,cx+2):
            h=fixtures.get((lx,lz))
            if h is None:
                continue
            high=h>CEILING
            radius=1.33 if high else 1.15
            weight=max(0.,1.-((x-lx)**2+(z-lz)**2)/radius**2)
            peak=max(peak,(.83 if high else 1.)*weight*weight)
    return peak

def case_kind(x,z,dx,dz,seed):
    rng=random.Random((seed or 0)^((x*73856093+z*19349663+dx*1619+dz*3583)))
    return rng.randrange(CASE_VARIANTS)

def detailed_faces(maze,seed):
    rng=random.Random((seed or 0)^0x4c494252)
    faces=list(boundary_faces(maze))
    rng.shuffle(faces)
    faces.sort(key=lambda p:abs(p[0]-1)+abs(p[1]-1)>4)
    return tuple(faces[:MAX_DETAIL])

def books(x,z,dx,dz,seed):
    rng=random.Random((seed or 0)^((x*73856093+z*19349663+dx*1619+dz*3583)))
    for y in SHELF_LEVELS[:-1]:
        u=-.40+rng.uniform(0.,.065)
        while u<.36:
            w=min(.40-u,rng.uniform(.029,.102))
            h=rng.uniform(.18,.36)
            if rng.random()<.095:
                u+=w+.04
                continue
            tone=rng.uniform(.75,1.22)
            yield u+w/2,y+h/2,w-.005,h,tuple(min(1.,c*tone) for c in rng.choice(COLORS))
            u+=w+.008

def parquet_pixels(size=256):
    """Tileable staggered hardwood with narrow joints and board-specific grain."""
    rng=np.random.default_rng(6821)
    y,x=np.indices((size,size),dtype=float)
    u=(x+.5)/size; v=(y+.5)/size
    row=np.floor(v*8).astype(int)
    along=u*3+(row%2)*.5
    board=np.floor(along).astype(int)%3
    s=along%1; t=(v*8)%1
    tone=rng.uniform(-9,9,(8,3))[row,board]
    phase=rng.uniform(0,math.tau,(8,3))[row,board]
    # Grain runs along each plank, with slow longitudinal waviness.
    bend=.55*np.sin(math.tau*2*s+phase)+.18*np.cos(math.tau*5*s+phase)
    grain=4.8*np.sin(math.tau*7*t+bend)+2.2*np.cos(math.tau*17*t+2*bend)
    grain+=1.8*np.cos(math.tau*3*t+phase)+1.1*np.sin(math.tau*(11*u+13*v))
    p=np.array([137.,96.,61.])+(grain+tone)[:,:,None]*np.array([1.,.83,.61])
    # Use tile-space distances so long and short joints have equal width.
    edge=np.minimum(np.minimum(s,1-s)/3,np.minimum(t,1-t)/8)
    joint=np.clip(edge/.0035,0.,1.)
    bevel=np.clip((.008-edge)/.0045,0.,1.)*joint
    p=p*(.52+.48*joint)[:,:,None]+bevel[:,:,None]*np.array([7.,5.,3.])
    return np.clip(p,0,255).astype(np.uint8)

def case_pixels(size=CASE_TILE, variant=0):
    """One deterministic case face: varied bindings, recessed gaps and shelf lips."""
    rng=np.random.default_rng(6822+109*variant)
    p=np.empty((size,size,3),dtype=float)
    p[:]=[43,30,22]
    for row in range(5):
        y0=round(row*size/5)
        y1=round((row+1)*size/5)
        x=3+int(rng.integers(0,12))
        while x<size-4:
            w=int(rng.integers(7,20));w=min(w,size-4-x)
            h=int(rng.integers(max(6,y1-y0-18),max(7,y1-y0-5)))
            if rng.random()<.13:
                x+=w
                continue
            base=np.array(COLORS[int(rng.integers(0,len(COLORS)))])*rng.uniform(190,300)
            p[y0+4:y0+4+h,x:x+w-1]=base
            p[y0+4:y0+4+h,x:x+1]=base*.62
            p[y0+4:y0+4+h,x+w-2:x+w-1]=base*1.16
            if w>=9:
                foil=np.array([142,105,60])*rng.uniform(.68,1.24)
                for off in ((6,h-5) if rng.random()<.52 else (h//2,h//2+2)):
                    if 1<off<h:p[y0+4+off:y0+5+off,x+2:x+w-2]=foil
                if h>13 and rng.random()<.25:
                    p[y0+13:y0+17,x+2:x+w-2]=base*.57
            x+=w+1
        p[y0:y0+4]=[104,66,36]
    p[:,:3]=[93,57,31];p[:,-3:]=[93,57,31]
    p+=rng.normal(0,1.8,p.shape[:2])[:,:,None]
    return np.clip(p,0,255).astype(np.uint8)


def case_atlas_pixels():
    # 4x2 atlas with replicated edges; a single texture keeps the wall batch.
    tiles=[np.pad(case_pixels(variant=i),((CASE_PAD,CASE_PAD),(CASE_PAD,CASE_PAD),(0,0)),
                  mode="edge") for i in range(CASE_VARIANTS)]
    return np.concatenate([np.concatenate(tiles[i:i+4],axis=1)
                           for i in range(0,CASE_VARIANTS,4)],axis=0)


def case_uv(kind,u,v):
    pitch=CASE_TILE+2*CASE_PAD
    return ((kind%4*pitch+CASE_PAD+.5+u*(CASE_TILE-1))/(4*pitch),
            (kind//4*pitch+CASE_PAD+.5+v*(CASE_TILE-1))/(2*pitch))


def has_raised_books(x,z,kind):
    return kind%4==0 or abs(x-1)+abs(z-1)<=2
