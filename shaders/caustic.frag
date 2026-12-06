#version 330 compatibility
in vec3 world;
in float eyeDepth;
out vec4 FragColor;
uniform float waterLevel;
uniform float phase;
uniform float fogDensity;
const float TAU=6.28318530718;
void main(){
    if(world.y>waterLevel) discard;
    vec2 p=world.xz+vec2(.34,.59)*world.y;
    float a=TAU*(p.x*1.6+p.y*.72+phase);
    float b=TAU*(p.y*1.4-p.x*.82-phase);
    float c=TAU*(p.x*.68-p.y*.91+2.0*phase);
    float ridge=abs(sin(a+.85*sin(b))+.48*sin(c));
    float width=.15+min(.20,fwidth(ridge));
    float network=1.0-smoothstep(.035,width,ridge);
    float other=1.0-smoothstep(.04,.20+min(.20,fwidth(sin(b))),abs(sin(b+.62*sin(c))));
    float intensity=min(1.0,.72*network+.36*other);
    float fog=exp(-pow(fogDensity*eyeDepth,2.0));
    float depth=clamp((waterLevel-world.y)/.125,0.0,1.0);
    FragColor=vec4(vec3(.11,.22,.19)*intensity*fog*mix(.65,1.0,depth),0.0);
}
