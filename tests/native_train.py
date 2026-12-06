"""Native matched-camera train geometry, movement and exact disabled fallback."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dataclasses import replace
import pygame
import numpy as np
from OpenGL.GL import *
from camera import Camera
from renderer import Renderer
from main import restart_maze
from atmosphere import NEUTRAL
from transit_train import train_positions,CAR_LENGTH

pygame.display.init()
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_COMPATIBILITY)
pygame.display.set_mode((1280,720),pygame.OPENGL|pygame.DOUBLEBUF)
camera=Camera()
camera.aspect_ratio=1280/720
renderer=Renderer(camera,1280,720,theme="transit",contact_shadows=False,bloom=False)
def capture(name,t):
    renderer.render(atmosphere=replace(NEUTRAL,transit_time=t))
    glFinish()
    assert glGetError()==GL_NO_ERROR
    assert not glIsEnabled(GL_CLIP_PLANE0) and not glIsEnabled(GL_CLIP_PLANE1)
    glPixelStorei(GL_PACK_ALIGNMENT,1)
    pixels=glReadPixels(0,0,1280,720,GL_RGB,GL_UNSIGNED_BYTE)
    image=pygame.image.frombytes(pixels,(1280,720),"RGB",True)
    pygame.image.save(image,"artifacts/train-"+name+".png")
    return pygame.surfarray.array3d(image).astype(float)
try:
    maze,tour=restart_maze(21,21,95,theme="transit")
    renderer.set_maze(maze,tour.path[-1],95)
    camera.follow((10,2),0.)
    t=next(i/30 for i in range(1000) if any(abs(x-10)<.10 for x in train_positions(21,95,i/30)))
    a=capture("empty",0.)
    b=capture("passing",t)
    c=capture("moving",t+.45)
    delta=np.abs(b-a).mean(axis=2)
    assert np.count_nonzero(delta>5)>1000, "train not visible"
    assert np.count_nonzero(delta<1)>1000, "scene changed outside train"
    assert np.count_nonzero(np.abs(c-b).mean(axis=2)>5)>1000,"train did not move"
    renderer.transit_trains=False
    assert np.array_equal(a,capture("disabled",t))
    renderer.transit_trains=True
    assert np.array_equal(a,capture("departed",119.))
    print("MAZE TRAIN: visible moving car geometry and empty-scene restoration passed")
finally:
    renderer.close()
    pygame.quit()
