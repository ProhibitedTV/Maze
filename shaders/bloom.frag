#version 330 compatibility
in vec2 uv;
out vec4 FragColor;
uniform sampler2D image;
uniform vec2 stepUV;
uniform int stage;
uniform float strength;
vec3 bright(vec2 p){
    vec3 c=texture(image,p).rgb;
    float l=dot(c,vec3(.2126,.7152,.0722));
    return c*smoothstep(.76,.96,l);
}
void main(){
    if(stage==0){
        vec3 c=vec3(0.);
        for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)
            c+=bright(uv+vec2(x,y)*stepUV);
        FragColor=vec4(c/9.,1.);
    }else if(stage==1){
        vec3 c=texture(image,uv).rgb*.227027;
        c+=(texture(image,uv+stepUV*1.384615).rgb+texture(image,uv-stepUV*1.384615).rgb)*.316216;
        c+=(texture(image,uv+stepUV*3.230769).rgb+texture(image,uv-stepUV*3.230769).rgb)*.070270;
        FragColor=vec4(c,1.);
    }else{
        FragColor=vec4(texture(image,uv).rgb*strength,0.);
    }
}
