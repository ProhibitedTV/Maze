#version 330 compatibility
in vec3 world;
in float eyeDepth;
out vec4 FragColor;
uniform sampler2D reflectionTex;
uniform vec2 screenSize;
uniform vec3 eyePosition;
uniform float fogDensity;
void main(){
    vec2 uv=gl_FragCoord.xy/screenSize;
    vec2 px=1.0/vec2(textureSize(reflectionTex,0));
    // A small static roughness filter, not animated water distortion.
    vec3 c=texture(reflectionTex,uv).rgb*.40;
    c+=(texture(reflectionTex,uv+vec2(px.x*1.5,0)).rgb
       +texture(reflectionTex,uv-vec2(px.x*1.5,0)).rgb
       +texture(reflectionTex,uv+vec2(0,px.y*1.5)).rgb
       +texture(reflectionTex,uv-vec2(0,px.y*1.5)).rgb)*.15;
    vec3 toEye=normalize(eyePosition-world);
    float grazing=pow(1.0-clamp(toEye.y,0.0,1.0),3.0);
    float grout=min(fract(world.x*2.0),fract(world.z*2.0));
    float polish=mix(.18,1.0,smoothstep(.004,.025,grout));
    float fog=exp(-pow(fogDensity*eyeDepth,2.0));
    FragColor=vec4(c, (.075+.24*grazing)*polish*fog);
}
