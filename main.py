"""Autonomous retro maze screensaver."""
import argparse
import re
from config import WINDOW_SIZE, MAZE_DIMENSIONS, TARGET_FPS
from maze_generator import generate_maze
from pathfinding import find_path, explore_path
from tour import Tour
from landmarks import Passage
from liminal import open_rooms
from jungle import carve_glades
from mall import carve_concourse
from transit import carve_platform
from tower import generate_tower,TowerLayout
import random
from pathlib import Path
import os
from soundscape import Soundscape
from expedition import Expedition
from spectator import Spectator
from archive import Archive
from astral import Journey,SECRET_WORLD
from audience import WorldPoll
from stream_chat import ChatBridge
from obs_highlights import OBSReplay,Highlights
from encounters import plan_encounter,ThresholdApparition
from atmosphere import Atmosphere
import sqlite3


def restart_maze(width, height, seed=None, mode='explore',theme='classic'):
    if theme in ('tower','grandhotel'):
        maze,start,end=generate_tower(width,height,seed)
        path=explore_path(start,end,maze,seed=seed) if mode=='explore' else find_path(start,end,maze)
        return maze,Tour(path,layout=TowerLayout(maze))
    maze,start,end = generate_maze(width,height,seed=seed)
    if theme in ('jungle','redwood','desert','alpine','swamp','bamboo','library'):
        carve_glades(maze,seed)
    elif theme=='transit':
        carve_platform(maze)
    elif theme=='mall':
        carve_concourse(maze,seed)
    elif theme in ('backrooms','poolrooms',SECRET_WORLD):
        open_rooms(maze,seed)
    path = explore_path(start,end,maze,seed=seed) if mode == 'explore' else find_path(start,end,maze)
    return maze,Tour(path)


def save_frame_capture(pygame, pixels, size, destination):
    """Save an RGB frame, creating any missing output directories."""
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(pygame.image.frombytes(pixels, size, "RGB", True), str(path))


def parse_window_size(value):
    """Parse a bounded window size without initializing a display."""
    match = re.fullmatch(r"([0-9]{1,4})[xX]([0-9]{1,4})", value)
    if not match:
        raise argparse.ArgumentTypeError("expected WIDTHxHEIGHT, for example 1920x1080")
    width, height = map(int, match.groups())
    if not (64 <= width <= 7680 and 64 <= height <= 4320):
        raise argparse.ArgumentTypeError("width must be 64-7680 and height 64-4320")
    return width, height


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed",type=int)
    parser.add_argument("--size",type=int,default=MAZE_DIMENSIONS[0])
    parser.add_argument("--fullscreen",action="store_true")
    parser.add_argument("--window-size",type=parse_window_size,metavar="WIDTHxHEIGHT",
                        help=f"Windowed render size (default {WINDOW_SIZE[0]}x{WINDOW_SIZE[1]})")
    parser.add_argument("--silent",action="store_true")
    parser.add_argument("--broadcast",action="store_true",help="Enable local read-only OBS overlay and discovery markers")
    parser.add_argument("--overlay-port",type=int,default=8766)
    parser.add_argument("--archive",type=Path,help="Local expedition SQLite file (broadcast mode)")
    parser.add_argument("--no-archive",action="store_true",help="Keep the broadcast session ephemeral")
    parser.add_argument("--volume",type=float,default=.7)
    parser.add_argument("--audio-dir",type=Path,default=Path(os.environ.get("MAZE_AUDIO_DIR",str(Path(__file__).resolve().parent/"audio-local"))))
    parser.add_argument("--mode",choices=("explore","direct"),default="explore")
    parser.add_argument("--theme",choices=("classic","twilight","sanctuary","backrooms","overgrowth","poolrooms","hotel","mall","tower","transit","grandhotel","jungle","redwood","desert","alpine","swamp","bamboo","library","observatory","journey"),default="classic")
    parser.add_argument("--audience-polls",action="store_true",help="Show world choices; operator records winner with 1/2/3 (0 clears)")
    parser.add_argument("--chat-votes",action="store_true",help="Read chapter votes from local Streamer.bot (Twitch, YouTube, Kick)")
    parser.add_argument("--chat-port",type=int,default=8080)
    parser.add_argument("--obs-highlights",action="store_true",help="Save existing OBS replay buffer after rare events")
    parser.add_argument("--obs-port",type=int,default=4455)
    parser.add_argument("--no-encounters",action="store_true",help="Disable mysterious sightings in broadcast mode")
    parser.add_argument("--encounter-capture",help="Capture an actual visible encounter during a finite rehearsal")
    parser.add_argument("--no-secret-worlds",action="store_true",help="Disable rare portal detours in broadcast Journey")
    parser.add_argument("--no-transit-trains",action="store_true",help="Disable scenic moving trains")
    parser.add_argument("--no-light-shafts",action="store_true",help="Disable localized atmospheric light scattering")
    parser.add_argument("--no-bloom",action="store_true",help="Disable subtle highlight bloom")
    parser.add_argument("--no-contact-shadows",action="store_true",help="Disable interior screen-space contact occlusion")
    parser.add_argument("--no-pool-caustics",action="store_true",help="Disable submerged tile light patterns")
    parser.add_argument("--no-environment-detail",action="store_true",help="Restore original skies and interior palettes/ceilings")
    parser.add_argument("--no-material-relief",action="store_true",help="Use original interior texture shading")
    parser.add_argument("--no-mall-reflections",action="store_true",help="Use matte terrazzo in the mall")
    parser.add_argument("--no-pool-reflections",action="store_true",help="Use inexpensive original water instead of planar reflections")
    parser.add_argument("--dynamic-atmosphere",action=argparse.BooleanOptionalAction,default=None,
                        help="Slow seeded changes in fog, sky and ambient brightness (default on for broadcasts)")
    parser.add_argument("--fixed-step",action="store_true",help="Deterministic capture timing; requires --frames")
    parser.add_argument("--frames",type=int,default=0,help="Exit after N rendered frames (smoke test)")
    parser.add_argument("--capture",help="Save the final frame as a PNG; requires --frames")
    args = parser.parse_args(argv)
    if args.fullscreen and args.window_size:
        parser.error("--window-size cannot be used with --fullscreen")
    if args.size < 5 or args.size > 201 or args.size % 2 == 0:
        parser.error("--size must be odd, 5 through 201")
    if args.chat_votes and not args.audience_polls:
        parser.error('--chat-votes requires --audience-polls')
    if not 1<=args.chat_port<=65535:
        parser.error('--chat-port must be 1–65535')
    if args.obs_highlights and (not args.broadcast or args.frames or not os.environ.get('MAZE_OBS_PASSWORD')):
        parser.error('--obs-highlights requires a live broadcast and private MAZE_OBS_PASSWORD')
    if not 1<=args.obs_port<=65535:
        parser.error('--obs-port must be 1–65535')
    if args.chat_votes or args.obs_highlights:
        try:
            import websocket
        except ImportError:
            parser.error('Install optional requirements-stream.txt for streaming integrations')
    if args.audience_polls and (not args.broadcast or args.theme!='journey'):
        parser.error('--audience-polls requires --broadcast --theme journey')
    if (args.archive or args.no_archive) and not args.broadcast:
        parser.error('archive options require --broadcast')
    if args.archive and args.no_archive:
        parser.error('--archive and --no-archive are mutually exclusive')
    if not 1<=args.overlay_port<=65535:
        parser.error('--overlay-port must be 1–65535')
    if not 0<=args.volume<=1:
        parser.error('--volume must be between 0 and 1')
    if args.encounter_capture and (not args.broadcast or args.no_encounters or not args.frames):
        parser.error('--encounter-capture requires finite broadcast mode with encounters enabled')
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
    poll=WorldPoll(chat=args.chat_votes) if args.audience_polls else None
    chat_bridge=None
    highlights=None
    try:
        if args.obs_highlights:
            highlights=Highlights(OBSReplay(args.obs_port,os.environ['MAZE_OBS_PASSWORD']))
            expedition.on_event=highlights.offer
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_COMPATIBILITY)
        flags = pygame.DOUBLEBUF | pygame.OPENGL
        if args.fullscreen:
            flags |= pygame.FULLSCREEN
        screen = pygame.display.set_mode(args.window_size or WINDOW_SIZE,flags,vsync=1)
        pygame.display.set_caption("3D Maze")
        camera = Camera()
        width,height = screen.get_size()
        camera.aspect_ratio = width/height
        journey=Journey(args.theme,args.broadcast,not args.no_secret_worlds)
        renderer = Renderer(camera,width,height,theme=journey.current,pool_reflections=not args.no_pool_reflections,pool_caustics=not args.no_pool_caustics,contact_shadows=not args.no_contact_shadows,bloom=not args.no_bloom,light_shafts=not args.no_light_shafts,transit_trains=not args.no_transit_trains,mall_reflections=not args.no_mall_reflections,material_relief=not args.no_material_relief,environment_detail=not args.no_environment_detail)
        seed = args.seed if args.seed is not None else random.SystemRandom().randrange(2**31)
        dynamic=args.broadcast if args.dynamic_atmosphere is None else args.dynamic_atmosphere
        atmosphere=Atmosphere(journey.current,seed,dynamic)
        maze,tour = restart_maze(args.size,args.size,seed,args.mode,journey.current)
        if expedition:
            expedition.begin(maze,tour,journey.current,seed)
            if poll:
                poll.begin(journey.current,expedition.chapter)
                print('MAZE POLL: '+', '.join(poll.options),flush=True)
            spectator=Spectator(args.overlay_port)
            if args.chat_votes:
                chat_bridge=ChatBridge(poll,args.chat_port,os.environ.get('MAZE_CHAT_PASSWORD'))
                print('MAZE CHAT: local Streamer.bot adapter enabled',flush=True)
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
        wanderer=plan_encounter(tour,seed,journey.current) if expedition and not args.no_encounters else None
        witnessed=False
        encounter_captured=False
        passage=Passage()
        manual_skip=False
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
                    if passage.phase=='walk':
                        manual_skip=True
                        passage.request(immediate=True)
                elif poll and event.type==pygame.KEYDOWN and event.key in (pygame.K_0,pygame.K_1,pygame.K_2,pygame.K_3):
                    if poll.select(event.key-pygame.K_0):
                        print('MAZE POLL: operator selection '+str(poll.selected),flush=True)
                        publish_elapsed=1.
            if not running:
                break
            if not paused:
                atmosphere.advance(dt)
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
                    cleared=bool(expedition and expedition.done and not manual_skip)
                    choice=poll.consume(cleared) if poll else None
                    if choice:
                        expedition.event('Audience chose '+choice.title(),'world')
                        print('MAZE POLL: accepted '+choice,flush=True)
                    journey.advance(cleared=cleared,rare=bool(expedition and expedition.rare_found),choice=choice)
                    manual_skip=False
                    if expedition and previous!=SECRET_WORLD and journey.current==SECRET_WORLD:
                        expedition.event('Astral passage revealed — secret world unlocked','rare')
                        print('MAZE SECRET: observatory unlocked by rare discovery',flush=True)
                    renderer.set_theme(journey.current)
                    atmosphere=Atmosphere(journey.current,seed,dynamic)
                    maze,tour=restart_maze(args.size,args.size,seed,args.mode,journey.current)
                    if expedition:
                        expedition.begin(maze,tour,journey.current,seed)
                        if poll:
                            poll.begin(journey.current,expedition.chapter)
                            if poll.options:
                                print('MAZE POLL: '+', '.join(poll.options),flush=True)
                    wanderer=plan_encounter(tour,seed,journey.current) if expedition and not args.no_encounters else None
                    witnessed=False
                    renderer.set_maze(maze,tour.path[-1],seed,expedition.relics if expedition else None)
                    if sound:
                        sound.change(journey.current)
                    print(f"MAZE PASSAGE: {journey.current} seed={seed}",flush=True)
            if sound:
                sound.update(tour.distance_traveled,passage.opacity,passage.phase=='walk',paused)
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
                    state=expedition.snapshot(tour,passage.phase,paused)
                    state['poll']=poll.snapshot() if poll else None
                    if state['poll'] and chat_bridge:
                        state['poll']['connected']=chat_bridge.connected.is_set()
                    if highlights:
                        state['highlights']=highlights.snapshot()
                    spectator.publish(state)
                    publish_elapsed=0.
            x,y,z=tour.world_position
            camera.follow((x,z),tour.yaw,y)
            pose=wanderer.pose(tour) if wanderer and passage.phase=='walk' else None
            threshold=isinstance(wanderer,ThresholdApparition)
            renderer.render(passage.opacity,encounter=pose,atmosphere=atmosphere.sample(),threshold=threshold)
            if pose and pose[2]>=.6:
                if not witnessed:
                    witnessed=True
                    expedition.event('An impossible doorway appeared ahead' if threshold else 'A silent wanderer appeared ahead','encounter')
                    print('MAZE ENCOUNTER: impossible doorway presented' if threshold else 'MAZE ENCOUNTER: silent wanderer presented',flush=True)
                if args.encounter_capture and not encounter_captured:
                    glFinish()
                    glPixelStorei(GL_PACK_ALIGNMENT,1)
                    pixels=glReadPixels(0,0,width,height,GL_RGB,GL_UNSIGNED_BYTE)
                    save_frame_capture(pygame, pixels, (width, height), args.encounter_capture)
                    encounter_captured=True
            frame += 1
            if args.frames and frame >= args.frames:
                if args.encounter_capture and not encounter_captured:
                    raise RuntimeError('No visible encounter captured in rehearsal')
                glFinish()
                if glGetError() != GL_NO_ERROR:
                    raise RuntimeError("OpenGL smoke test reported an error")
                if args.capture:
                    glPixelStorei(GL_PACK_ALIGNMENT,1)
                    pixels=glReadPixels(0,0,width,height,GL_RGB,GL_UNSIGNED_BYTE)
                    save_frame_capture(pygame, pixels, (width, height), args.capture)
                print(f"MAZE SMOKE PASS: {frame} frames, {width}x{height}")
                break
            pygame.display.flip()
    finally:
        if highlights:
            highlights.close()
        if chat_bridge:
            chat_bridge.close()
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
