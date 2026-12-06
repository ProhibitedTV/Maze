"""Native matched-camera comparison of reflected water against the fallback."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame
import numpy as np
from OpenGL.GL import *
from atmosphere import NEUTRAL
from main import restart_maze
from camera import Camera
from renderer import Renderer
from poolrooms import wet_cells
from pathfinding import find_neighbors
from tour import heading

pygame.display.init()
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_COMPATIBILITY)
pygame.display.set_mode((1280,720),pygame.OPENGL|pygame.DOUBLEBUF)
camera=Camera()
camera.aspect_ratio=1280/720
renderer=Renderer(camera,1280,720,theme="poolrooms")
try:
    maze,tour=restart_maze(21,21,95,theme="poolrooms")
    renderer.set_maze(maze,tour.path[-1],95)
    wet=wet_cells(maze)
    dry,water=next((p,q) for q in sorted(wet) for p in find_neighbors(maze,q) if p not in wet)
    camera.follow(dry,heading(dry,water))
    frames=[]
    for name,enabled in (("pool-water-fallback",False),("pool-water-reflected",True)):
        renderer.pool_reflections=enabled
        renderer.render(atmosphere=NEUTRAL)
        glFinish()
        assert glGetError()==GL_NO_ERROR
        assert tuple(glGetIntegerv(GL_VIEWPORT))==(0,0,1280,720)
        assert int(glGetIntegerv(GL_FRAMEBUFFER_BINDING))==0
        glPixelStorei(GL_PACK_ALIGNMENT,1)
        pixels=glReadPixels(0,0,1280,720,GL_RGB,GL_UNSIGNED_BYTE)
        image=pygame.image.frombytes(pixels,(1280,720),"RGB",True)
        pygame.image.save(image,"artifacts/"+name+".png")
        frames.append(pygame.surfarray.array3d(image).astype(float))
    assert renderer.reflection_fbo and not renderer.reflection_failed, "reflection initialization fell back"
    glBindFramebuffer(GL_FRAMEBUFFER,renderer.reflection_fbo)
    w,h=renderer.reflection_size
    pixels=glReadPixels(0,0,w,h,GL_RGB,GL_UNSIGNED_BYTE)
    reflected=pygame.image.frombytes(pixels,(w,h),"RGB",True)
    pygame.image.save(reflected,"artifacts/pool-reflection-buffer.png")
    glBindFramebuffer(GL_FRAMEBUFFER,0)
    assert pygame.surfarray.array3d(reflected).std()>8, "blank reflection buffer"
    a,b=frames
    difference=np.abs(a-b).mean(axis=2)
    assert a.std()>8 and b.std()>8
    assert np.count_nonzero(difference>5)>500, "reflection did not change visible water"
    assert np.count_nonzero(difference<1)>500, "reflection changed entire scene"
    assert glGetError()==GL_NO_ERROR
    print("MAZE REFLECTION: matched-camera pixel gate passed")
finally:
    renderer.close()
    pygame.quit()
