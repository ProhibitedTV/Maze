"""Autonomous retro maze screensaver."""
import argparse
from config import WINDOW_SIZE, MAZE_DIMENSIONS, TARGET_FPS
from maze_generator import generate_maze
from pathfinding import find_path, explore_path
from tour import Tour
from landmarks import Passage
from liminal import open_rooms
import random
from pathlib import Path
import os
from soundscape import Soundscape
from expedition import Expedition
from spectator import Spectator
from archive import Archive
from astral import Journey,SECRET_WORLD
import sqlite3


def restart_maze(width, height, seed=None, mode='explore',theme='classic'):
    maze,start,end = generate_maze(width,height,seed=seed)
    if theme in ('backrooms',SECRET_WORLD):
        open_rooms(maze,seed)
    path = explore_path(start,end,maze,seed=seed) if mode == 'explore' else find_path(start,end,maze)
    return maze,Tour(path)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed",type=int)
    parser.add_argument("--size",type=int,default=MAZE_DIMENSIONS[0])
    parser.add_argument("--fullscreen",action="store_true")
    parser.add_argument("--silent",action="store_true")
    parser.add_argument("--broadcast",action="store_true",help="Enable local read-only OBS overlay and discovery markers")
    parser.add_argument("--overlay-port",type=int,default=8766)
    parser.add_argument("--archive",type=Path,help="Local expedition SQLite file (broadcast mode)")
    parser.add_argument("--no-archive",action="store_true",help="Keep the broadcast session ephemeral")
    parser.add_argument("--volume",type=float,default=.7)
    parser.add_argument("--audio-dir",type=Path,default=Path(os.environ.get("MAZE_AUDIO_DIR",str(Path(__file__).resolve().parent/"audio-local"))))
    parser.add_argument("--mode",choices=("explore","direct"),default="explore")
    parser.add_argument("--theme",choices=("classic","twilight","sanctuary","backrooms","overgrowth","observatory","journey"),default="classic")
    parser.add_argument("--no-secret-worlds",action="store_true",help="Disable rare portal detours in broadcast Journey")
    parser.add_argument("--fixed-step",action="store_true",help="Deterministic capture timing; requires --frames")
    parser.add_argument("--frames",type=int,default=0,help="Exit after N rendered frames (smoke test)")
    parser.add_argument("--capture",help="Save the final frame as a PNG; requires --frames")
    args = parser.parse_args(argv)
    if args.size < 5 or args.size > 201 or args.size % 2 == 0:
        parser.error("--size must be odd, 5 through 201")
    if (args.archive or args.no_archive) and not args.broadcast:
        parser.error('archive options require --broadcast')
    if args.archive and args.no_archive:
        parser.error('--archive and --no-archive are mutually exclusive')
    if not 1<=args.overlay_port<=65535:
        parser.error('--overlay-port must be 1–65535')
    if not 0<=args.volume<=1:
        parser.error('--volume must be between 0 and 1')
    if args.frames < 0 or ((args.capture or args.fixed_step) and not args.frames):
        parser.error("invalid frame/capture combination")
    import pygame
    from OpenGL.GL import glReadPixels,glGetError,GL_RGB,GL_UNSIGNED_BYTE,GL_NO_ERROR,glFinish,glPixelStorei,GL_PACK_ALIGNMENT
    from camera import Camera
    from renderer import Renderer
    pygame.display.init()
    renderer = None
    sound = None
    spectator = None
    archive = None
    expedition = Expedition() if args.broadcast else None
    try:
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_COMPATIBILITY)
        flags = pygame.DOUBLEBUF | pygame.OPENGL
        if args.fullscreen:
            flags |= pygame.FULLSCREEN
        screen = pygame.display.set_mode(WINDOW_SIZE,flags,vsync=1)
        pygame.display.set_caption("3D Maze")
        camera = Camera()
        width,height = screen.get_size()
        camera.aspect_ratio = width/height
        journey=Journey(args.theme,args.broadcast,not args.no_secret_worlds)
        renderer = Renderer(camera,width,height,theme=journey.current)
        seed = args.seed if args.seed is not None else random.SystemRandom().randrange(2**31)
        maze,tour = restart_maze(args.size,args.size,seed,args.mode,journey.current)
        if expedition:
            expedition.begin(maze,tour,journey.current,seed)
            spectator=Spectator(args.overlay_port)
            if not args.no_archive and (args.archive is not None or not args.frames):
                path=args.archive or Path(__file__).resolve().parent/'data'/'expedition.sqlite3'
                try:
                    archive=Archive(path)
                    expedition.archive_summary=archive.checkpoint(expedition)
                except (OSError,ValueError,sqlite3.Error) as exc:
                    print('MAZE ARCHIVE: unavailable; continuing without persistence',flush=True)
                    if archive:
                        archive.close()
                    archive=None
            print(f'MAZE OBS: http://127.0.0.1:{spectator.port}/',flush=True)
        renderer.set_maze(maze,tour.path[-1],seed,expedition.relics if expedition else None)
        passage=Passage()
        if not args.silent:
            sound=Soundscape(args.audio_dir,args.volume)
            sound.change(journey.current)
        clock = pygame.time.Clock()
        frame = 0
        paused = False
        running = True
        publish_elapsed=1.
        archive_elapsed=0.
        archive_serial=expedition.serial if expedition else 0
        while running:
            dt = min(clock.tick(TARGET_FPS)/1000,0.1)
            if args.fixed_step:
                dt=1/TARGET_FPS
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                    running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                    passage.request(immediate=True)
            if not running:
                break
            if not paused:
                if passage.phase=="walk":
                    if tour.finished:
                        passage.request()
                    else:
                        tour.advance(dt)
                        if expedition:
                            expedition.observe(tour,dt)
                if passage.advance(dt):
                    seed+=1
                    previous=journey.current
                    journey.advance(cleared=bool(expedition and expedition.done),rare=bool(expedition and expedition.rare_found))
                    if expedition and previous!=SECRET_WORLD and journey.current==SECRET_WORLD:
                        expedition.event('Astral passage revealed — secret world unlocked','rare')
                        print('MAZE SECRET: observatory unlocked by rare discovery',flush=True)
                    renderer.set_theme(journey.current)
                    maze,tour=restart_maze(args.size,args.size,seed,args.mode,journey.current)
                    if expedition:
                        expedition.begin(maze,tour,journey.current,seed)
                    renderer.set_maze(maze,tour.path[-1],seed,expedition.relics if expedition else None)
                    if sound:
                        sound.change(journey.current)
                    print(f"MAZE PASSAGE: {journey.current} seed={seed}",flush=True)
            if sound:
                sound.update(tour.index+tour.progress,passage.opacity,passage.phase=='walk',paused)
            if archive:
                archive_elapsed+=dt
                if archive_elapsed>=5 or expedition.serial!=archive_serial:
                    try:
                        expedition.archive_summary=archive.checkpoint(expedition)
                        archive_elapsed=0.
                        archive_serial=expedition.serial
                    except sqlite3.Error:
                        print('MAZE ARCHIVE: checkpoint failed; session continues without persistence',flush=True)
                        archive.close()
                        archive=None
                        expedition.archive_summary=None
            elif expedition:
                # Do not accumulate unbounded pending records in ephemeral mode.
                expedition.pending_discoveries.clear()
                expedition.pending_clears.clear()
            if spectator:
                publish_elapsed+=dt
                if publish_elapsed>=.25:
                    spectator.publish(expedition.snapshot(tour,passage.phase,paused))
                    publish_elapsed=0.
            camera.follow(tour.position,tour.yaw)
            renderer.render(passage.opacity)
            frame += 1
            if args.frames and frame >= args.frames:
                glFinish()
                if glGetError() != GL_NO_ERROR:
                    raise RuntimeError("OpenGL smoke test reported an error")
                if args.capture:
                    glPixelStorei(GL_PACK_ALIGNMENT,1)
                    pixels=glReadPixels(0,0,width,height,GL_RGB,GL_UNSIGNED_BYTE)
                    pygame.image.save(pygame.image.frombytes(pixels,(width,height),"RGB",True),args.capture)
                print(f"MAZE SMOKE PASS: {frame} frames, {width}x{height}")
                break
            pygame.display.flip()
    finally:
        if archive:
            try:
                archive.checkpoint(expedition)
            except sqlite3.Error:
                print('MAZE ARCHIVE: final checkpoint failed',flush=True)
            finally:
                archive.close()
        if spectator:
            spectator.close()
        if sound:
            sound.close()
        if renderer is not None:
            renderer.close()
        pygame.quit()


if __name__ == "__main__":
    main()
