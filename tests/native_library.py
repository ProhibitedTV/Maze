"""Capture actual library tour viewpoints and check native GL state."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame
import numpy as np
from OpenGL.GL import *
from camera import Camera
from renderer import Renderer
from main import restart_maze
from atmosphere import Atmosphere
from library_world import ceiling_plan,fixture_cells,CEILING,vault_cells,TALL_CEILING,VAULT_RISE,transition_arches
from environment_zones import ceiling_steps

pygame.display.init()
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_COMPATIBILITY)
pygame.display.set_mode((1280,720),pygame.OPENGL|pygame.DOUBLEBUF)
camera=Camera()
camera.aspect_ratio=1280/720
renderer=Renderer(camera,1280,720,theme="library")
def capture(name,tour,tilt=0.):
    if tour is not None:
        camera.follow(tour.position,tour.yaw)
        camera.look_at[1]+=tilt
    renderer.render(atmosphere=Atmosphere("library",95).sample())
    glFinish()
    assert glGetError()==GL_NO_ERROR
    assert glIsEnabled(GL_DEPTH_TEST) and bool(glGetBooleanv(GL_DEPTH_WRITEMASK))
    assert not glIsEnabled(GL_BLEND)
    assert int(glGetIntegerv(GL_CURRENT_PROGRAM))==0
    assert tuple(glGetIntegerv(GL_VIEWPORT))==(0,0,1280,720)
    assert int(glGetIntegerv(GL_FRAMEBUFFER_BINDING))==0
    glPixelStorei(GL_PACK_ALIGNMENT,1)
    pixels=glReadPixels(0,0,1280,720,GL_RGB,GL_UNSIGNED_BYTE)
    img=pygame.image.frombytes(pixels,(1280,720),"RGB",True)
    pygame.image.save(img,"artifacts/library-"+name+".png")
    a=pygame.surfarray.array3d(img).astype(float)
    assert a.std()>8,"blank library capture"
    return a
try:
    maze,tour=restart_maze(21,21,95,"direct","library")
    renderer.set_maze(maze,tour.path[-1],95)
    a=capture("entrance",tour)
    b=capture("ceiling",tour,.65)
    assert np.abs(a-b).mean()>3.
    for _ in range(900):
        tour.advance(1/60)
    c=capture("trail",tour)
    assert np.abs(a-c).mean()>3.
    assert set(renderer.library_textures)=={"floor","cases"}
    assert "library" not in renderer.environment_skies

    # Match the trail camera, simulation state and geometry exactly.
    # A successful nonblank capture alone does not prove either optional
    # effect actually ran. Keep independent comparisons in the CI artifact.
    renderer.contact_enabled=False
    renderer.bloom_enabled=False
    baseline=capture("effects-off",tour)
    renderer.contact_enabled=True
    contact=capture("contact-on",tour)
    assert renderer.contact.program and not renderer.contact.failed
    darkening=(baseline-contact).mean(axis=2)
    assert np.count_nonzero(darkening>1)>0,"library contact pass had no visible effect"
    assert np.min(darkening)>=-1,"library contact pass brightened the scene"
    renderer.bloom_enabled=True
    full=capture("effects-on",tour)
    assert renderer.bloom.program and not renderer.bloom.failed
    print("MAZE LIBRARY: matched contact pixels",int(np.count_nonzero(darkening>1)),
          "bloom changed pixels",int(np.count_nonzero(np.abs(full-contact).mean(axis=2)>1)))
    # Aim at a real low-ceiling fixture from an adjacent walkable cell.
    # This is a diagnostic upward view, not a change to the autonomous camera.
    heights=ceiling_plan(maze)
    fixtures=fixture_cells(heights)
    views=[(x,z,nx,nz) for (x,z),h in fixtures.items() if h==CEILING
           for nx,nz in ((x+1,z),(x-1,z),(x,z+1),(x,z-1))
           if (nx,nz) in heights]
    assert views,"no reachable library fixture viewpoint"
    x,z,nx,nz=min(views,key=lambda v:abs(v[0]-1)+abs(v[1]-1))
    camera.position=[nx,.62,nz]
    camera.look_at=[x,CEILING-.083,z]
    renderer.bloom_enabled=False
    lamp_off=capture("fixture-bloom-off",None)
    renderer.bloom_enabled=True
    lamp_on=capture("fixture-bloom-on",None)
    delta=(lamp_on-lamp_off).mean(axis=2)
    assert np.count_nonzero(delta>1)>20,"visible fixture produced no bloom"
    assert np.min(delta)>=-1,"bloom unexpectedly darkened the fixture view"
    # Prove the glow reaches neighboring non-bright surfaces, not only the lamp.
    luma=lamp_off @ np.array([.2126,.7152,.0722])
    halo=np.count_nonzero((delta>1)&(luma<.76*255))
    assert halo>20,"no halo beyond the bright source"
    print("MAZE LIBRARY: fixture halo pixels",int(halo))
    # Capture a real vaulted reading bay from a walkable adjacent cell.
    vaults=vault_cells(heights)
    assert vaults
    views=[(vx,vz,nx,nz) for vx,vz in sorted(vaults)
           for nx,nz in ((vx+1,vz),(vx-1,vz),(vx,vz+1),(vx,vz-1))
           if (nx,nz) in heights]
    assert views
    vx,vz,nx,nz=min(views,key=lambda v:abs(v[0]-1)+abs(v[1]-1))
    camera.position=[vx,.62,vz]
    camera.look_at=[vx+.18*(nx-vx),TALL_CEILING+VAULT_RISE,vz+.18*(nz-vz)]
    vault_image=capture("ribbed-vault",None)
    assert np.abs(vault_image-lamp_on).mean()>3.,"vault view indistinguishable from low fixture"
    print("MAZE LIBRARY: native ribbed vault capture",len(vaults),"vaulted cells")
    # Review the tall-side face of an actual rendered ceiling transition.
    # The production walking camera and the sealed low ceiling are unchanged.
    arches=transition_arches(ceiling_steps(heights))
    assert arches,"seed 95 has no Library ceiling transitions"
    def has_approach(step):
        x,z,dx,dz,low,high=step
        return (x+2*dx,z+2*dz) in heights
    x,z,dx,dz,low,high=next((s for s in arches if has_approach(s)),arches[0])
    distance=2 if has_approach((x,z,dx,dz,low,high)) else 1
    camera.position=[x+distance*dx,1.15,z+distance*dz]
    camera.look_at=[x+.5*dx,low+.20,z+.5*dz]
    arch_image=capture("transition-arch",None)
    assert np.abs(arch_image-vault_image).mean()>3.,"transition view indistinguishable from vault"
    print("MAZE LIBRARY: native transition arch capture",len(arches),"detailed transitions",
          "edge",(x,z,dx,dz))
    print("MAZE LIBRARY: native entrance, ceiling and trail captures passed")
finally:
    renderer.close()
    pygame.quit()

# Exercise the existing benchmark CLI path for this destination without
# imposing a hardware threshold on the hosted software renderer.
from benchmark_render import main as benchmark_main
report=benchmark_main(["--theme","library","--quality","compare","--size","9",
                       "--width","640","--height","360","--warmup","2","--frames","5"])
assert [(r["theme"],r["quality"]) for r in report["results"]]==[
    ("library","baseline"),("library","full")]
assert all(r["samples"]==5 and not r["fallback"] for r in report["results"])
print("MAZE LIBRARY: baseline/full render-completion benchmark smoke passed")
