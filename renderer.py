"""Compatibility-profile renderer: static exposed wall faces and rotating sky."""
import ctypes
from pathlib import Path
import pygame
import numpy as np
from OpenGL.GL import *
from shaders import create_shader_program

ROOT = Path(__file__).resolve().parent

# Material palettes preserve original textures; twilight adds depth fog and cool masonry.
THEMES = {
    'classic': {'floor': ((.23,.24,.25),(.30,.31,.32)), 'wall': (1.,1.,1.), 'fog': None, 'sky': 1.0},
    'twilight': {'floor': ((.12,.16,.19),(.17,.21,.24)), 'wall': (.71,.79,.93), 'fog': (.16,.20,.28), 'sky': .63},
}


def load_texture(path, repeat=True):
    image = pygame.image.load(str(path))
    texture = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D,texture)
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR_MIPMAP_LINEAR)
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_REPEAT if repeat else GL_CLAMP_TO_EDGE)
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,*image.get_size(),0,GL_RGBA,GL_UNSIGNED_BYTE,
                 pygame.image.tostring(image,"RGBA",True))
    glGenerateMipmap(GL_TEXTURE_2D)
    return texture


class Renderer:
    def __init__(self,camera,width,height,theme='classic'):
        self.camera = camera
        self.theme = THEMES[theme]
        glViewport(0,0,width,height)
        glEnable(GL_DEPTH_TEST)
        glClearColor(0.12,0.15,0.21,1)
        self.wall_texture = load_texture(ROOT/"textures/bricks.png")
        self.skybox_texture = load_texture(ROOT/"textures/skybox.png",False)
        self.program = create_shader_program(ROOT/"shaders/skybox.vert",ROOT/"shaders/skybox.frag")
        # Six complete cube faces; winding isn't used because culling is off.
        corners = [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                   (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
        faces = [(0,1,2,3),(4,7,6,5),(0,4,5,1),(3,2,6,7),(0,3,7,4),(1,5,6,2)]
        vertices = np.array([corners[f[i]] for f in faces for i in (0,1,2,0,2,3)],dtype=np.float32)
        self.vao = glGenVertexArrays(1)
        self.vbo = glGenBuffers(1)
        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER,self.vbo)
        glBufferData(GL_ARRAY_BUFFER,vertices.nbytes,vertices,GL_STATIC_DRAW)
        glVertexAttribPointer(0,3,GL_FLOAT,GL_FALSE,0,ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)
        glBindVertexArray(0)
        glBindBuffer(GL_ARRAY_BUFFER,0)
        self.display_list = glGenLists(1)

    def sky(self):
        glUseProgram(self.program)
        glDepthMask(GL_FALSE)
        glDepthFunc(GL_LEQUAL)
        glUniformMatrix4fv(glGetUniformLocation(self.program,"projection"),1,GL_FALSE,
                           self.camera.get_projection_matrix().flatten("F"))
        glUniformMatrix4fv(glGetUniformLocation(self.program,"view"),1,GL_FALSE,
                           self.camera.get_view_matrix_without_translation().flatten("F"))
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D,self.skybox_texture)
        glUniform1i(glGetUniformLocation(self.program,"equirectangularMap"),0)
        glUniform1f(glGetUniformLocation(self.program,"brightness"),self.theme["sky"])
        glBindVertexArray(self.vao)
        glDrawArrays(GL_TRIANGLES,0,36)
        glBindVertexArray(0)
        glDepthFunc(GL_LESS)
        glDepthMask(GL_TRUE)
        glUseProgram(0)

    def set_maze(self,maze,end):
        # Rebuild only on maze changes. Grid and camera use identical cell centers.
        height,width=len(maze),len(maze[0])
        glNewList(self.display_list,GL_COMPILE)
        glDisable(GL_TEXTURE_2D)
        glBegin(GL_QUADS)
        for z,row in enumerate(maze):
            for x,cell in enumerate(row):
                if cell:
                    continue
                if (x,z)==end:
                    glColor3f(0.84,0.58,0.18)
                elif (x+z)%2:
                    glColor3f(*self.theme['floor'][0])
                else:
                    glColor3f(*self.theme['floor'][1])
                for dx,dz in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5)):
                    glVertex3f(x+dx,0,z+dz)
        glEnd()
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D,self.wall_texture)
        glBegin(GL_QUADS)
        for z,row in enumerate(maze):
            for x,cell in enumerate(row):
                if not cell:
                    continue
                # Emit only corridor-facing vertical surfaces, with gentle directional shading.
                for dx,dz,corners,shade in (
                    (0,-1,((-0.5,-0.5),(0.5,-0.5)),0.82),
                    (0,1,((0.5,0.5),(-0.5,0.5)),0.82),
                    (-1,0,((-0.5,0.5),(-0.5,-0.5)),0.65),
                    (1,0,((0.5,-0.5),(0.5,0.5)),0.65)):
                    nx,nz=x+dx,z+dz
                    if not (0<=nx<width and 0<=nz<height and maze[nz][nx]==0):
                        continue
                    glColor3f(*(shade*c for c in self.theme['wall']))
                    for i,y,u,v in ((0,0,0,0),(1,0,1,0),(1,1.4,1,1),(0,1.4,0,1)):
                        ox,oz=corners[i]
                        glTexCoord2f(u,v)
                        glVertex3f(x+ox,y,z+oz)
        glEnd()
        glDisable(GL_TEXTURE_2D)
        glColor3f(1,1,1)
        glEndList()

    def render(self):
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT)
        self.sky()
        glMatrixMode(GL_PROJECTION)
        glLoadMatrixf(self.camera.get_projection_matrix().flatten("F"))
        glMatrixMode(GL_MODELVIEW)
        glLoadMatrixf(self.camera.get_view_matrix().flatten("F"))
        if self.theme['fog'] is not None:
            glFogfv(GL_FOG_COLOR,(*self.theme['fog'],1.0))
            glFogi(GL_FOG_MODE,GL_EXP2)
            glFogf(GL_FOG_DENSITY,0.065)
            glEnable(GL_FOG)
        glCallList(self.display_list)
        glDisable(GL_FOG)

    def close(self):
        glDeleteLists(self.display_list,1)
        glDeleteBuffers(1,[self.vbo])
        glDeleteVertexArrays(1,[self.vao])
        glDeleteProgram(self.program)
        glDeleteTextures([self.wall_texture,self.skybox_texture])
