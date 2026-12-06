"""Matched native world captures; original Classic path remains exact."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame
import numpy as np
from OpenGL.GL import *
from camera import Camera
from renderer import Renderer
from main import restart_maze
from environment_skies import SKIES

pygame.display.init()
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_COMPATIBILITY)
pygame.display.set_mode((1280,720),pygame.OPENGL|pygame.DOUBLEBUF)
camera=Camera()
camera.aspect_ratio=1280/720
renderer=Renderer(camera,1280,720,environment_detail=True,pool_reflections=False,
                  pool_caustics=False,contact_shadows=False,bloom=False,
                  light_shafts=False,mall_reflections=False)
def capture(theme,maze,tour,enabled):
    renderer.environment_detail=enabled
    renderer.set_theme(theme)
    renderer.set_maze(maze,tour.path[-1],95)
    camera.follow(tour.position,tour.yaw)
    if theme in SKIES:
        camera.look_at[1]+=1.0
    renderer.render()
    glFinish()
    assert glGetError()==GL_NO_ERROR
    assert int(glGetIntegerv(GL_CURRENT_PROGRAM))==0
    assert glIsEnabled(GL_DEPTH_TEST) and bool(glGetBooleanv(GL_DEPTH_WRITEMASK))
    glPixelStorei(GL_PACK_ALIGNMENT,1)
    pixels=glReadPixels(0,0,1280,720,GL_RGB,GL_UNSIGNED_BYTE)
    img=pygame.image.frombytes(pixels,(1280,720),"RGB",True)
    pygame.image.save(img,"artifacts/environment-"+theme+("-on" if enabled else "-off")+".png")
    return pygame.surfarray.array3d(img).astype(float)
try:
    for theme in (*SKIES,"backrooms","hotel","mall","poolrooms","transit","classic"):
        maze,tour=restart_maze(21,21,95,theme=theme)
        a=capture(theme,maze,tour,False)
        b=capture(theme,maze,tour,True)
        delta=np.abs(a-b).mean(axis=2)
        if theme=="classic":
            assert np.array_equal(a,b),"Classic changed"
        else:
            assert np.count_nonzero(delta>2)>250,theme+" no visible improvement"
            assert b.std()>8,theme+" blank"
        print("MAZE ENVIRONMENT:",theme,"changed",int(np.count_nonzero(delta>2)),flush=True)
    assert set(renderer.environment_skies)==set(SKIES)
    print("MAZE ENVIRONMENT: native distinct skies and interior variations passed")
finally:
    renderer.close()
    pygame.quit()
