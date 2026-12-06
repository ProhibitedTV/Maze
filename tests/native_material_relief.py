"""Matched native images prove visible relief and unchanged Classic rendering."""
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

def capture(theme,enabled):
    camera=Camera()
    camera.aspect_ratio=1280/720
    renderer=Renderer(camera,1280,720,theme=theme,material_relief=enabled,
                      pool_reflections=False,pool_caustics=False,contact_shadows=False,
                      bloom=False,light_shafts=False,mall_reflections=False)
    try:
        maze,tour=restart_maze(21,21,95,theme=theme)
        renderer.set_maze(maze,tour.path[-1],95)
        camera.follow(tour.position,tour.yaw)
        renderer.render()
        glFinish()
        assert glGetError()==GL_NO_ERROR
        glPixelStorei(GL_PACK_ALIGNMENT,1)
        pixels=glReadPixels(0,0,1280,720,GL_RGB,GL_UNSIGNED_BYTE)
        image=pygame.image.frombytes(pixels,(1280,720),"RGB",True)
        pygame.image.save(image,"artifacts/relief-"+theme+("-on" if enabled else "-off")+".png")
        return pygame.surfarray.array3d(image).astype(float)
    finally:
        renderer.close()

try:
    for theme in ("poolrooms","hotel","classic"):
        a=capture(theme,False)
        b=capture(theme,True)
        delta=np.abs(a-b).mean(axis=2)
        assert a.std()>8 and b.std()>8
        if theme=="classic":
            assert np.array_equal(a,b)
        else:
            assert np.count_nonzero(delta>1)>250,theme+" relief not visible"
            assert delta.mean()<12.,theme+" excessive shading"
        print("MAZE RELIEF:",theme,"changed",int(np.count_nonzero(delta>1)),flush=True)
finally:
    pygame.quit()
