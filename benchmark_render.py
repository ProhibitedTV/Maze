"""Local deterministic renderer benchmark; no streaming, audio or archive access."""
import argparse
import json
import math
from pathlib import Path
import statistics
import time
from astral import NORMAL_WORLDS,SECRET_WORLD
from main import restart_maze


def summary(samples):
    if not samples or not all(math.isfinite(v) and v>0 for v in samples):
        raise ValueError("positive finite timings required")
    ordered=sorted(samples)
    def percentile(p):
        return ordered[max(0,math.ceil(len(ordered)*p)-1)]
    return {"samples":len(samples),"median_ms":round(statistics.median(samples),3),
            "p95_ms":round(percentile(.95),3),"p99_ms":round(percentile(.99),3),
            "worst_ms":round(ordered[-1],3),
            "over_16_67_ms":sum(v>1000/60 for v in samples)}


class RendererMismatchError(ValueError):
    """The active OpenGL context does not identify the requested renderer."""


def check_renderer(actual, expected):
    if expected is not None and expected.casefold() not in actual.casefold():
        raise RendererMismatchError(
            f"expected OpenGL renderer containing {expected!r}, got {actual!r}; "
            "no benchmark was run"
        )


def benchmark(args):
    import pygame
    from OpenGL.GL import (glFinish,glGetError,glGetString,GL_NO_ERROR,GL_VENDOR,GL_RENDERER,GL_VERSION)
    from camera import Camera
    from renderer import Renderer
    from atmosphere import Atmosphere
    pygame.display.init()
    results=[]
    try:
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_COMPATIBILITY)
        screen=pygame.display.set_mode((args.width,args.height),pygame.OPENGL|pygame.DOUBLEBUF,vsync=0)
        width,height=screen.get_size()
        def driver_string(key):
            return (glGetString(key) or b"unknown").decode("utf-8","replace")
        renderer_name=driver_string(GL_RENDERER)
        check_renderer(renderer_name,args.expect_renderer)
        report={"schema":1,"resolution":[width,height],"seed":args.seed,"maze_size":args.size,
                "warmup_frames":args.warmup,"measured_frames":args.frames,
                "measurement":"CPU submission plus GPU completion (glFinish); excludes display swap, sleep, audio, OBS and maze generation",
                "driver":{"vendor":driver_string(GL_VENDOR),"renderer":renderer_name,"version":driver_string(GL_VERSION)},
                "results":results}
        worlds=NORMAL_WORLDS+(SECRET_WORLD,) if args.theme=="all" else (args.theme,)
        for theme in worlds:
            for quality in ("baseline","full") if args.quality=="compare" else (args.quality,):
                camera=Camera()
                camera.aspect_ratio=width/height
                full=quality=="full"
                renderer=Renderer(camera,width,height,theme=theme,pool_reflections=full,
                                  pool_caustics=full,contact_shadows=full,bloom=full,light_shafts=full,mall_reflections=full,material_relief=full,environment_detail=full)
                try:
                    maze,tour=restart_maze(args.size,args.size,args.seed,mode="explore",theme=theme)
                    atmosphere=Atmosphere(theme,args.seed,True)
                    started=time.perf_counter()
                    renderer.set_maze(maze,tour.path[-1],args.seed)
                    glFinish()
                    build_ms=(time.perf_counter()-started)*1000
                    times=[]
                    for i in range(args.warmup+args.frames):
                        tour.advance(1/60)
                        atmosphere.advance(1/60)
                        x,y,z=tour.world_position
                        camera.follow((x,z),tour.yaw,y)
                        frame=atmosphere.sample()
                        start=time.perf_counter()
                        renderer.render(atmosphere=frame)
                        glFinish()
                        elapsed=(time.perf_counter()-start)*1000
                        if i>=args.warmup:
                            times.append(elapsed)
                    if glGetError()!=GL_NO_ERROR:
                        raise RuntimeError("OpenGL error during benchmark")
                    fallback=[name for name,failed in
                              (("reflection",renderer.reflection_failed),("mall_reflection",renderer.mall_reflection_failed),("caustics",renderer.caustic_failed),
                               ("contact",renderer.contact.failed),("bloom",renderer.bloom.failed),
                               ("shafts",renderer.shafts.failed)) if failed]
                    entry={"theme":theme,"quality":quality,"build_ms":round(build_ms,3),
                           "fallback":fallback,**summary(times)}
                    results.append(entry)
                    print(f"{theme:12} {quality:8} median {entry['median_ms']:8.3f} ms  p95 {entry['p95_ms']:8.3f} ms  >16.67 ms: {entry['over_16_67_ms']}/{args.frames}"
                          +("  fallback: "+",".join(fallback) if fallback else ""),flush=True)
                finally:
                    renderer.close()
        return report
    finally:
        pygame.quit()


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--theme",choices=("all",)+NORMAL_WORLDS+(SECRET_WORLD,),default="all")
    parser.add_argument("--quality",choices=("compare","baseline","full"),default="compare")
    parser.add_argument("--width",type=int,default=1920)
    parser.add_argument("--height",type=int,default=1080)
    parser.add_argument("--size",type=int,default=21)
    parser.add_argument("--seed",type=int,default=95)
    parser.add_argument("--warmup",type=int,default=60)
    parser.add_argument("--frames",type=int,default=240)
    parser.add_argument("--json",type=Path,help="Optional local JSON report; never uploaded")
    parser.add_argument("--expect-renderer",help="Abort before timing unless the OpenGL renderer contains this text (case-insensitive)")
    args=parser.parse_args(argv)
    if args.expect_renderer is not None:
        args.expect_renderer=args.expect_renderer.strip()
        if not args.expect_renderer:
            parser.error("--expect-renderer cannot be empty")
    if not (64<=args.width<=7680 and 64<=args.height<=4320):
        parser.error("invalid resolution")
    if not (5<=args.size<=201 and args.size%2):
        parser.error("size must be odd, 5 through 201")
    if not (0<=args.warmup<=3600 and 1<=args.frames<=36000):
        parser.error("invalid frame counts")
    try:
        report=benchmark(args)
    except RendererMismatchError as exc:
        parser.error(str(exc))
    if args.json:
        args.json.parent.mkdir(parents=True,exist_ok=True)
        args.json.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    return report


if __name__=="__main__":
    main()
