"""Capture actual swamp tour viewpoints and check native GL state."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame
import numpy as np
from OpenGL.GL import *
from camera import Camera
from renderer import Renderer
from main import restart_maze
from atmosphere import Atmosphere

pygame.display.init()
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_COMPATIBILITY)
pygame.display.set_mode((1280,720),pygame.OPENGL|pygame.DOUBLEBUF)
camera=Camera()
camera.aspect_ratio=1280/720
renderer=Renderer(camera,1280,720,theme="swamp")
def capture(name,tour,tilt=0.):
    camera.follow(tour.position,tour.yaw)
    camera.look_at[1]+=tilt
    renderer.render(atmosphere=Atmosphere("swamp",95).sample())
    glFinish()
    assert glGetError()==GL_NO_ERROR
    assert glIsEnabled(GL_DEPTH_TEST) and bool(glGetBooleanv(GL_DEPTH_WRITEMASK))
    assert not glIsEnabled(GL_BLEND)
    assert int(glGetIntegerv(GL_CURRENT_PROGRAM))==0
    glPixelStorei(GL_PACK_ALIGNMENT,1)
    pixels=glReadPixels(0,0,1280,720,GL_RGB,GL_UNSIGNED_BYTE)
    img=pygame.image.frombytes(pixels,(1280,720),"RGB",True)
    pygame.image.save(img,"artifacts/swamp-"+name+".png")
    a=pygame.surfarray.array3d(img).astype(float)
    assert a.std()>8,"blank swamp capture"
    return a
try:
    maze,tour=restart_maze(21,21,95,"direct","swamp")
    renderer.set_maze(maze,tour.path[-1],95)
    a=capture("entrance",tour)
    b=capture("water",tour,-.45)
    assert np.abs(a-b).mean()>3.
    assert renderer.reflection_fbo and not renderer.reflection_failed
    renderer.pool_reflections=False
    fallback=capture("fallback",tour,-.45)
    assert np.count_nonzero(np.abs(b-fallback).mean(axis=2)>2)>250
    renderer.pool_reflections=True
    restored=capture("restored",tour,-.45)
    assert np.array_equal(b,restored)
    assert not glIsEnabled(GL_CLIP_PLANE0)
    for _ in range(900):
        tour.advance(1/60)
    c=capture("trail",tour)
    assert np.abs(a-c).mean()>3.
    assert set(renderer.swamp_textures)=={"wood","bark","ripple"}
    assert "swamp" in renderer.environment_skies
    print("MAZE SWAMP: native entrance, reflection, fallback restoration and trail captures passed")
finally:
    renderer.close()
    pygame.quit()
