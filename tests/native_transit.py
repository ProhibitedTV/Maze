"""Capture the actual station from the platform and along the railway."""
import math
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame
import numpy as np
from OpenGL.GL import *
from camera import Camera
from renderer import Renderer
from main import restart_maze
from expedition import Expedition

pygame.display.init()
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_COMPATIBILITY)
pygame.display.set_mode((1280,720),pygame.OPENGL|pygame.DOUBLEBUF)
camera=Camera()
camera.aspect_ratio=1280/720
renderer=Renderer(camera,1280,720,theme="transit")
try:
    maze,tour=restart_maze(21,21,95,theme="transit",mode="direct")
    exp=Expedition();exp.begin(maze,tour,"transit",95)
    renderer.set_maze(maze,tour.path[-1],95,exp.relics)
    captures=[]
    for name,position,yaw in (("platform",(2,2),0.),("railway",(3,1),math.pi/2)):
        camera.follow(position,yaw)
        renderer.render()
        glFinish()
        assert glGetError()==GL_NO_ERROR
        glPixelStorei(GL_PACK_ALIGNMENT,1)
        pixels=glReadPixels(0,0,1280,720,GL_RGB,GL_UNSIGNED_BYTE)
        image=pygame.image.frombytes(pixels,(1280,720),"RGB",True)
        pygame.image.save(image,"artifacts/transit-"+name+".png")
        a=pygame.surfarray.array3d(image).astype(float)
        assert a.std()>8,"blank station view"
        captures.append(a)
    assert np.abs(captures[0]-captures[1]).mean()>2
    tour.advance(100000)
    exp.observe(tour,1)
    assert exp.completed==1
    assert all(z>=1 for x,z in tour.path)
    print("MAZE TRANSIT: native platform and railway captures; navigation completed")
finally:
    renderer.close()
    pygame.quit()
