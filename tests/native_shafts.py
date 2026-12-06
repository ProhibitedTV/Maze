"""Native matched-view checks for fixture scattering and opaque wall occlusion."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame
import numpy as np
from OpenGL.GL import *
from camera import Camera
from renderer import Renderer
from main import restart_maze
from atmosphere import NEUTRAL
from pathfinding import find_neighbors
from tour import heading

pygame.display.init()
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_COMPATIBILITY)
pygame.display.set_mode((1280,720),pygame.OPENGL|pygame.DOUBLEBUF)
camera=Camera()
camera.aspect_ratio=1280/720
renderer=Renderer(camera,1280,720,theme="backrooms",bloom=False,contact_shadows=False)
def capture(name):
    glFinish()
    assert glGetError()==GL_NO_ERROR
    assert glIsEnabled(GL_DEPTH_TEST) and bool(glGetBooleanv(GL_DEPTH_WRITEMASK))
    assert not glIsEnabled(GL_BLEND)
    assert int(glGetIntegerv(GL_CURRENT_PROGRAM))==0
    glPixelStorei(GL_PACK_ALIGNMENT,1)
    pixels=glReadPixels(0,0,1280,720,GL_RGB,GL_UNSIGNED_BYTE)
    image=pygame.image.frombytes(pixels,(1280,720),"RGB",True)
    pygame.image.save(image,"artifacts/shafts-"+name+".png")
    return pygame.surfarray.array3d(image).astype(float)
try:
    maze,tour=restart_maze(21,21,95,theme="backrooms")
    renderer.set_maze(maze,tour.path[-1],95)
    # Observe the entrance fixture from an adjacent open cell, not from inside it.
    target=(1,1)
    neighbor=find_neighbors(maze,target)[0]
    camera.follow(neighbor,heading(neighbor,target))
    renderer.shafts_enabled=False
    renderer.render()
    a=capture("off")
    renderer.shafts_enabled=True
    renderer.render()
    b=capture("on")
    assert renderer.shafts.program and not renderer.shafts.failed
    delta=(b-a).mean(axis=2)
    print("MAZE SHAFTS: changed",int(np.count_nonzero(delta>2)),"unchanged",int(np.count_nonzero(abs(delta)<1)),"peak",float(delta.max()),flush=True)
    assert np.count_nonzero(delta>2)>250,"no visible scattering"
    assert np.count_nonzero(abs(delta)<1)>250,"effect is not localized"
    assert np.min(delta)>=-1
    # Place an opaque surface between the camera and the entire light volume.
    # Near-plane depth must suppress the effect completely.
    glClearDepth(.01)
    glClear(GL_DEPTH_BUFFER_BIT)
    glClearColor(.12,.15,.21,1.)
    glClear(GL_COLOR_BUFFER_BIT)
    a=capture("blocked-off")
    assert renderer.shafts.draw(camera,"backrooms",NEUTRAL,renderer.lamp_pools)
    b=capture("blocked-on")
    assert np.array_equal(a,b),"scattering leaked past opaque depth"
    glClearDepth(1.)
    print("MAZE SHAFTS: localized scattering and opaque-depth clipping passed")
finally:
    renderer.close()
    pygame.quit()
