#version 330 compatibility
in vec2 uv;
out vec4 FragColor;
uniform sampler2D sceneDepth;
uniform vec2 projectionScale;
uniform vec3 eye;
uniform vec3 forward;
uniform vec3 right;
uniform float nearPlane;
uniform float farPlane;
uniform vec4 lamps[4];
uniform int count;
uniform vec3 tint;
uniform float fogFactor;
void main(){
    vec2 ndc=(uv*2.0-1.0)/projectionScale;
    vec3 ray=normalize(forward+right*ndc.x+vec3(0,ndc.y,0));
    float d=texture(sceneDepth,uv).r;
    float viewDepth=2.0*nearPlane*farPlane/(farPlane+nearPlane-(2.0*d-1.0)*(farPlane-nearPlane));
    float stop=min(12.0,viewDepth/max(dot(ray,forward),.001));
    vec3 safeRay=vec3(ray.x>=0?max(ray.x,.00001):min(ray.x,-.00001),
                      ray.y>=0?max(ray.y,.00001):min(ray.y,-.00001),
                      ray.z>=0?max(ray.z,.00001):min(ray.z,-.00001));
    float sum=0.;
    for(int i=0;i<count;i++){
        vec3 lamp=lamps[i].xyz;
        vec3 lo=vec3(lamp.x-.48,.05,lamp.z-.48);
        vec3 hi=vec3(lamp.x+.48,lamp.y,lamp.z+.48);
        vec3 a=(lo-eye)/safeRay,b=(hi-eye)/safeRay;
        vec3 mn=min(a,b),mx=max(a,b);
        float entry=max(0.,max(mn.x,max(mn.y,mn.z)));
        float exit=min(stop,min(mx.x,min(mx.y,mx.z)));
        if(exit<=entry)continue;
        float stepLen=(exit-entry)/6.;
        float density=0.;
        for(int s=0;s<6;s++){
            vec3 p=eye+ray*(entry+(float(s)+.5)*stepLen);
            float down=clamp((lamp.y-p.y)/(lamp.y-.05),0.,1.);
            float radius=mix(.16,.46,down);
            float radial=length((p.xz-lamp.xz)/vec2(1.,.82));
            float beam=1.-smoothstep(radius*.35,radius,radial);
            density+=beam*(1.-down*.65)*smoothstep(0.,.06,lamp.y-p.y);
        }
        sum+=density*stepLen*lamps[i].w;
    }
    FragColor=vec4(tint*min(.18,sum*fogFactor),0.);
}
