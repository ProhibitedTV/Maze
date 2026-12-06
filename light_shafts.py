"""Depth-clipped approximate volumetric scattering, no new scene render."""
from pathlib import Path
import numpy as np
from OpenGL.GL import *
from shaders import create_shader_program
from shaft_layout import PROFILES,fixture_cells,nearby_beams,viewer_weight

ROOT=Path(__file__).resolve().parent

class LightShafts:
    def __init__(self,width,height):
        self.width,self.height=width,height
        self.program=self.depth=0
        self.failed=False
        self.fixtures=frozenset()

    def set_maze(self,maze,theme,seed):
        self.fixtures=fixture_cells(maze,theme,seed)

    def close(self):
        if self.program:
            glDeleteProgram(self.program)
        if self.depth:
            glDeleteTextures([self.depth])
        self.program=self.depth=0

    def initialize(self):
        if self.failed:
            return False
        if self.program:
            return True
        try:
            self.program=create_shader_program(ROOT/"shaders/shafts.vert",ROOT/"shaders/shafts.frag")
            self.depth=glGenTextures(1)
            glBindTexture(GL_TEXTURE_2D,self.depth)
            glTexImage2D(GL_TEXTURE_2D,0,GL_DEPTH_COMPONENT24,self.width,self.height,0,
                         GL_DEPTH_COMPONENT,GL_UNSIGNED_INT,None)
            for p,v in ((GL_TEXTURE_MIN_FILTER,GL_NEAREST),(GL_TEXTURE_MAG_FILTER,GL_NEAREST),
                        (GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE),(GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE),
                        (GL_TEXTURE_COMPARE_MODE,GL_NONE)):
                glTexParameteri(GL_TEXTURE_2D,p,v)
            self.u={n:glGetUniformLocation(self.program,n) for n in
                    ("sceneDepth","projectionScale","eye","forward","right","nearPlane","farPlane",
                     "lamps[0]","count","tint","fogFactor")}
            return True
        except Exception:
            self.failed=True
            self.close()
            print("MAZE SHAFTS: unavailable; preserving original atmosphere",flush=True)
            return False
        finally:
            glBindTexture(GL_TEXTURE_2D,0)

    def draw(self,camera,theme,atmosphere,lamp_pools):
        if theme not in PROFILES:
            return False
        cells=tuple(p for p in nearby_beams(self.fixtures,camera.position) if viewer_weight(p,camera.position)>0)
        if not cells or not self.initialize():
            return False
        height,tint,strength=PROFILES[theme]
        dim={lamp.cell:lamp.dim(atmosphere.lamp_time) for lamp,_ in lamp_pools} if theme=="backrooms" and atmosphere.lamp_time is not None else {}
        lamps=np.array([(x,height,z,strength*viewer_weight((x,z),camera.position)*(1-.82*dim.get((x,z),0.))) for x,z in cells],dtype=np.float32)
        view=camera.get_view_matrix()
        proj=camera.get_projection_matrix()
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D,self.depth)
        glCopyTexSubImage2D(GL_TEXTURE_2D,0,0,0,0,0,self.width,self.height)
        glUseProgram(self.program)
        u=self.u
        glUniform1i(u["sceneDepth"],0)
        glUniform2f(u["projectionScale"],proj[0,0],proj[1,1])
        glUniform3f(u["eye"],*camera.position)
        glUniform3f(u["forward"],*(-view[2,:3]))
        glUniform3f(u["right"],*view[0,:3])
        glUniform1f(u["nearPlane"],camera.near_plane)
        glUniform1f(u["farPlane"],camera.far_plane)
        glUniform4fv(u["lamps[0]"],len(cells),lamps)
        glUniform1i(u["count"],len(cells))
        glUniform3f(u["tint"],*tint)
        glUniform1f(u["fogFactor"],min(1.4,atmosphere.fog_density/.065))
        glDisable(GL_DEPTH_TEST)
        glDepthMask(GL_FALSE)
        glEnable(GL_BLEND)
        glBlendFunc(GL_ONE,GL_ONE)
        try:
            glBegin(GL_QUADS)
            for x,y in ((-1,-1),(1,-1),(1,1),(-1,1)):
                glVertex2f(x,y)
            glEnd()
        finally:
            glDisable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA)
            glDepthMask(GL_TRUE)
            glEnable(GL_DEPTH_TEST)
            glUseProgram(0)
            glBindTexture(GL_TEXTURE_2D,0)
        return True
