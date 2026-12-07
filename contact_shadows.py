"""Optional screen-space contact occlusion from the opaque depth buffer."""
from pathlib import Path
from OpenGL.GL import *
from shaders import create_shader_program

ROOT=Path(__file__).resolve().parent
INTERIORS=frozenset(("backrooms","hotel","mall","poolrooms","tower","transit","grandhotel","library"))


class ContactShadows:
    def __init__(self,width,height):
        self.width,self.height=width,height
        self.program=self.depth=0
        self.failed=False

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
            self.program=create_shader_program(ROOT/"shaders/contact.vert",ROOT/"shaders/contact.frag")
            self.depth=glGenTextures(1)
            glBindTexture(GL_TEXTURE_2D,self.depth)
            glTexImage2D(GL_TEXTURE_2D,0,GL_DEPTH_COMPONENT24,self.width,self.height,0,
                         GL_DEPTH_COMPONENT,GL_UNSIGNED_INT,None)
            for param,value in ((GL_TEXTURE_MIN_FILTER,GL_NEAREST),(GL_TEXTURE_MAG_FILTER,GL_NEAREST),
                                (GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE),(GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE),
                                (GL_TEXTURE_COMPARE_MODE,GL_NONE)):
                glTexParameteri(GL_TEXTURE_2D,param,value)
            self.uniforms={name:glGetUniformLocation(self.program,name) for name in
                           ("sceneDepth","projectionScale","pixelSize","nearPlane","farPlane")}
            return True
        except Exception:
            self.failed=True
            self.close()
            print("MAZE CONTACT: unavailable; preserving original lighting",flush=True)
            return False
        finally:
            glBindTexture(GL_TEXTURE_2D,0)

    def draw(self,camera):
        if not self.initialize():
            return False
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D,self.depth)
        # GPU-only copy: no CPU readback and no additional geometry render.
        glCopyTexSubImage2D(GL_TEXTURE_2D,0,0,0,0,0,self.width,self.height)
        glUseProgram(self.program)
        u=self.uniforms
        projection=camera.get_projection_matrix()
        glUniform1i(u["sceneDepth"],0)
        glUniform2f(u["projectionScale"],projection[0,0],projection[1,1])
        glUniform2f(u["pixelSize"],1/self.width,1/self.height)
        glUniform1f(u["nearPlane"],camera.near_plane)
        glUniform1f(u["farPlane"],camera.far_plane)
        glDisable(GL_DEPTH_TEST)
        glDepthMask(GL_FALSE)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA)
        try:
            glBegin(GL_QUADS)
            for x,y in ((-1,-1),(1,-1),(1,1),(-1,1)):
                glVertex2f(x,y)
            glEnd()
        finally:
            glDisable(GL_BLEND)
            glDepthMask(GL_TRUE)
            glEnable(GL_DEPTH_TEST)
            glUseProgram(0)
            glBindTexture(GL_TEXTURE_2D,0)
        return True
