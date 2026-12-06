"""Native matched-camera localized-light evidence; invoked only under Xvfb."""
import math
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame
import numpy as np
from OpenGL.GL import *
from dataclasses import replace
from atmosphere import NEUTRAL
from main import restart_maze
from camera import Camera
from renderer import Renderer
from pathfinding import find_neighbors
from tour import heading

pygame.display.init()
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_COMPATIBILITY)
pygame.display.set_mode((1280,720),pygame.OPENGL|pygame.DOUBLEBUF)
camera=Camera()
camera.aspect_ratio=1280/720
renderer=Renderer(camera,1280,720,theme="backrooms")
try:
    maze,tour=restart_maze(21,21,95,theme="backrooms")
    renderer.set_maze(maze,tour.path[-1],95)
    lamp,_=renderer.lamp_pools[0]
    neighbor=find_neighbors(maze,lamp.cell)[0]
    camera.follow(neighbor,heading(neighbor,lamp.cell))
    peak=(-lamp.phase*lamp.period/math.tau)%lamp.period
    frames=[]
    for name,atmosphere in (("lamps-normal",NEUTRAL),("lamps-dim",replace(NEUTRAL,lamp_time=peak))):
        renderer.render(atmosphere=atmosphere)
        glFinish()
        assert glGetError()==GL_NO_ERROR
        glPixelStorei(GL_PACK_ALIGNMENT,1)
        pixels=glReadPixels(0,0,1280,720,GL_RGB,GL_UNSIGNED_BYTE)
        image=pygame.image.frombytes(pixels,(1280,720),"RGB",True)
        pygame.image.save(image,"artifacts/"+name+".png")
        frames.append(pygame.surfarray.array3d(image).astype(float))
    normal,dim=frames
    difference=np.abs(normal-dim).mean(axis=2)
    assert normal.std()>8 and dim.std()>8
    assert np.count_nonzero(difference>5)>500, "local light did not affect visible geometry"
    assert np.count_nonzero(difference<1)>500, "local dim affected entire frame"
    print("MAZE LOCAL LIGHTS: matched-camera pixel gate passed")
finally:
    renderer.close()
    pygame.quit()
