#version 330 compatibility
out vec3 world;
out float eyeDepth;
void main(){
    world=gl_Vertex.xyz;
    vec4 eye=gl_ModelViewMatrix*gl_Vertex;
    eyeDepth=abs(eye.z);
    gl_Position=gl_ProjectionMatrix*eye;
}
