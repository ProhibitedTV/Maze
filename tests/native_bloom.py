"""Native matched-view bloom and fade verification with a real scene and a synthetic bright patch."""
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
renderer=Renderer(camera,1280,720,theme="backrooms")
def read(name):
    glFinish()
    assert glGetError()==GL_NO_ERROR
    assert tuple(glGetIntegerv(GL_VIEWPORT))==(0,0,1280,720)
    assert int(glGetIntegerv(GL_FRAMEBUFFER_BINDING))==0
    assert int(glGetIntegerv(GL_CURRENT_PROGRAM))==0
    assert glIsEnabled(GL_DEPTH_TEST) and bool(glGetBooleanv(GL_DEPTH_WRITEMASK))
    assert not glIsEnabled(GL_BLEND)
    glPixelStorei(GL_PACK_ALIGNMENT,1)
    pixels=glReadPixels(0,0,1280,720,GL_RGB,GL_UNSIGNED_BYTE)
    image=pygame.image.frombytes(pixels,(1280,720),"RGB",True)
    pygame.image.save(image,"artifacts/bloom-"+name+".png")
    return pygame.surfarray.array3d(image).astype(float)
try:
    # A controlled bright patch proves glow extends beyond its geometric edge,
    # while distant pixels remain untouched.
    glClearColor(.1,.1,.1,1.)
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT)
    glEnable(GL_SCISSOR_TEST)
    glScissor(600,320,80,80)
    glClearColor(.99,.99,.99,1.)
    glClear(GL_COLOR_BUFFER_BIT)
    glDisable(GL_SCISSOR_TEST)
    a=read("patch-off")
    assert renderer.bloom.draw("backrooms")
    c=read("patch-on")
    delta=(c-a).mean(axis=2)
    assert np.count_nonzero(delta[580:600,320:400]>1)>100
    assert np.max(abs(delta[:500,:]))<=1
    assert np.min(delta)>=-1
    glClearColor(.12,.15,.21,1.)
    maze,tour=restart_maze(21,21,95,theme="backrooms")
    renderer.set_maze(maze,tour.path[-1],95)
    camera.follow(tour.position,tour.yaw)
    renderer.bloom_enabled=False
    renderer.render()
    a=read("backrooms-off")
    renderer.bloom_enabled=True
    renderer.render()
    c=read("backrooms-on")
    assert a.std()>8 and c.std()>8
    assert renderer.bloom.program and not renderer.bloom.failed
    renderer.render(fade=1.)
    assert read("fade").max()==0
    renderer.set_theme("classic")
    maze,tour=restart_maze(9,9,95,theme="classic")
    renderer.set_maze(maze,tour.path[-1],95)
    camera.follow(tour.position,tour.yaw)
    renderer.bloom_enabled=False
    renderer.render()
    a=read("classic-off")
    renderer.bloom_enabled=True
    renderer.render()
    c=read("classic-on")
    assert np.array_equal(a,c)
    print("MAZE BLOOM: native halo, distant pixel preservation, fade and Classic gates passed")
finally:
    renderer.close()
    pygame.quit()
