"""Render all three stages of an actual continuous tower tour."""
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
from expedition import Expedition

pygame.display.init()
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_COMPATIBILITY)
pygame.display.set_mode((1280,720),pygame.OPENGL|pygame.DOUBLEBUF)
camera=Camera()
camera.aspect_ratio=1280/720
renderer=Renderer(camera,1280,720,theme="grandhotel")
try:
    maze,tour=restart_maze(9,9,95,mode="direct",theme="grandhotel")
    exp=Expedition()
    exp.begin(maze,tour,"grandhotel",95)
    renderer.set_maze(maze,tour.path[-1],95,exp.relics)
    captures={}
    for _ in range(20000):
        x,y,z=tour.world_position
        floor=tour.layout.floor(tour.path[tour.index])
        name="lower" if floor==0 else "upper" if floor==1 else "stairs" if RISE*.35<y<RISE*.65 else None
        if name and name not in captures:
            camera.follow((x,z),tour.yaw,y)
            renderer.render()
            glFinish()
            assert glGetError()==GL_NO_ERROR
            glPixelStorei(GL_PACK_ALIGNMENT,1)
            pixels=glReadPixels(0,0,1280,720,GL_RGB,GL_UNSIGNED_BYTE)
            image=pygame.image.frombytes(pixels,(1280,720),"RGB",True)
            pygame.image.save(image,"artifacts/grandhotel-"+name+".png")
            captures[name]=pygame.surfarray.array3d(image).astype(float)
            assert captures[name].std()>8, "blank Grand Hotel capture"
        if tour.finished:
            break
        tour.advance(1/60)
        exp.observe(tour,1/60)
    assert tour.finished and exp.completed==1
    assert set(captures)=={"lower","stairs","upper"}
    assert np.mean(np.abs(captures["stairs"]-captures["lower"]))>1
    assert np.mean(np.abs(captures["stairs"]-captures["upper"]))>1
    print("MAZE GRAND HOTEL: continuous lower-to-upper tour and three native captures passed")
finally:
    renderer.close()
    pygame.quit()
