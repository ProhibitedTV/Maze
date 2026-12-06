"""Matched-camera native test of the actual rare threshold presentation."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame
import numpy as np
from OpenGL.GL import *
from camera import Camera
from renderer import Renderer
from main import restart_maze
from encounters import plan_encounter,ThresholdApparition

pygame.display.init()
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_COMPATIBILITY)
pygame.display.set_mode((1280,720),pygame.OPENGL|pygame.DOUBLEBUF)
camera=Camera()
camera.aspect_ratio=1280/720
renderer=Renderer(camera,1280,720,theme="backrooms",bloom=False,contact_shadows=False,light_shafts=False)
def capture(name,pose=None):
    renderer.render(encounter=pose,threshold=True)
    glFinish()
    assert glGetError()==GL_NO_ERROR
    assert glIsEnabled(GL_DEPTH_TEST) and bool(glGetBooleanv(GL_DEPTH_WRITEMASK))
    assert not glIsEnabled(GL_BLEND)
    glPixelStorei(GL_PACK_ALIGNMENT,1)
    pixels=glReadPixels(0,0,1280,720,GL_RGB,GL_UNSIGNED_BYTE)
    image=pygame.image.frombytes(pixels,(1280,720),"RGB",True)
    pygame.image.save(image,"artifacts/threshold-"+name+".png")
    return pygame.surfarray.array3d(image).astype(float)
try:
    for seed in range(1000):
        maze,tour=restart_maze(21,21,seed,"direct","backrooms")
        plan=plan_encounter(tour,seed,"backrooms")
        if isinstance(plan,ThresholdApparition):
            break
    else:
        raise AssertionError("no threshold seed")
    renderer.set_maze(maze,tour.path[-1],seed)
    pose=None
    while not tour.finished:
        tour.advance(1/60)
        pose=plan.pose(tour)
        if pose and pose[2]>=.8:
            break
    assert pose and pose[2]>=.8
    camera.follow(tour.position,tour.yaw)
    a=capture("off")
    b=capture("on",pose)
    delta=np.abs(a-b).mean(axis=2)
    assert np.count_nonzero(delta>5)>1000,"apparition not visible"
    assert np.count_nonzero(delta<1)>1000,"effect not localized"
    assert np.array_equal(a,capture("restored"))
    print("MAZE THRESHOLD: actual-route apparition and restored scene passed")
finally:
    renderer.close()
    pygame.quit()
