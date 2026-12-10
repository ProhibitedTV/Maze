# Maze

A recreation of the classic Windows 95 3D Maze screensaver with an autonomous corridor tour, original repository brick and sky textures, and a foundation for future visual improvements.

## Gameplay screenshots

Actual in-game captures from the OpenGL renderer. In Journey mode, each completed maze leads to a different world.

![A train alongside the tiled underground platform](docs/screenshots/transit.jpg)

*Underground Transit*

| Poolrooms | Bamboo Forest | Jungle |
| :---: | :---: | :---: |
| [![Turquoise water and ceramic tile inside the Poolrooms](docs/screenshots/poolrooms.jpg)](docs/screenshots/poolrooms.jpg) | [![A trail between dense stands of bamboo](docs/screenshots/bamboo-forest.jpg)](docs/screenshots/bamboo-forest.jpg) | [![Sunlit jungle canopy above a corridor of broad leaves](docs/screenshots/jungle-canopy.jpg)](docs/screenshots/jungle-canopy.jpg) |

## Run

Requires Python 3.11 or 3.12 and an OpenGL 3.3 compatibility context (desktop graphics drivers). From the repository:

```sh
python -m pip install -r requirements.txt
python main.py
```

Space pauses/resumes; R generates another maze; Escape closes the window. Use `--fullscreen`, `--seed 95`, or `--size 41` (odd 5–201). The default explorer discovers corridors, remembers visited cells and physically backtracks from dead ends. Use `--mode direct` for the shortest route. Both turn at cell centers and start another maze after completion. `--theme twilight` uses cooler brick and floor tones, subdued sky and distance fog; the default classic palette remains unchanged. It is a standalone application, not yet a Windows .scr installer.

For a native 1080p window, run:

```sh
python main.py --theme library --seed 95 --window-size 1920x1080
```

Without the option, Maze uses its existing 1280x720 default. The size is
`WIDTHxHEIGHT` in pixels (width 64–7680, height 64–4320), and applies to
windowed play and finite frame captures. Do not combine it with
`--fullscreen`. For native OBS Window Capture, use `--window-size` here rather
than simply scaling a smaller Maze source in OBS. The separate
`benchmark_render.py` still takes its own `--width` and `--height` options.

## Tests and native evidence

In VS Code, open the Maze folder, select a Python 3.11 or 3.12 interpreter with
the Python extension, and install both `requirements.txt` and
`requirements-stream.txt` into it (the tests mock the stream adapters). Then use
**Tasks: Run Task** to choose **Maze: Unit tests** or **Maze: Silent Library
capture (seed 95)**. The capture opens an OpenGL window, writes a repeatable PNG
to `artifacts/vscode/library-seed-95.png`, and exits. It does not connect to chat,
OBS, or a live stream. Use the unit-test task if you're already using the GPU
for another job.

```sh
python -m unittest discover -s tests
python main.py --seed 95 --frames 120 --capture maze.png
```

On WSL with WSLg, if Pygame opens a window but PyOpenGL reports no valid
context, use the X11/GLX software path for this one silent QA capture.
From the Maze folder in a WSL terminal with its Python environment active:

```sh
PYOPENGL_PLATFORM=glx SDL_VIDEODRIVER=x11 SDL_VIDEO_X11_FORCE_EGL=0 \
LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=2 SDL_AUDIODRIVER=dummy \
python main.py --theme library --seed 95 --frames 120 --fixed-step \
  --silent --capture artifacts/wsl/library-seed-95.png
```

Expect a 1280×720 PNG and a 120-frame success line. This exercises the
renderer without using the GPU; it is not RTX timing evidence.

Hosted CI runs topology, path, timing and camera checks, then renders real frames under Mesa/Xvfb and uploads the PNG. Software-rendered evidence is not a benchmark of GPU performance. Existing textures are preserved as supplied; original provenance/redistribution rights have not been independently established.

## The endless labyrinth

`--theme sanctuary` adds a warm amber palette, brass-and-stone threshold gates and an inlaid destination seal. Gates are seeded, spaced, and restricted to straight corridor cells; a checked 0.60 m central strip remains clear. `--theme journey` cycles Classic → Twilight → Sanctuary → Backrooms → Overgrowth → Poolrooms → Hotel → Mall → Tower → Transit → Grand Hotel → Jungle → Redwood Forest → Desert → Alpine → Cypress Swamp → Bamboo Forest → Library with each completed maze. The destination holds for a moment, then a smooth fade to black hides the geometry swap; manual R also fades. The fixed-step frame capture mode is only available with `--frames`, for reproducible native review. These are original geometry details, not new sourced texture assets.

### The Backrooms

`--theme backrooms` is a distinct enclosed office labyrinth, not a brick color swap. Seeded 3×3 chambers introduce loops while retaining the original connected grid and outer boundary. The original generated wallpaper and carpet tiles require no downloads. Suspended ceiling tiles, fluorescent panels and static corridor-aware light pools replace the open sky. The route uses the same collision-free cardinal tour, with fixtures above the eye-level walking volume. Lighting is vertex-colored, not physically simulated; it adds no per-frame light evaluation.

## Environmental soundscapes

Optional reviewed local WAV bank: world-specific environmental loops and alternating footstep recordings for stone, carpet and earth. Footsteps follow traveled distance; stationary turns do not add distance. The ambience fades with the existing world transition. No runtime generation or oscillator fallback. Missing assets or unavailable audio devices remain silent. Use `--silent`, `--volume 0.5` or `--audio-dir /path/to/bank` (or MAZE_AUDIO_DIR).

The offline authoring script adapts the locally exercised Rainline Stable Audio workflow. It requires the existing cached Stable Audio environment, ffmpeg, and an idle GPU; it does not install or download models. On Anubis, from the Maze checkout in Windows CMD, after stopping the game, Ollama and other GPU jobs:

```cmd
wsl -u anubis -- /home/anubis/stable-audio-3-anubis/.venv/bin/python maze_audio.py sfx --idle-confirmed
```

Listen to every mastered WAV (not the raw files) in artifacts/audio-candidates/take-1, confirm usage rights, then run:

```cmd
python maze_audio.py approve --listened --rights-checked
python main.py --theme journey
```

The candidate bank is not checked into Git. The shared Anubis audio lock does not cover every graphics job; operator must stop other GPU work first. No actual sound assets are included until generated and reviewed.

### Poolrooms

Use `--theme poolrooms` to explore an original liminal indoor pool complex, also included in Journey rotation and audience polls. Connected chamber interiors have shallow recessed basins, ceramic grout, tall tiled walls, broad luminous ceiling panels and a moving translucent turquoise water surface. Narrow corridors remain dry; the existing grid tour wades through shallow basins without changing its collision or camera rules. Water now samples a half-resolution mirrored render of the real tiled architecture, clipped at the water plane, with gentle shader ripple distortion and viewing-angle-dependent reflectivity. The translucent surface preserves underlying tiles and relics. A separate additive shader projects slowly shifting caustic-like light networks onto submerged tiles and basin edges only; above-water walls and dry corridors remain unchanged. This is a procedural visual approximation, not physically solved light transport. Use `--no-pool-caustics` to disable that pass independently. This is planar reflection, not ray tracing, physical refraction or fluid physics. Use `--no-pool-reflections` for the original inexpensive animated surface; unsupported reflection initialization also falls back. Only Poolrooms renders the additional scene pass. The optional reviewed pool ambience is a new audio cue; footsteps are intentionally silent in this world until a suitable wet/dry contact bank exists. The original five-world archive milestone is preserved; Still Waters records Poolrooms clears separately.

### Endless Hotel

Use `--theme hotel` for an original enclosed hotel labyrinth with patterned burgundy carpet, warm striped wallpaper, recessed guest-room fronts, brass plates and luminous wall sconces. Doors are shallow decorative geometry (not enterable); they never change route topology. Seeded door placement is capped at 1,200 fixtures, with warm slow atmosphere and optional reviewed hotel room tone. Existing carpet footsteps are reused. The Late Checkout milestone records a completed hotel chapter.

### Dead Mall

Use `--theme mall` for an original deserted shopping complex with a seeded three-cell-wide main concourse, larger atriums, tall ceilings, terrazzo tiles, pastel storefront fascia, dark display windows, metal shutters and broad ceiling lights. Storefronts are decorative wall-bound geometry, not functioning stores or glass reflections. No real brands are depicted. The concourse and atriums carve only interior walls of the connected maze, keeping all original routes and the sealed boundary. The seed caps the number of shops at 512; walking geometry stays clear. The After Hours archive milestone, audience choice and optional reviewed mall ambience are integrated. Existing stone footsteps are reused.

### Multi-level stairwell (Tower)

Use `--theme tower` for two independently seeded labyrinth floors connected by a real stair flight with horizontal treads and risers. The second floor sits 2.8 m above the first and is offset 6 m in depth to meet the stair landing (normal-size footprints overlap; the smallest test grids do not). Camera elevation changes continuously, and route distance includes the incline. Both floors must be traversed to clear the chapter. The archive retains its existing coordinate schema using a sealed navigation atlas; the overlay identifies the active floor or stairwell and displays the atlas as a schematic rather than a literal architectural plan. Existing single-level worlds, seed layouts and archive entries are unchanged. The Tower is included in Journey and voting; Upper Landing marks its completion. Wanderer sightings are disabled in this destination until physical multi-level sightline validation exists. The first implementation has two floors, one staircase, no elevators, and no dynamic physics.

### Underground transit

`--theme transit` opens a deserted underground station with a continuous three-cell-wide platform, a recessed scenic track bed beyond the sealed navigation boundary, steel rails and sleepers, tactile edge markings, tiled service corridors, fictional LINE 07 station signs and overhead strip lights. Track scenery is not a navigable route; all original maze cells remain accessible. A seeded scenic train passes through the recessed track bed: up to three reusable cars with windows, closed doors, metal body panels, wheel assemblies and marker lights. The train is clipped at station ends, never enters the navigable grid and does not stop for passengers. Motion uses simulation time, pauses with the explorer, and repeats every 120 seconds; `--no-transit-trains` disables it. No real branding or platform announcements are included. Transit enters Journey rotation and audience voting, and adds the Last Train archive milestone. A new optional ambience cue is specified but not generated.

### Architectural detail

Tower has original textured concrete, fine surface pits and panel seams, ribbed anti-slip stair treads, contrasting nosings and wall-side metal handrails. The new rails occupy only the outer wall margin, with a clear central walking strip. Mall has contrasting architectural fascia and base trim; Hotel has wood baseboards and crown bands; Poolrooms has ceramic glaze variation, bevel highlights and teal wall bands. All details are static mesh or texture data, with no additional per-frame scene passes. Material lighting is stylized, not a full PBR pipeline. Existing native captures exercise each enhanced world.

### Interior contact shadows

Backrooms, Hotel, Mall, Poolrooms and Tower use a restrained screen-space contact occlusion pass on opaque geometry. It reconstructs view-space positions from a GPU-only depth copy and estimates near-surface occlusion with eight neighboring samples. Classic and outdoor worlds are unchanged. It runs before translucent water and encounters, not inside the reflected scene buffer. It is an approximation, not ray tracing or physically accurate cast shadows. Use `--no-contact-shadows` to disable the pass; unsupported initialization falls back automatically. No CPU pixel readback or extra geometry pass is required.

### Subtle highlight bloom

Interior worlds and the Observatory use a restrained LDR highlight bloom pass. Bright pixels are extracted at quarter resolution, blurred in two separable passes, and added back before the passage fade. Classic, Twilight, Sanctuary and Overgrowth are unchanged. The effect uses GPU-only copies and no additional geometry render; it is not HDR exposure, physical light scattering or volumetric illumination. Use `--no-bloom` to disable it. Shader or framebuffer initialization failure falls back to the original scene.

### Local atmospheric light shafts

Backrooms, Mall and Poolrooms include subtle depth-clipped light scattering underneath their existing ceiling fixtures. A bounded search chooses up to four nearby fixtures, and the shader integrates six density samples within each fixture's cell-local light volume. Fog density affects intensity; failing Backrooms lamps dim their own scattering. Opaque scene depth clips the ray, and volumes stay within open cells. This is a restrained local scattering approximation, not shadow-mapped global volumetric lighting; reflections do not include the scattering pass. Classic and other worlds are unchanged. Use `--no-light-shafts` to disable it; unsupported initialization falls back. No additional geometry render or CPU pixel readback is required.

### Dynamic atmosphere

Broadcasts automatically enable slow seeded fog and sky changes, plus gentle ambient dimming. Twilight and Overgrowth develop rolling haze, Sanctuary varies its warmth in brightness, Backrooms has slow illumination dips, and the Observatory shifts between brighter and dimmer celestial haze. Classic is unchanged. Backrooms also selects a bounded subset of fluorescent fixtures with independent smooth failure cycles and corridor-local surface dimming. Working fixtures retain their own light pools. This is a depth-tested surface darkening pass, not physical lighting, volumetrics or new weather particles. All cycles are smooth (the shortest full cycle is 20 seconds), seeded by the maze, pause with exploration and reset behind the passage fade. No mesh rebuilds or new textures. Use `--dynamic-atmosphere` outside broadcast mode or `--no-dynamic-atmosphere` for the original static palettes. Existing environmental sound remains independent.

### Overgrowth

`--theme overgrowth` is a ruined open-air garden. Original mottled moss stone and earth textures, seeded climbing vines with individual pointed leaves, capped masonry and faceted tree crowns create a different silhouette. Vines occupy the outer 0.14 m wall margin; trees are rooted in existing solid cells and foliage clears walking height. The static geometry has explicit caps for larger mazes. Adds an optional reviewed woodland bed and earth footsteps to the offline audio plan. No external art is required for the new materials; these are stylized original assets, not photorealistic scans.

## Live expedition / OBS

Run `python main.py --theme journey --broadcast`. Add a transparent 1280×720 OBS Browser Source at `http://127.0.0.1:8766/` above the game capture. The overlay shows only locally observed visited cells, cumulative distance, completed mazes, dead ends and a bounded discovery journal. Seeded floor glyphs are visible in-world and only recorded when the explorer physically reaches their cell. Rare relics are not promised in every maze. Normal screensaver mode remains clean and HUD-free. The read-only HTTP server listens on loopback only, exposes no files or credentials and accepts no viewer commands. No Twitch integration yet; manual OBS configuration is required. `--overlay-port` changes the port.

### Persistent expedition archive

Normal broadcast runs now keep a local SQLite archive under data/expedition.sqlite3, ignored by Git. Use --archive to choose another file, or --no-archive for a temporary session. Finite --frames rehearsals do not write an archive unless an explicit --archive path is supplied. The lifetime overlay displays distinct relics, rare finds, cleared worlds and milestone progress. Relic visits count every physical discovery in a run; the unique collection deduplicates by world, seed, dimensions and cell even when replaying a seed. Checkpoints are transactional, on journal changes, at five-second intervals and at normal exit. An abrupt kill may lose up to the last checkpoint; this saves accomplishments, not the exact camera position or active maze. SQLite files are private local data and are not served over HTTP. If archive initialization or checkpointing fails, the stream continues without persistence and hides lifetime statistics. Back up the database after exiting the application.

### Secret world: Astral Observatory

In `--theme journey --broadcast`, reaching a rare Astral Fragment and then actually completing that labyrinth unlocks a detour into an original open-air marble observatory with a generated star field, brass armillary rings, chambers and a celestial destination seal. A rare find alone does not skip the maze. Manual restarts cannot unlock the detour; secret worlds do not recursively trigger themselves. The next ordinary world follows the detour, preserving the normal rotation. `--no-secret-worlds` disables detours, and `--theme observatory` previews it directly. The archive keeps ordinary World Traveler requirements unchanged and adds a Beyond the Stars milestone for an Observatory clear. An optional reviewed ambient recording is added to the authoring plan. Geometry is stylized and the star field is fictional, not a scientific sky map.

### Audience world polls

Start `python main.py --theme journey --broadcast --audience-polls`. The OBS overlay offers three ordinary destinations each chapter. Run a poll using your stream's own moderation tools, then focus the Maze window and press 1, 2 or 3 to record the winning option (0 clears it). No automatic vote counts or Twitch credentials are used. The game honors the choice only after a completed labyrinth; a manual R skip discards it. A rare Observatory detour takes priority, retaining the chosen ordinary world for the return. No poll is shown inside the Observatory. Without a selection the normal rotation continues. No control endpoint was added to the local read-only spectator server. This is operator-mediated voting, not a Twitch API integration.

### Mysterious encounters

Broadcast mode can present a silent hooded wanderer in a seeded subset of mazes. The figure is placed only on a verified straight segment of the actual route, remains depth-tested against architecture, and dissolves before the explorer reaches it. At most one appearance per maze; not every maze has a suitable sightline. The field journal records a rendered presentation, not whether a human viewer noticed it. The figure is stylized geometry, not an autonomous character or a collision obstacle. Use --no-encounters for a purely peaceful broadcast. The finite rehearsal option --encounter-capture PATH writes a real frame while the figure is visible and fails if none was captured.

### Twitch, YouTube Live and Kick chat voting

The game supports cross-platform chat voting through the local Streamer.bot WebSocket server. Streamer.bot manages all platform accounts, authentication and chat connections; Maze does not broadcast video, store platform tokens, write to chat, subscribe to donations or open a public control endpoint.

1. Install [Streamer.bot](https://streamer.bot/) and connect the platform account(s) there.
2. In Servers/Clients > WebSocket Server, use address 127.0.0.1, port 8080, endpoint /, and enable Authentication and Enforce with a local password. Start the server. Do not forward either port through your router.
3. Install the optional client in the same Python environment as Maze:

```cmd
python -m pip install -r requirements-stream.txt
```

4. Set the environment variable MAZE_CHAT_PASSWORD privately in your launch environment (not in Git, OBS, a stream-visible terminal or a saved command transcript). It is only the local WebSocket password, not a platform token.
5. Launch:

```cmd
python main.py --theme journey --broadcast --audience-polls --chat-votes
```

6. Add the existing browser source http://127.0.0.1:8766/ in OBS. Viewers type the chapter-specific command shown on the overlay, e.g. !maze 1 2 for choice two in chapter one.

Votes are accepted from Twitch.ChatMessage, YouTube.Message and Kick.ChatMessage as documented by Streamer.bot. One accepted vote per platform account per chapter; accounts on separate platforms are not linked. No raw user IDs or chat messages are stored, logged or exposed to OBS. The first vote wins for each account, not the last. A unique plurality selects the next ordinary world after a real completion; ties and zero votes use the normal rotation. Operator keys 1/2/3 override the result, and 0 clears that override. Manual skips discard votes. A rare Observatory detour preserves the winning destination for its return. Secret chapters do not have polls. Disconnects retain accepted votes, retry automatically and display offline status; no fake counts.

This integration targets the documented Streamer.bot protocol; live account connections and platform-specific permissions must be validated locally. In particular Kick event delivery may be delayed by its platform. No platform SDK or payment functionality is included. OBS is responsible for stream encoding and distribution; use the platform's approved streaming setup. The default game remains offline without --chat-votes.

References: [server configuration](https://docs.streamer.bot/api/websocket/guide/configuration), [authentication](https://docs.streamer.bot/api/websocket/guide/authentication), [subscriptions](https://docs.streamer.bot/api/websocket/requests), [Twitch](https://docs.streamer.bot/api/websocket/events/twitch/chat-message), [YouTube](https://docs.streamer.bot/api/websocket/events/youtube/message), [Kick](https://docs.streamer.bot/api/websocket/events/kick/chat-message).

### Automatic OBS highlights

Optional `--obs-highlights` requests a replay-buffer save after a rare Astral Fragment, Observatory unlock, or rendered Wanderer encounter. Configure OBS with an authenticated local WebSocket server (default port 4455), a game-only capture scene, and a replay buffer of at least 30 seconds. Start the buffer yourself. Set MAZE_OBS_PASSWORD privately in the launch environment, install requirements-stream.txt, and run:

```cmd
python main.py --theme journey --broadcast --audience-polls --chat-votes --obs-highlights
```

Chat voting is optional. Maze waits four seconds after the event to capture its aftermath, checks that the buffer is active, and sends SaveReplayBuffer using OBS WebSocket 5.x. It never starts or stops streaming, recording or replay buffering, changes scenes, uploads clips, or reads saved media paths. Only one pending highlight is allowed; saves are separated by at least 45 seconds. No retries after an uncertain response, and unavailable OBS does not stop exploration. A successful request is counted as accepted, not proof of a completed file write. The local state includes aggregate accepted/skipped counts and status, not paths or credentials. Finite render rehearsals cannot enable this feature. Stop the game to cancel unsent pending saves. Verify the OBS scene captures only intended game/audio content before enabling; review saved videos before publishing. See the [OBS WebSocket protocol](https://github.com/obsproject/obs-websocket/blob/master/docs/generated/protocol.md).

The broadcast overlay shows highlight request status and aggregate accepted/unsuccessful requests when enabled. Accepted means OBS acknowledged the request, not that a media file was verified. The indicator disappears when the local feed is unavailable.

### Community expeditions and feed freshness

The session-local board tracks real clears (3), relic discoveries (5) and distance (300 m) per cooperative round. Once all three goals are met, the journal celebrates and a new round starts from the observed totals. Manual skips do not count as clears; session restart resets the board. A monotonic five-second publish deadline makes `/state` return HTTP 503 before the first update or when the game loop stalls, even if the HTTP thread still responds. Paused games continue publishing. The overlay hides stale map, archive, vote, highlight and community panels, times out unresponsive fetches, and restores them on fresh state. No external endpoints or viewer identity storage are added.

### Viewer onboarding and standby

The OBS overlay explains the expedition, shows current floor and cooperative progress, highlights a uniquely leading connected chat vote, and presents a brief world-entry card on a real chapter change. Ties and disconnected voting do not show a leader. On feed loss the overlay shows a full-frame standby screen and hides stale data; a fresh connection restores live panels without replaying an old chapter announcement. The standalone `obs-standby.html` may also be used as an OBS local browser source before starting the game. No streaming settings are modified automatically.

### Local rendering performance benchmark

Run `python benchmark_render.py --theme all --quality compare --width 1920 --height 1080 --expect-renderer "RTX 3060" --json artifacts/render-benchmark.json` on the target GPU when no live capture or other GPU-heavy job is running. Change or omit the renderer check for other targets. A mismatch (including a software fallback such as llvmpipe) aborts before timing and does not write a report; use a new output path for each hardware run. It compares the same deterministic camera route at the same simulation times, with optional postprocessing and water optics disabled versus full quality. Reports median, p95, p99 and worst render-completion times, samples exceeding the 16.67 ms rendering budget, geometry build time, driver and shader fallbacks. Timings include CPU submission and GPU completion, not presentation, vsync, OBS, audio or full application overhead. They are not a live-stream FPS guarantee. The benchmark uses no broadcast, archive, network or audio services. The JSON stays local unless explicitly shared. CI performs only a small functional smoke, never a hardware-performance gate.

### Polished mall terrazzo

The Mall uses a half-resolution planar reflection of existing architecture, filtered for stone roughness and composited only on depth-matched floor polygons. Grazing-angle reflectivity and grout attenuation preserve the original terrazzo; this is not animated water or a mirror finish. Destination markings, relics, walls and storefronts remain opaque. The reflection buffer is shared with Poolrooms, and the performance benchmark compares this effect on/off. `--no-mall-reflections` restores matte terrazzo; failed initialization also falls back. Only the active reflective world incurs an extra geometry render.

### Impossible doorway sightings

In Backrooms, Hotel, Mall and Transit, a small subset of seeds without a Wanderer can present an ephemeral, luminous doorway ahead on a verified straight route. It fades before the explorer reaches it; it is decorative, not a portal, and does not unlock the Observatory. Journal and highlight requests use the existing encounter event only when the visible pose reaches its acceptance opacity. Both initial and subsequent multi-level chapters disable atlas-space apparitions. `--no-encounters` disables both kinds. The original Wanderer seed distribution is unchanged.

### Architectural material relief

Interior ceramic, concrete, anti-slip treads, terrazzo, carpet and wallpaper now receive original periodic height fields and precomputed tangent-space normal-derived shading. Recessed grout, pores, ribs and woven fibers add subtle directional microdetail while preserving the existing colors. The effect is baked into mipmapped textures once at initialization: no extra geometry, per-frame shader passes or runtime PBR lighting. Classic's original brick and sky textures are untouched. `--no-material-relief` restores the original interior textures.

### Grand Hotel

`--theme grandhotel` is a separate two-floor destination sharing the validated Tower navigation atlas and continuous staircase. Guest corridors use warm wallpaper, patterned carpet, numbered wood doors, warm ceiling fixtures and a closed decorative elevator front on each floor. Service stairs retain the concrete treads and handrails. Every front attaches to a solid wall, never crossing the route; both floors must be explored to reach the exit. Floor indicators, relics, audience voting, the Grand Checkout milestone and optional reviewed ambience are integrated. Existing Hotel and Tower layouts are preserved. Elevators are decorative, not transport. Footsteps use the hotel carpet cue for the chapter, including the stairwell.

### Environment identities

Twilight, Sanctuary, Overgrowth and Observatory have distinct original 2048×1024 spherical panoramas: cool dusk and moon, amber sunset, overcast woodland and a fictional deep-sky star field. Layered continuous directional noise produces clouds without a longitude seam; panoramas are generated lazily and cached, with no additional sky draw pass. Classic retains its original 1995 sky. Interior zones vary floor and wall tint and fixture color across seeded five-cell regions in Backrooms, Poolrooms, Hotel, Mall and Transit. Wider Hotel/Mall cells have raised ceiling bays with closed vertical transitions; the Mall's original light plane is preserved beneath suspended housings. No navigation or archive coordinates change. `--no-environment-detail` restores the former skies and interior treatment. Lighting remains stylized and the sky is procedural, not a photographed HDRI.

The outdoor material pass adds original blue-gray masonry in Twilight and warm sandstone-style masonry in Sanctuary, subtle wall coping, and baked vertical/directional wall shading keyed to the corresponding sky. Overgrowth and Observatory also receive sky-matched wall gradients. Classic is unchanged. The additional detail is static, not a physical sun-shadow simulation.

### Jungle trails

`--theme jungle` is a natural outdoor labyrinth: dirt and leaf-litter trails, glades, continuous uneven leaf-textured vegetation banks instead of brick walls, individually folded fern leaflets, textured tapered tree trunks and elevated layered tropical foliage. Three seeded regional palettes vary the understory; a distinct humid tropical sky and dynamic mist complement the canopy. The original maze graph is connected, with only bounded glade carving. Detailed fern and tree counts are capped at 680 and 160; the inexpensive bank geometry covers all trail boundaries. Ferns stay within the outer 0.14 m of a trail, and overhanging canopy stays above 1.85 m. No transparent foliage or dynamic collision. Earth footsteps, optional reviewed jungle ambience, voting, benchmark and Deep Canopy archive milestone are integrated. This is original stylized vegetation, not scanned botanical assets. Existing worlds are unchanged.

### Redwood forest

`--theme redwood` adds a cool misty woodland with tall tapered reddish trunks, original deeply ridged bark, needle litter, low textured brush, detailed fern margins and high irregular needle sprays. Tree heights range 5.2–9.8 m in the stylized maze scale. The connected trail and glade topology is shared with Jungle, but tall trunks and lower understory create a distinct silhouette. A separate cool forest panorama and atmosphere, Among Giants achievement, audience voting, earth footsteps and optional reviewed ambience are integrated. Up to 180 detailed trees and 420 ferns, opaque geometry, no new physics. Both forest worlds now close visible joins between vegetation banks with solid-cell foliage volumes. No botanical scans or real-scale redwood reconstruction.

### Desert canyons

`--theme desert` is an open-air sandstone trail maze with warm dusty sand, stratified rock faces, irregular shared-corner cliff tops, bounded tapered spires, connected glades and an original golden desert panorama. Solid cells define the canyon walls; rock caps share corners and all spires remain inside solid cells. No new collision mechanism or transparent geometry. A distinct atmospheric profile, earth footsteps, optional reviewed desert ambience, Beyond the Dunes milestone, audience voting and benchmark are integrated. Original stylized geology, not a terrain scan.

### Alpine wilderness

`--theme alpine` adds snowy connected trails, shared-corner snowbanks, granite outcrops, snow-covered conifers and three distant mountain ridges in a spherical winter sky. Up to 144 pines and 160 boulders; low boughs stay inside solid cells and higher boughs clear 1.85 m of headroom. Includes dynamic haze, voting, Above the Treeline achievement, benchmark and optional winter ambience. Earth footsteps are reused until snow recordings exist; no snow physics or photographed mountains.

### Cypress swamp

`--theme swamp` replaces the solid-cell walls with dark shallow water and dry continuous wooden boardwalks along the connected maze graph. Original wood planks, supporting posts, tapered cypress trunks, buttress roots, high hanging moss, reeds, and a muted wetland panorama create a distinct outdoor world. The existing half-resolution planar reflection pass now supports the swamp plane, mirrored sky, dark water tint and animated ripples; `--no-pool-reflections` also disables swamp reflections. The texture-only fallback remains available. No swimming, collision changes or transparent foliage. Up to 144 trees and 520 reed clusters. Includes Through the Wetlands milestone, audience voting, benchmark, optional reviewed wood steps and swamp ambience. No audio clips are generated automatically.

### Bamboo forest

`--theme bamboo` adds dense jointed green culms, narrow elevated leaf sprays, leaf-litter trails, low undergrowth and baked canopy-filtered ground shading. Up to 420 clumps, 1,680 culms and 840 leaf groups, with opaque static geometry and clear walking routes. Includes Whispering Grove achievement, voting, benchmark and optional reviewed ambience. Original stylized vegetation.

### Endless library

`--theme library` adds recessed full-height bookcases, original packed-book textures and raised book spines, parquet flooring, tall reading bays and brass ceiling fixtures. The connected glade graph creates wider reading alcoves; static shelf detail is bounded and does not project into the navigation corridor. No sky; warm interior fog, localized contact shading and bloom, Last Page achievement, audience voting, benchmark and optional reviewed room tone and wood footsteps. Original stylized books and architecture. Up to 192 tall reading bays nearest the entrance feature shallow domical plaster vaults with diagonal timber ribs and extended brass fixture supports. The vault edges meet the original ceiling height, and the geometry is compiled with the static scene without additional render passes. These are individual vaulted bays, not a connected second floor.
