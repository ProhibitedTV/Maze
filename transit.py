"""Original underground terminal; track scenery is outside the navigation grid."""
import numpy as np

CEILING=2.85
TRACK_FLOOR=-.46
TRACK_BACK=-1.9
PLATFORM_EDGE=.5
RAIL_Z=(-.30,-1.30)
MAX_SIGNS=24

def carve_platform(maze):
    """A three-cell-deep platform preserving every original passage."""
    for z in range(1,min(4,len(maze)-1)):
        for x in range(1,len(maze[0])-1):
            maze[z][x]=0

def track_opening(x,z,dx,dz):
    return z==1 and (dx,dz)==(0,-1)

def station_signs(width):
    return tuple(range(2,width-1, max(5,(width+MAX_SIGNS-1)//MAX_SIGNS)))[:MAX_SIGNS]

GLYPHS={
    "L":("10000","10000","10000","10000","10000","10000","11111"),
    "I":("11111","00100","00100","00100","00100","00100","11111"),
    "N":("10001","11001","11001","10101","10011","10011","10001"),
    "E":("11111","10000","10000","11110","10000","10000","11111"),
    "0":("01110","10001","10011","10101","11001","10001","01110"),
    "7":("11111","00001","00010","00100","01000","01000","01000"),
    " ":("00000",)*7,
}

def sign_pixels():
    """Hand-authored pixel lettering, fictional line identifier."""
    text="LINE 07"
    pixels=np.empty((32,128,3),dtype=np.uint8)
    pixels[:]=[21,42,49]
    pixels[1:3]=[130,184,182]
    pixels[-3:-1]=[130,184,182]
    for i,char in enumerate(text):
        for y,row in enumerate(GLYPHS[char]):
            for x,bit in enumerate(row):
                if bit=="1":
                    pixels[5+y*3:8+y*3,2+i*18+x*3:5+i*18+x*3]=[235,239,217]
    return pixels[::-1].copy()
