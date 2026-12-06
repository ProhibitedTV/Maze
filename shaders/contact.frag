#version 330 compatibility
in vec2 uv;
out vec4 FragColor;
uniform sampler2D sceneDepth;
uniform vec2 projectionScale;
uniform vec2 pixelSize;
uniform float nearPlane;
uniform float farPlane;
const float RADIUS=.33;
vec3 positionAt(vec2 p,float d){
    float z=2.0*nearPlane*farPlane/(farPlane+nearPlane-(2.0*d-1.0)*(farPlane-nearPlane));
    return vec3((p*2.0-1.0)*z/projectionScale,-z);
}
void main(){
    float d=texture(sceneDepth,uv).r;
    vec3 pos=positionAt(uv,d);
    vec3 dx=dFdx(pos),dy=dFdy(pos);
    vec3 crossN=cross(dx,dy);
    vec3 normal=crossN/max(length(crossN),1e-8);
    if(dot(normal,-pos)<0.0) normal=-normal;
    if(d>=.99999 || length(crossN)<1e-8 || -pos.z>25.0){
        FragColor=vec4(0.0);
        return;
    }
    vec2 scale=clamp(projectionScale*RADIUS/(2.0*-pos.z),pixelSize*2.0,vec2(.075));
    const vec2 taps[8]=vec2[8](vec2(1,0),vec2(-1,0),vec2(0,1),vec2(0,-1),
        vec2(.707,.707),vec2(-.707,.707),vec2(.707,-.707),vec2(-.707,-.707));
    float total=0.0;
    for(int i=0;i<8;i++){
        vec2 q=uv+taps[i]*scale*(i<4?.6:1.0);
        if(any(lessThan(q,vec2(0)))||any(greaterThan(q,vec2(1)))) continue;
        float sampleDepth=texture(sceneDepth,q).r;
        if(sampleDepth>=.99999) continue;
        vec3 delta=positionAt(q,sampleDepth)-pos;
        float dist=length(delta);
        float horizon=max(0.0,dot(normal,delta)/max(dist,1e-5)-.14);
        total+=horizon*(1.0-smoothstep(.08,RADIUS*1.4,dist));
    }
    // Restrained contact darkening, not a global exposure or shadow pass.
    float occlusion=clamp(total*.23,0.0,.28)*(1.0-smoothstep(12.0,25.0,-pos.z));
    FragColor=vec4(0.0,0.0,0.0,occlusion);
}
