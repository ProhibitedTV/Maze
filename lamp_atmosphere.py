"""Slow, bounded, independently seeded fluorescent fixture failures."""
from dataclasses import dataclass
import math
import random

MAX_FAILING=16
PERIODS=(20.,30.,40.,60.)
MAX_PANEL_DIM=.82
MAX_POOL_DIM=.27


@dataclass(frozen=True)
class Lamp:
    cell: tuple
    cells: tuple
    period: float
    phase: float

    def dim(self,seconds):
        # Raised cosine with zero slope at the dark and bright endpoints.
        wave=.5+.5*math.cos(math.tau*(seconds%self.period)/self.period+self.phase)
        return wave**4


def failing_lamps(maze,fixtures,seed):
    """Select a bounded subset and disjoint immediate-neighbor light pools."""
    from pathfinding import find_neighbors
    rng=random.Random((seed if seed is not None else 0)^0x4c414d50)
    candidates=sorted(fixtures)
    rng.shuffle(candidates)
    if candidates:
        nearest=min(candidates,key=lambda p:abs(p[0]-1)+abs(p[1]-1))
        candidates.remove(nearest)
        candidates.insert(0,nearest)
    chosen=[]
    occupied=set()
    for p in candidates:
        if p in occupied:
            continue
        # A neighboring working lamp must retain its own light pool.
        cells=(p,)+tuple(q for q in find_neighbors(maze,p)
                         if q not in fixtures and q not in occupied)
        occupied.update(cells)
        chosen.append(Lamp(p,cells,rng.choice(PERIODS),rng.uniform(0,math.tau)))
        if len(chosen)>=min(MAX_FAILING,max(1,len(fixtures)//3)):
            break
    return tuple(chosen)
