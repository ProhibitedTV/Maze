#version 330 core
out vec4 FragColor;
in vec3 TexCoords;
uniform sampler2D equirectangularMap;
uniform float brightness;
const float PI=3.14159265359;
void main() {
    vec3 d=normalize(TexCoords);
    vec2 uv=vec2(atan(d.z,d.x)/(2.0*PI)+0.5,asin(clamp(d.y,-1.0,1.0))/PI+0.5);
    FragColor=vec4(texture(equirectangularMap,uv).rgb * brightness,1.0);
}
