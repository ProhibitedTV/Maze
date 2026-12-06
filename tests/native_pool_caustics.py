"""Matched-camera caustic evidence independent of the reflection shader."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dataclasses import replace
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
renderer=Renderer(camera,1280,720,theme="poolrooms",pool_reflections=False)
try:
    maze,tour=restart_maze(21,21,95,theme="poolrooms")
    renderer.set_maze(maze,tour.path[-1],95)
    wet=wet_cells(maze)
    dry,water=next((p,q) for q in sorted(wet) for p in find_neighbors(maze,q) if p not in wet)
    camera.follow(dry,heading(dry,water))
    contributions=[]
    for index,phase in enumerate((0.,.23)):
        frames=[]
        for enabled in (False,True):
            renderer.pool_caustics=enabled
            renderer.render(atmosphere=replace(NEUTRAL,water_offset=phase))
            glFinish()
            assert glGetError()==GL_NO_ERROR
            assert int(glGetIntegerv(GL_DEPTH_FUNC))==GL_LESS
            assert bool(glGetBooleanv(GL_DEPTH_WRITEMASK))
            glPixelStorei(GL_PACK_ALIGNMENT,1)
            pixels=glReadPixels(0,0,1280,720,GL_RGB,GL_UNSIGNED_BYTE)
            image=pygame.image.frombytes(pixels,(1280,720),"RGB",True)
            pygame.image.save(image,f"artifacts/pool-caustics-{index}-{int(enabled)}.png")
            frames.append(pygame.surfarray.array3d(image).astype(float))
        assert renderer.caustic_program and not renderer.caustic_failed
        contribution=frames[1]-frames[0]
        delta=np.abs(contribution).mean(axis=2)
        assert np.count_nonzero(delta>2)>250, "no visible underwater light"
        assert np.count_nonzero(delta<1)>500, "effect was not localized"
        assert np.max(delta[:,:300])<=1, "above-water surfaces changed"
        contributions.append(contribution)
    assert np.count_nonzero(np.abs(contributions[0]-contributions[1]).mean(axis=2)>2)>250, "caustic pattern did not animate"
    print("MAZE CAUSTICS: localized animated pixel gate passed")
finally:
    renderer.close()
    pygame.quit()
