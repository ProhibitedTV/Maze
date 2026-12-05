"""Compile shaders with actionable failures and resource cleanup."""
from pathlib import Path
from OpenGL.GL import *


def compile_shader(source,shader_type):
    shader=glCreateShader(shader_type)
    try:
        glShaderSource(shader,source)
        glCompileShader(shader)
        if not glGetShaderiv(shader,GL_COMPILE_STATUS):
            raise RuntimeError(f"Shader compilation failed: {glGetShaderInfoLog(shader)!r}")
        return shader
    except Exception:
        glDeleteShader(shader)
        raise


def create_shader_program(vertex_shader_path,fragment_shader_path):
    shaders=[]
    program=None
    try:
        for path,kind in ((vertex_shader_path,GL_VERTEX_SHADER),(fragment_shader_path,GL_FRAGMENT_SHADER)):
            shaders.append(compile_shader(Path(path).read_text(encoding="utf-8"),kind))
        program=glCreateProgram()
        for shader in shaders:
            glAttachShader(program,shader)
        glLinkProgram(program)
        if not glGetProgramiv(program,GL_LINK_STATUS):
            raise RuntimeError(f"Shader link failed: {glGetProgramInfoLog(program)!r}")
        return program
    except Exception:
        if program is not None:
            glDeleteProgram(program)
        raise
    finally:
        for shader in shaders:
            glDeleteShader(shader)
