"""Native matched-view floor reflection proof and surface mask check."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame
import numpy as np
from OpenGL.GL import *
from camera import Camera
from renderer import Renderer
from main import restart_maze

pygame.display.init()
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_COMPATIBILITY)
pygame.display.set_mode((1280,720),pygame.OPENGL|pygame.DOUBLEBUF)
camera=Camera()
camera.aspect_ratio=1280/720
renderer=Renderer(camera,1280,720,theme="mall",contact_shadows=False,bloom=False,light_shafts=False)
def capture(name,enabled):
    renderer.mall_reflections=enabled
    renderer.render()
    glFinish()
    assert glGetError()==GL_NO_ERROR
    assert int(glGetIntegerv(GL_FRAMEBUFFER_BINDING))==0
    assert tuple(glGetIntegerv(GL_VIEWPORT))==(0,0,1280,720)
    assert int(glGetIntegerv(GL_DEPTH_FUNC))==GL_LESS
    assert bool(glGetBooleanv(GL_DEPTH_WRITEMASK))
    assert not glIsEnabled(GL_BLEND)
    assert not glIsEnabled(GL_CLIP_PLANE0)
    glPixelStorei(GL_PACK_ALIGNMENT,1)
    pixels=glReadPixels(0,0,1280,720,GL_RGB,GL_UNSIGNED_BYTE)
    image=pygame.image.frombytes(pixels,(1280,720),"RGB",True)
    pygame.image.save(image,"artifacts/mall-reflection-"+name+".png")
    return pygame.surfarray.array3d(image).astype(float)
try:
    maze,tour=restart_maze(21,21,95,theme="mall")
    renderer.set_maze(maze,tour.path[-1],95)
    camera.follow(tour.position,tour.yaw)
    a=capture("matte",False)
    b=capture("polished",True)
    assert renderer.mall_program and not renderer.mall_reflection_failed
    delta=np.abs(a-b).mean(axis=2)
    assert a.std()>8 and b.std()>8
    assert np.count_nonzero(delta>2)>500,"floor reflection missing"
    assert np.count_nonzero(delta<1)>1000
    # A level camera looking across the floor cannot see floor above its horizon.
    assert np.max(delta[:,:360])<=1,"reflection leaked above horizon"
    assert np.array_equal(a,capture("restored",False))
    print("MAZE MALL REFLECTION: matched floor-only pixel gates passed")
finally:
    renderer.close()
    pygame.quit()
