"""Bounded LDR highlight bloom, independent of scene geometry and simulation."""
from pathlib import Path
from OpenGL.GL import *
from shaders import create_shader_program

ROOT=Path(__file__).resolve().parent
STRENGTH={"backrooms":.19,"hotel":.16,"mall":.14,"poolrooms":.15,"tower":.17,"observatory":.12,"transit":.16,"grandhotel":.16,"library":.16}


class InteriorBloom:
    def __init__(self,width,height):
        self.width,self.height=width,height
        self.small=(max(1,width//4),max(1,height//4))
        self.program=0
        self.textures=[]
        self.fbos=[]
        self.failed=False

    def close(self):
        if self.program:
            glDeleteProgram(self.program)
        if self.textures:
            glDeleteTextures(self.textures)
        if self.fbos:
            glDeleteFramebuffers(len(self.fbos),self.fbos)
        self.program=0
        self.textures=[]
        self.fbos=[]

    def initialize(self):
        if self.failed:
            return False
        if self.program:
            return True
        try:
            self.program=create_shader_program(ROOT/"shaders/bloom.vert",ROOT/"shaders/bloom.frag")
            self.uniforms={n:glGetUniformLocation(self.program,n) for n in ("image","stepUV","stage","strength")}
            for w,h in ((self.width,self.height),self.small,self.small):
                tex=glGenTextures(1)
                self.textures.append(tex)
                glBindTexture(GL_TEXTURE_2D,tex)
                glTexImage2D(GL_TEXTURE_2D,0,GL_RGB8,w,h,0,GL_RGB,GL_UNSIGNED_BYTE,None)
                for name,val in ((GL_TEXTURE_MIN_FILTER,GL_LINEAR),(GL_TEXTURE_MAG_FILTER,GL_LINEAR),
                                 (GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE),(GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE)):
                    glTexParameteri(GL_TEXTURE_2D,name,val)
            for tex in self.textures[1:]:
                fbo=glGenFramebuffers(1)
                self.fbos.append(fbo)
                glBindFramebuffer(GL_FRAMEBUFFER,fbo)
                glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,tex,0)
                if glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE:
                    raise RuntimeError("bloom framebuffer incomplete")
            return True
        except Exception:
            self.failed=True
            self.close()
            print("MAZE BLOOM: unavailable; using original scene",flush=True)
            return False
        finally:
            glBindFramebuffer(GL_FRAMEBUFFER,0)
            glBindTexture(GL_TEXTURE_2D,0)

    @staticmethod
    def quad():
        glBegin(GL_QUADS)
        for x,y in ((-1,-1),(1,-1),(1,1),(-1,1)):
            glVertex2f(x,y)
        glEnd()

    def draw(self,theme):
        strength=STRENGTH.get(theme)
        if strength is None or not self.initialize():
            return False
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D,self.textures[0])
        glCopyTexSubImage2D(GL_TEXTURE_2D,0,0,0,0,0,self.width,self.height)
        glUseProgram(self.program)
        u=self.uniforms
        glUniform1i(u["image"],0)
        glUniform1f(u["strength"],strength)
        glDisable(GL_DEPTH_TEST)
        glDepthMask(GL_FALSE)
        glDisable(GL_BLEND)
        try:
            w,h=self.small
            glViewport(0,0,w,h)
            for target,source,stage,dx,dy in (
                    (0,0,0,1/self.width,1/self.height),
                    (1,1,1,1/w,0.),
                    (0,2,1,0.,1/h)):
                glBindFramebuffer(GL_FRAMEBUFFER,self.fbos[target])
                glBindTexture(GL_TEXTURE_2D,self.textures[source])
                glUniform1i(u["stage"],stage)
                glUniform2f(u["stepUV"],dx,dy)
                self.quad()
            glBindFramebuffer(GL_FRAMEBUFFER,0)
            glViewport(0,0,self.width,self.height)
            glBindTexture(GL_TEXTURE_2D,self.textures[1])
            glUniform1i(u["stage"],2)
            glEnable(GL_BLEND)
            glBlendFunc(GL_ONE,GL_ONE)
            self.quad()
        finally:
            glBindFramebuffer(GL_FRAMEBUFFER,0)
            glViewport(0,0,self.width,self.height)
            glDisable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA)
            glDepthMask(GL_TRUE)
            glEnable(GL_DEPTH_TEST)
            glUseProgram(0)
            glBindTexture(GL_TEXTURE_2D,0)
        return True
