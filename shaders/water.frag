#version 330 compatibility
in vec3 world;
in float eyeDepth;
out vec4 FragColor;
uniform sampler2D reflectionTex;
uniform sampler2D rippleTex;
uniform vec2 screenSize;
uniform vec3 eyePosition;
uniform float offset;
uniform float fogDensity;
uniform vec3 fogColor;
uniform vec3 waterTint;
const float TAU=6.28318530718;
void main(){
    vec2 p=world.xz;
    float a=TAU*(p.x*.37+p.y*.21+offset);
    float b=TAU*(p.y*.51-p.x*.16-offset*2.0);
    vec2 slope=vec2(cos(a)*.012+sin(b)*.008,cos(b)*.014+sin(a)*.008);
    vec3 normal=normalize(vec3(slope.x,1.0,slope.y));
    vec3 toEye=normalize(eyePosition-world);
    float fresnel=.10+.82*pow(1.0-clamp(dot(normal,toEye),0.0,1.0),5.0);
    vec2 uv=clamp(gl_FragCoord.xy/screenSize+slope*.38,vec2(.002),vec2(.998));
    vec3 reflected=texture(reflectionTex,uv).rgb;
    vec3 ripple=texture(rippleTex,p*.75+vec2(offset,-offset)).rgb;
    vec3 tint=mix(waterTint,ripple,.40);
    vec3 water=mix(tint,reflected,fresnel);
    float fog=exp(-pow(fogDensity*eyeDepth,2.0));
    FragColor=vec4(mix(fogColor,water,fog),mix(.30,.88,fresnel));
}
