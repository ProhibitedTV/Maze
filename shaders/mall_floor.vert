#version 330 compatibility
out vec3 world;
out float eyeDepth;
void main(){
    world=gl_Vertex.xyz;
    eyeDepth=abs((gl_ModelViewMatrix*gl_Vertex).z);
    gl_Position=ftransform();
}
