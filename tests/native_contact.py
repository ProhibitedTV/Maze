"""Matched-camera native proof of interior contact occlusion and Classic preservation."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame
import numpy as np
from OpenGL.GL import *
from camera import Camera
from renderer import Renderer
from main import restart_maze
from tower import RISE

pygame.display.init()
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_COMPATIBILITY)
pygame.display.set_mode((1280,720),pygame.OPENGL|pygame.DOUBLEBUF)
camera=Camera()
camera.aspect_ratio=1280/720
renderer=Renderer(camera,1280,720,theme="hotel")
def capture(name,enabled):
    renderer.contact_enabled=enabled
    renderer.render()
    glFinish()
    assert glGetError()==GL_NO_ERROR
    assert bool(glGetBooleanv(GL_DEPTH_WRITEMASK))
    assert glIsEnabled(GL_DEPTH_TEST)
    assert not glIsEnabled(GL_BLEND)
    assert int(glGetIntegerv(GL_CURRENT_PROGRAM))==0
    glPixelStorei(GL_PACK_ALIGNMENT,1)
    pixels=glReadPixels(0,0,1280,720,GL_RGB,GL_UNSIGNED_BYTE)
    image=pygame.image.frombytes(pixels,(1280,720),"RGB",True)
    pygame.image.save(image,"artifacts/contact-"+name+".png")
    return pygame.surfarray.array3d(image).astype(float)
try:
    for theme in ("hotel","tower","classic"):
        renderer.set_theme(theme)
        maze,tour=restart_maze(9,9,95,mode="direct",theme=theme)
        renderer.set_maze(maze,tour.path[-1],95)
        if theme=="tower":
            while not tour.finished and tour.world_position[1]<RISE*.4:
                tour.advance(1/60)
        else:
            tour.advance(.2)
        x,y,z=tour.world_position
        camera.follow((x,z),tour.yaw,y)
        baseline=capture(theme+"-off",False)
        shaded=capture(theme+"-on",True)
        if theme=="classic":
            assert np.array_equal(baseline,shaded),"Classic visual regression"
        else:
            assert renderer.contact.program and not renderer.contact.failed
            delta=(baseline-shaded).mean(axis=2)
            assert baseline.std()>8 and shaded.std()>8
            assert np.count_nonzero(delta>2)>250,"no visible contact shadows"
            assert np.count_nonzero(abs(delta)<1)>1000,"global darkening rather than contact shading"
            assert np.min(delta)>=-1,"contact pass brightened scene"
            print("MAZE CONTACT:",theme,"changed pixels",int(np.count_nonzero(delta>2)))
    print("MAZE CONTACT: matched native pixel gates and Classic preservation passed")
finally:
    renderer.close()
    pygame.quit()
