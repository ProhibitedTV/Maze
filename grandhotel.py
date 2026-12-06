"""Seeded hotel room and closed elevator fronts on actual physical walls."""
import random

MAX_ROOMS_PER_FLOOR=90

def hotel_fronts(layout,seed):
    rng=random.Random((0 if seed is None else seed)^0x484f5447)
    floors=[[],[]]
    for cell in layout.cells():
        floor=layout.floor(cell)
        if floor<0:
            continue
        open_dirs=layout.open_dirs(cell)
        walls=[(dx,dz) for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)) if (dx,dz) not in open_dirs]
        if walls:
            floors[floor].append((cell,*rng.choice(walls)))
    for floor,candidates in enumerate(floors):
        rng.shuffle(candidates)
        if candidates:
            # One closed decorative elevator per floor, not a transport link.
            yield (*candidates[0],0,True)
        for index,front in enumerate(candidates[1:MAX_ROOMS_PER_FLOOR+1]):
            yield (*front,(floor+1)*100+index+1,False)
