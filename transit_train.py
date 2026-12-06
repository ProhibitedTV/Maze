"""Seeded scenic railway motion. All car geometry stays beyond the platform."""
import math
import random

CAR_LENGTH=3.6
CAR_WIDTH=1.56
CAR_GAP=.20
TRACK_CENTER=-.8
PERIOD=120.
MAX_CARS=3

def car_count(width):
    return max(1,min(MAX_CARS,(width-2)//5))

def train_positions(width,seed,elapsed):
    if not math.isfinite(elapsed):
        raise ValueError("nonfinite train time")
    n=car_count(width)
    spacing=CAR_LENGTH+CAR_GAP
    length=CAR_LENGTH+(n-1)*spacing
    # Every cycle begins and ends fully beyond the scenic track enclosure.
    # The first pass starts promptly, and the remainder is quiet station time.
    start=.5-length/2
    end=width-1.5+length/2
    duration=(end-start)/4.
    rng=random.Random((0 if seed is None else seed)^0x5241494c)
    delay=rng.uniform(.5,2.)
    t=elapsed%PERIOD-delay
    if not 0<=t<duration:
        return ()
    center=start+4.*t
    if rng.randrange(2):
        center=width-1-center
    return tuple(p for i in range(n)
                 if (p:=center+(i-(n-1)/2)*spacing)+CAR_LENGTH/2>.5
                 and p-CAR_LENGTH/2<width-1.5)
