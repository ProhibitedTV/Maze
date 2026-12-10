"""Compatibility-profile renderer: static exposed wall faces and rotating sky."""
import ctypes
from pathlib import Path
import pygame
import numpy as np
from OpenGL.GL import *
from shaders import create_shader_program
from landmarks import plan_thresholds, threshold_boxes
from liminal import CEILING_HEIGHT,LAMP_BOTTOM,light_plan,wallpaper_pixels,carpet_pixels
import math
from overgrowth import plan_vines,vine_mesh,stone_pixels,ground_pixels,courtyard_trees
from expedition import RELICS
from atmosphere import NEUTRAL
from contact_shadows import ContactShadows,INTERIORS
from interior_bloom import InteriorBloom
from material_relief import relief_pixels
from environment_skies import panorama,SKIES
from desert import rock_faces,rock_caps,outcrops,sandstone_pixels,sand_pixels
from swamp import WATER as SWAMP_WATER,BED as SWAMP_BED,water_cells,boardwalk_cells,plan_trees as swamp_trees,root_mesh as swamp_roots,crown_mesh as swamp_crown,reed_mesh,wood_pixels,swamp_ripples
from library_world import (CEILING as LIB_CEILING,ceiling_plan as library_ceiling,
                           fixture_cells,fixture_pool,case_kind,detailed_faces,books,
                           parquet_pixels,case_atlas_pixels,case_uv,has_raised_books,
                           vault_cells,detailed_vault_quads,VAULT_RISE,VAULT_STEPS,vault_plaster_color,
                           transition_arches,transition_arch_quads)
from bamboo import plan_culms,culm_quads,leaves as bamboo_leaves,ground_pixels as bamboo_ground,dapple,MAX_LEAF_SPRAYS
from alpine import bank_caps,bank_faces,plan_pines,pine_mesh,boulders,snow_pixels,granite_pixels,mountain_panorama
from redwood import plan_forest,brush_height,crown_mesh,forest_floor_pixels,redwood_bark_pixels
from jungle import (boundary_faces,region as jungle_region,edge_height,plan_plants,fern_mesh,canopy_mesh,trail_pixels,foliage_pixels,bark_pixels)
from outdoor_materials import wall_light,masonry_pixels
from environment_zones import zone,tint,ceiling_heights,ceiling_steps,zone_index,textile_variant
from light_shafts import LightShafts
from lamp_atmosphere import failing_lamps,MAX_PANEL_DIM,MAX_POOL_DIM
from transit_train import train_positions,CAR_LENGTH,CAR_WIDTH,TRACK_CENTER
from transit import CEILING as TRANSIT_CEILING,TRACK_FLOOR,TRACK_BACK,PLATFORM_EDGE,RAIL_Z,track_opening,station_signs,sign_pixels
from tower import TowerLayout,HEADROOM,TREADS,RISE
from grandhotel import hotel_fronts
from architectural_materials import concrete_pixels,tread_pixels,wall_faces,rail_spans
from mall import CEILING as MALL_CEILING, PALETTES as MALL_PALETTES, storefronts, terrazzo_pixels
from hotel import CEILING as HOTEL_CEILING, door_plan, carpet_pixels as hotel_carpet_pixels, wallpaper_pixels as hotel_wallpaper_pixels
from poolrooms import CEILING,BASIN,WATER,wet_cells,tile_pixels,water_pixels,reflection_matrix,caustic_faces
from astral import sky_pixels,marble_pixels,monuments,armillary_rings

ROOT = Path(__file__).resolve().parent

# Material palettes preserve original textures; twilight adds depth fog and cool masonry.
THEMES = {
    'classic': {'floor': ((.23,.24,.25),(.30,.31,.32)), 'wall': (1.,1.,1.), 'fog': None, 'sky': 1.0},
    'twilight': {'floor': ((.12,.16,.19),(.17,.21,.24)), 'wall': (.71,.79,.93), 'fog': (.16,.20,.28), 'sky': .63},
    'sanctuary': {'floor': ((.18,.14,.105),(.24,.20,.15)), 'wall': (.91,.77,.58), 'fog': (.24,.17,.12), 'sky': .78},
    'backrooms': {'floor': ((.65,.60,.46),(.65,.60,.46)), 'wall': (1.,1.,1.), 'fog': (.35,.32,.22), 'sky': 0.},
    'desert': {'floor': ((.90,.78,.58),(.90,.78,.58)), 'wall': (1.,1.,1.), 'fog': (.64,.49,.35), 'sky': .94},
    'swamp': {'floor': ((.70,.65,.52),(.70,.65,.52)), 'wall': (1.,1.,1.), 'fog': (.29,.36,.29), 'sky': .9},
    'library': {'floor': ((.74,.59,.42),(.74,.59,.42)), 'wall': (1.,1.,1.), 'fog': (.24,.17,.11), 'sky': 0.},
    'bamboo': {'floor': ((.82,.85,.66),(.82,.85,.66)), 'wall': (1.,1.,1.), 'fog': (.33,.43,.29), 'sky': .93},
    'alpine': {'floor': ((.90,.92,.96),(.90,.92,.96)), 'wall': (1.,1.,1.), 'fog': (.59,.68,.77), 'sky': 1.},
    'redwood': {'floor': ((.77,.78,.65),(.77,.78,.65)), 'wall': (1.,1.,1.), 'fog': (.38,.43,.39), 'sky': .88},
    'jungle': {'floor': ((.77,.78,.65),(.77,.78,.65)), 'wall': (1.,1.,1.), 'fog': (.27,.37,.29), 'sky': .88},
    'overgrowth': {'floor': ((.43,.48,.34),(.48,.53,.38)), 'wall': (.93,1.,.88), 'fog': (.35,.43,.32), 'sky': .88},
    'transit': {'floor': ((.48,.49,.47),(.48,.49,.47)), 'wall': (1.,1.,1.), 'fog': (.17,.23,.25), 'sky': 0.},
    'grandhotel': {'floor': ((.35,.12,.14),(.35,.12,.14)), 'wall': (1.,1.,1.), 'fog': (.25,.18,.14), 'sky': 0.},
    'tower': {'floor': ((.48,.49,.47),(.48,.49,.47)), 'wall': (1.,1.,1.), 'fog': (.24,.29,.31), 'sky': 0.},
    'mall': {'floor': ((.65,.65,.59),(.65,.65,.59)), 'wall': (1.,1.,1.), 'fog': (.33,.38,.37), 'sky': 0.},
    'hotel': {'floor': ((.35,.12,.14),(.35,.12,.14)), 'wall': (1.,1.,1.), 'fog': (.24,.17,.13), 'sky': 0.},
    'poolrooms': {'floor': ((.65,.80,.78),(.65,.80,.78)), 'wall': (1.,1.,1.), 'fog': (.22,.38,.40), 'sky': 0.},
    'observatory': {'floor': ((.45,.50,.64),(.61,.65,.76)), 'wall': (.70,.77,.93), 'fog': (.07,.10,.18), 'sky': 1.},
}


def load_texture(path, repeat=True):
    image = pygame.image.load(str(path))
    texture = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D,texture)
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR_MIPMAP_LINEAR)
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_REPEAT if repeat else GL_CLAMP_TO_EDGE)
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,*image.get_size(),0,GL_RGBA,GL_UNSIGNED_BYTE,
                 pygame.image.tostring(image,"RGBA",True))
    glGenerateMipmap(GL_TEXTURE_2D)
    return texture


def texture_from_pixels(pixels):
    height,width,_=pixels.shape
    texture=glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D,texture)
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR_MIPMAP_LINEAR)
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_REPEAT)
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGB,width,height,0,GL_RGB,GL_UNSIGNED_BYTE,pixels.tobytes())
    glGenerateMipmap(GL_TEXTURE_2D)
    return texture


class Renderer:
    def __init__(self,camera,width,height,theme='classic',pool_reflections=True,pool_caustics=True,contact_shadows=True,bloom=True,light_shafts=True,transit_trains=True,mall_reflections=True,material_relief=True,environment_detail=True):
        self.camera = camera
        self.environment_detail=environment_detail
        self.environment_skies={}
        self.jungle_textures={}
        self.redwood_textures={}
        self.alpine_textures={}
        self.bamboo_textures={}
        self.library_textures={}
        self.swamp_textures={}
        self.desert_textures={}
        self.environment_seed=0
        self.width,self.height=width,height
        self.pool_reflections=pool_reflections
        self.mall_reflections=mall_reflections
        self.mall_program=0
        self.mall_reflection_failed=False
        self.pool_caustics=pool_caustics
        self.contact_enabled=contact_shadows
        self.contact=ContactShadows(width,height)
        self.bloom_enabled=bloom
        self.bloom=InteriorBloom(width,height)
        self.shafts_enabled=light_shafts
        self.transit_trains=transit_trains
        self.train_width=0
        self.train_seed=0
        self.shafts=LightShafts(width,height)
        self.caustic_program=0
        self.caustic_failed=False
        self.reflection_fbo=self.reflection_color=self.reflection_depth=self.water_program=0
        self.reflection_size=(max(1,width//2),max(1,height//2))
        self.reflection_failed=False
        self.set_theme(theme)
        glViewport(0,0,width,height)
        glEnable(GL_DEPTH_TEST)
        glClearColor(0.12,0.15,0.21,1)
        self.wall_texture = load_texture(ROOT/"textures/bricks.png")
        self.skybox_texture = load_texture(ROOT/"textures/skybox.png",False)
        def material(pixels,kind):
            return texture_from_pixels(relief_pixels(pixels,kind) if material_relief else pixels)
        self.wallpaper_texture=material(wallpaper_pixels(),'wallpaper')
        self.carpet_texture=material(carpet_pixels(),'carpet')
        self.moss_texture=texture_from_pixels(stone_pixels())
        self.garden_texture=texture_from_pixels(ground_pixels())
        self.astral_sky=texture_from_pixels(sky_pixels())
        self.marble_texture=texture_from_pixels(marble_pixels())
        self.mall_floor=material(terrazzo_pixels(),'terrazzo')
        self.transit_sign=texture_from_pixels(sign_pixels())
        self.concrete=material(concrete_pixels(),'concrete')
        self.tread_texture=material(tread_pixels(),'tread')
        self.hotel_carpet=material(hotel_carpet_pixels(),'carpet')
        self.hotel_wallpaper=material(hotel_wallpaper_pixels(),'wallpaper')
        self.outdoor_masonry={}
        if environment_detail:
            for name in ('twilight','sanctuary'):
                self.outdoor_masonry[name]=texture_from_pixels(masonry_pixels(name))
        self.textile_variants={}
        if environment_detail:
            for name,source,kind in (('carpet_texture',carpet_pixels,'carpet'),('wallpaper_texture',wallpaper_pixels,'wallpaper'),('hotel_carpet',hotel_carpet_pixels,'carpet'),('hotel_wallpaper',hotel_wallpaper_pixels,'wallpaper')):
                self.textile_variants[name]=material(textile_variant(source(),kind),kind)
        self.pool_tile=material(tile_pixels(),'ceramic')
        self.pool_water=texture_from_pixels(water_pixels())
        self.program = create_shader_program(ROOT/"shaders/skybox.vert",ROOT/"shaders/skybox.frag")
        # Six complete cube faces; winding isn't used because culling is off.
        corners = [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                   (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
        faces = [(0,1,2,3),(4,7,6,5),(0,4,5,1),(3,2,6,7),(0,3,7,4),(1,5,6,2)]
        vertices = np.array([corners[f[i]] for f in faces for i in (0,1,2,0,2,3)],dtype=np.float32)
        self.vao = glGenVertexArrays(1)
        self.vbo = glGenBuffers(1)
        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER,self.vbo)
        glBufferData(GL_ARRAY_BUFFER,vertices.nbytes,vertices,GL_STATIC_DRAW)
        glVertexAttribPointer(0,3,GL_FLOAT,GL_FALSE,0,ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)
        glBindVertexArray(0)
        glBindBuffer(GL_ARRAY_BUFFER,0)
        self.display_list = glGenLists(1)
        self.water_list=glGenLists(1)
        self.train_list=glGenLists(1)
        self.mall_floor_list=glGenLists(1)
        self.caustic_list=glGenLists(1)
        self.lamp_pools=()

    def sky(self,atmosphere=NEUTRAL,view=None):
        glUseProgram(self.program)
        glDepthMask(GL_FALSE)
        glDepthFunc(GL_LEQUAL)
        glUniformMatrix4fv(glGetUniformLocation(self.program,"projection"),1,GL_FALSE,
                           self.camera.get_projection_matrix().flatten("F"))
        glUniformMatrix4fv(glGetUniformLocation(self.program,"view"),1,GL_FALSE,
                           (self.camera.get_view_matrix_without_translation() if view is None else view).flatten("F"))
        glActiveTexture(GL_TEXTURE0)
        texture=self.astral_sky if self.theme_name=='observatory' else self.skybox_texture
        if (self.environment_detail and self.theme_name in SKIES) or self.theme_name in ('jungle','redwood','desert','alpine','swamp','bamboo'):
            if self.theme_name not in self.environment_skies:
                tex=texture_from_pixels(mountain_panorama() if self.theme_name=='alpine' else panorama(self.theme_name))
                glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE)
                self.environment_skies[self.theme_name]=tex
            texture=self.environment_skies[self.theme_name]
        glBindTexture(GL_TEXTURE_2D,texture)
        glUniform1i(glGetUniformLocation(self.program,"equirectangularMap"),0)
        glUniform1f(glGetUniformLocation(self.program,"brightness"),min(1.0,(1. if (self.environment_detail and self.theme_name in SKIES) or self.theme_name in ('jungle','redwood','desert','alpine','swamp','bamboo') else self.theme["sky"])*atmosphere.sky_multiplier))
        glBindVertexArray(self.vao)
        glDrawArrays(GL_TRIANGLES,0,36)
        glBindVertexArray(0)
        glDepthFunc(GL_LESS)
        glDepthMask(GL_TRUE)
        glUseProgram(0)

    def set_theme(self,theme):
        self.theme_name=theme
        self.theme=THEMES[theme]

    def set_maze(self,maze,end,seed=None,relics=None):
        # Rebuild only on maze changes. Grid and camera use identical cell centers.
        height,width=len(maze),len(maze[0])
        self.environment_seed=seed
        self.shafts.set_maze(maze,self.theme_name,seed)
        if self.theme_name=='transit':
            self.train_width=width
            self.train_seed=seed
            self.build_transit_car()
        if self.theme_name=='mall':
            self.build_mall_floor(maze)
        if self.theme_name=='poolrooms':
            self.build_pool_water(maze)
            self.build_caustics(maze)
        if self.theme_name=='jungle' and not self.jungle_textures:
            self.jungle_textures={name:texture_from_pixels(fn()) for name,fn in (('trail',trail_pixels),('foliage',foliage_pixels),('bark',bark_pixels))}
        if self.theme_name=='redwood' and not self.redwood_textures:
            self.redwood_textures={name:texture_from_pixels(fn()) for name,fn in (('trail',forest_floor_pixels),('foliage',foliage_pixels),('bark',redwood_bark_pixels))}
        if self.theme_name=='desert' and not self.desert_textures:
            self.desert_textures={name:texture_from_pixels(fn()) for name,fn in (('rock',sandstone_pixels),('sand',sand_pixels))}
        if self.theme_name=='alpine' and not self.alpine_textures:
            self.alpine_textures={name:texture_from_pixels(fn()) for name,fn in (('snow',snow_pixels),('granite',granite_pixels),('bark',redwood_bark_pixels))}
        if self.theme_name=='swamp':
            if not self.swamp_textures:
                self.swamp_textures={name:texture_from_pixels(fn()) for name,fn in (('wood',wood_pixels),('bark',bark_pixels),('ripple',swamp_ripples))}
            self.build_swamp_water(maze)
        if self.theme_name=='bamboo' and not self.bamboo_textures:
            self.bamboo_textures={name:texture_from_pixels(fn()) for name,fn in (('ground',bamboo_ground),('brush',foliage_pixels))}
        if self.theme_name=='library' and not self.library_textures:
            self.library_textures={name:texture_from_pixels(fn()) for name,fn in (('floor',parquet_pixels),('cases',case_atlas_pixels))}
        glNewList(self.display_list,GL_COMPILE)
        if self.theme_name=='library':
            self.draw_library(maze,end,seed)
            self.draw_relics(relics or {})
            glEndList()
            return
        if self.theme_name=='bamboo':
            self.draw_bamboo(maze,end,seed)
            self.draw_relics(relics or {})
            glEndList()
            return
        if self.theme_name=='swamp':
            self.draw_swamp(maze,end,seed)
            self.draw_relics(relics or {})
            glEndList()
            return
        if self.theme_name=='alpine':
            self.draw_alpine(maze,end,seed)
            self.draw_relics(relics or {})
            glEndList()
            return
        if self.theme_name=='desert':
            self.draw_desert(maze,end,seed)
            self.draw_relics(relics or {})
            glEndList()
            return
        if self.theme_name=='redwood':
            self.draw_redwood(maze,end,seed)
            self.draw_relics(relics or {})
            glEndList()
            return
        if self.theme_name=='jungle':
            self.draw_jungle(maze,end,seed)
            self.draw_relics(relics or {})
            glEndList()
            return
        if self.theme_name=='transit':
            self.draw_transit(maze,end)
            self.draw_relics(relics or {})
            glEndList()
            return
        if self.theme_name in ('tower','grandhotel'):
            self.draw_tower(maze,end,relics or {},hotel=self.theme_name=='grandhotel',seed=seed)
            glEndList()
            return
        if self.theme_name=='mall':
            self.draw_mall(maze,end,seed)
            self.draw_relics(relics or {})
            glEndList()
            return
        if self.theme_name=='hotel':
            self.draw_hotel(maze,end,seed)
            self.draw_relics(relics or {})
            glEndList()
            return
        if self.theme_name=='poolrooms':
            self.draw_poolrooms(maze,end)
            self.draw_relics(relics or {},wet_cells(maze))
            glEndList()
            return
        if self.theme_name=='backrooms':
            self.draw_offices(maze,end,seed)
            self.draw_relics(relics or {})
            glEndList()
            return
        garden=self.theme_name=='overgrowth'
        astral=self.theme_name=='observatory'
        if garden or astral:
            glEnable(GL_TEXTURE_2D)
            glBindTexture(GL_TEXTURE_2D,self.garden_texture if garden else self.marble_texture)
        else:
            glDisable(GL_TEXTURE_2D)
        glBegin(GL_QUADS)
        for z,row in enumerate(maze):
            for x,cell in enumerate(row):
                if cell:
                    continue
                if (x,z)==end:
                    glColor3f(0.84,0.58,0.18)
                elif (x+z)%2:
                    glColor3f(*self.theme['floor'][0])
                else:
                    glColor3f(*self.theme['floor'][1])
                for dx,dz in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5)):
                    if garden or astral:
                        glTexCoord2f(dx+.5,dz+.5)
                    glVertex3f(x+dx,0,z+dz)
        glEnd()
        glEnable(GL_TEXTURE_2D)
        wall_texture=self.moss_texture if garden else self.marble_texture if astral else self.wall_texture
        if self.environment_detail:
            wall_texture=self.outdoor_masonry.get(self.theme_name,wall_texture)
        glBindTexture(GL_TEXTURE_2D,wall_texture)
        glBegin(GL_QUADS)
        for z,row in enumerate(maze):
            for x,cell in enumerate(row):
                if not cell:
                    continue
                # Emit only corridor-facing vertical surfaces, with gentle directional shading.
                for dx,dz,corners,shade in (
                    (0,-1,((-0.5,-0.5),(0.5,-0.5)),0.82),
                    (0,1,((0.5,0.5),(-0.5,0.5)),0.82),
                    (-1,0,((-0.5,0.5),(-0.5,-0.5)),0.65),
                    (1,0,((0.5,-0.5),(0.5,0.5)),0.65)):
                    nx,nz=x+dx,z+dz
                    if not (0<=nx<width and 0<=nz<height and maze[nz][nx]==0):
                        continue
                    glColor3f(*(shade*c for c in self.theme['wall']))
                    for i,y,u,v in ((0,0,0,0),(1,0,1,0),(1,1.4,1,1),(0,1.4,0,1)):
                        if self.environment_detail and self.theme_name in SKIES:
                            glColor3f(*wall_light(self.theme_name,dx,dz,y))
                        ox,oz=corners[i]
                        glTexCoord2f(u,v)
                        glVertex3f(x+ox,y,z+oz)
        glEnd()
        glDisable(GL_TEXTURE_2D)
        if self.environment_detail and self.theme_name in ('twilight','sanctuary'):
            self.draw_outdoor_coping(maze)
        if self.theme_name == 'sanctuary':
            self.draw_landmarks(maze,end,seed)
        if garden:
            self.draw_overgrowth(maze,end,seed)
        if astral:
            self.draw_observatory(maze,end,seed)
        self.draw_relics(relics or {})
        glColor3f(1,1,1)
        glEndList()

    def build_transit_car(self):
        # One reusable car display list, independently translated along the rails.
        glNewList(self.train_list,GL_COMPILE)
        glDisable(GL_TEXTURE_2D)
        half=CAR_WIDTH/2
        self.box((0,.97,0),(CAR_LENGTH,1.98,CAR_WIDTH),(.60,.66,.67))
        self.box((0,2.02,0),(CAR_LENGTH-.12,.17,CAR_WIDTH-.16),(.36,.42,.43))
        self.box((0,.13,0),(CAR_LENGTH-.18,.30,CAR_WIDTH-.08),(.22,.28,.29))
        self.box((0,.72,0),(CAR_LENGTH+.008,.13,CAR_WIDTH+.008),(.20,.48,.49))
        for side in (-1,1):
            z=side*(half+.012)
            for x in (-1.18,1.18):
                self.box((x,1.30,z),(.84,.61,.035),(.15,.23,.25))
                self.box((x,1.30,z+side*.024),(.72,.47,.025),(.30,.44,.46))
                self.box((x,1.09,z+side*.040),(.65,.028,.012),(.78,.83,.73))
                self.box((x,1.30,z+side*.038),(.036,.47,.018),(.21,.30,.31))
            for x in (-.31,.31):
                self.box((x,1.02,z),(.59,1.72,.042),(.38,.47,.48))
                self.box((x,1.38,z+side*.024),(.38,.48,.024),(.19,.31,.34))
                self.box((x+(.20 if x<0 else -.20),.98,z+side*.04),(.045,.14,.025),(.80,.80,.68))
            for x in (-1.22,1.22):
                # Dark wheel and polished hub beneath the undercarriage.
                self.box((x,-.11,side*.50),(.40,.27,.17),(.16,.18,.18))
                self.box((x,-.11,side*.60),(.19,.19,.035),(.49,.53,.52))
        for end in (-1,1):
            x=end*(CAR_LENGTH/2+.012)
            self.box((x,1.34,0),(.035,.68,1.10),(.14,.24,.26))
            for z in (-.51,.51):
                self.box((x+end*.022,.54,z),(.026,.12,.14),(.95,.80,.48))
            self.box((x+end*.023,1.87,0),(.026,.12,.40),(.55,.77,.69))
        glColor3f(1,1,1)
        glEndList()

    def draw_transit_train(self,elapsed):
        if elapsed is None:
            return
        positions=train_positions(self.train_width,self.train_seed,elapsed)
        if not positions:
            return
        # The opaque end walls conceal arrival/departure. World-space clipping
        # prevents any part of the moving mesh extending into other cells.
        glClipPlane(GL_CLIP_PLANE0,(1.,0.,0.,-.5))
        glClipPlane(GL_CLIP_PLANE1,(-1.,0.,0.,self.train_width-1.5))
        glEnable(GL_CLIP_PLANE0)
        glEnable(GL_CLIP_PLANE1)
        try:
            for x in positions:
                glPushMatrix()
                glTranslatef(x,0.,TRACK_CENTER)
                glCallList(self.train_list)
                glPopMatrix()
        finally:
            glDisable(GL_CLIP_PLANE0)
            glDisable(GL_CLIP_PLANE1)

    def draw_transit(self,maze,end):
        h,w=len(maze),len(maze[0])
        cells=[(x,z) for z in range(1,h-1) for x in range(1,w-1) if not maze[z][x]]
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D,self.mall_floor)
        glBegin(GL_QUADS)
        for x,z in cells:
            glColor3f(*self.zone_color('floor',x,z,(.83,.87,.85)))
            for a,b in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5)):
                glTexCoord2f(x+a,z+b)
                glVertex3f(x+a,0,z+b)
        glEnd()
        glBindTexture(GL_TEXTURE_2D,self.pool_tile)
        glBegin(GL_QUADS)
        for x,z in cells:
            for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
                if not maze[z+dz][x+dx] or track_opening(x,z,dx,dz):
                    continue
                a=(x+dx*.5-dz*.5,z+dz*.5+dx*.5)
                b=(x+dx*.5+dz*.5,z+dz*.5-dx*.5)
                for low,high,c in ((0,.13,(.36,.44,.45)),(.13,1.55,(.77,.83,.81)),(1.55,1.76,(.32,.56,.59)),(1.76,TRANSIT_CEILING,(.72,.79,.78))):
                    glColor3f(*self.zone_color('wall',x,z,tuple(v*(.84 if dx else 1.) for v in c)))
                    for (px,pz),y,u in ((a,low,0),(b,low,1),(b,high,1),(a,high,0)):
                        glTexCoord2f(u,y)
                        glVertex3f(px,y,pz)
        # Track-side tiled retaining wall; exterior scenic space is sealed.
        for x in range(1,w-1):
            for low,high,c in ((TRACK_FLOOR,.1,(.26,.33,.34)),(.1,1.55,(.62,.70,.71)),(1.55,1.76,(.27,.51,.56)),(1.76,TRANSIT_CEILING,(.56,.64,.66))):
                glColor3f(*c)
                for a,y,u in ((-.5,low,0),(.5,low,1),(.5,high,1),(-.5,high,0)):
                    glTexCoord2f(u,y)
                    glVertex3f(x+a,y,TRACK_BACK)
        glEnd()
        glBindTexture(GL_TEXTURE_2D,self.concrete)
        glBegin(GL_QUADS)
        for x,z in cells:
            glColor3f(.65,.71,.70)
            for a,b in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)):
                glTexCoord2f(x+a,z+b)
                glVertex3f(x+a,TRANSIT_CEILING,z+b)
        for x in range(1,w-1):
            for y,c in ((TRACK_FLOOR,(.32,.37,.38)),(TRANSIT_CEILING,(.58,.64,.65))):
                glColor3f(*c)
                for a,z in ((-.5,TRACK_BACK),(.5,TRACK_BACK),(.5,PLATFORM_EDGE),(-.5,PLATFORM_EDGE)):
                    glTexCoord2f(x+a,z)
                    glVertex3f(x+a,y,z)
        for x in (.5,w-1.5):
            glColor3f(.32,.37,.39)
            for z,y in ((TRACK_BACK,TRACK_FLOOR),(PLATFORM_EDGE,TRACK_FLOOR),(PLATFORM_EDGE,TRANSIT_CEILING),(TRACK_BACK,TRANSIT_CEILING)):
                glTexCoord2f(z,y)
                glVertex3f(x,y,z)
        glEnd()
        glDisable(GL_TEXTURE_2D)
        length=w-2
        center=(w-1)/2
        # Raised platform lip, tactile warning strip, sleepers and steel rails.
        self.box((center,TRACK_FLOOR/2,PLATFORM_EDGE-.018),(length,-TRACK_FLOOR,.036),(.32,.37,.37))
        self.box((center,.008,PLATFORM_EDGE+.11),(length,.016,.19),(.87,.69,.19))
        for x in range(1,w-1):
            for a in (-.25,.25):
                self.box((x+a,TRACK_FLOOR+.045,-.8),(.13,.09,1.85),(.26,.24,.20))
            for a in (-.35,-.1,.15,.40):
                self.box((x+a,.019,PLATFORM_EDGE+.11),(.045,.008,.10),(.65,.50,.15))
        for z in RAIL_Z:
            self.box((center,TRACK_FLOOR+.14,z),(length,.12,.075),(.34,.36,.36))
            self.box((center,TRACK_FLOOR+.21,z),(length,.035,.095),(.77,.81,.80))
        # Recessed overhead strip lights.
        for x,z in cells:
            if (x+2*z)%4==0:
                self.box((x,TRANSIT_CEILING-.055,z),(.72,.08,.23),(.45,.53,.53))
                self.box((x,TRANSIT_CEILING-.10,z),(.63,.016,.17),self.zone_color('fixture',x,z,(.95,.98,.91)))
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D,self.transit_sign)
        glColor3f(1,1,1)
        glBegin(GL_QUADS)
        for x in station_signs(w):
            for dx,y,u,v in ((-.62,1.91,0,0),(.62,1.91,1,0),(.62,2.22,1,1),(-.62,2.22,0,1)):
                glTexCoord2f(u,v)
                glVertex3f(x+dx,y,TRACK_BACK+.012)
        glEnd()
        glDisable(GL_TEXTURE_2D)
        x,z=end
        self.box((x,.004,z),(.64,.008,.64),(.32,.66,.59))
        glColor3f(1,1,1)

    def draw_tower(self,maze,end,relics,hotel=False,seed=None):
        layout=TowerLayout(maze)
        glEnable(GL_TEXTURE_2D)
        groups=(False,True) if hotel else (False,)
        for guest in groups:
            glBindTexture(GL_TEXTURE_2D,self.hotel_carpet if guest else self.tread_texture)
            glBegin(GL_QUADS)
            for cell in layout.cells():
                if hotel and (layout.floor(cell)>=0)!=guest:
                    continue
                x,y,z=layout.world(cell)
                ramp=layout.ramp(cell)
                def height(zz):
                    return layout.height_at(zz) if ramp else y
                # Flat floors and four horizontal treads per stair cell.
                count=TREADS if ramp else 1
                for i in range(count):
                    a=z-.5+i/count
                    b=z-.5+(i+1)/count
                    level=height((a+b)/2)
                    glColor3f(.76,.68,.67) if guest else glColor3f(.82,.85,.85) if ramp else glColor3f(.88,.89,.86)
                    for xx,zz in ((x-.5,a),(x-.5,b),(x+.5,b),(x+.5,a)):
                        glTexCoord2f(xx,zz)
                        glVertex3f(xx,level,zz)
                    if ramp:
                        prev=height(a-.5/count)
                        if level>prev:
                            glColor3f(.31,.34,.36)
                            for xx,yy in ((x-.5,prev),(x+.5,prev),(x+.5,level),(x-.5,level)):
                                glTexCoord2f(xx,yy)
                                glVertex3f(xx,yy,a)
            glEnd()
        for guest in groups:
            glBindTexture(GL_TEXTURE_2D,self.hotel_wallpaper if guest else self.concrete)
            glBegin(GL_QUADS)
            for cell in layout.cells():
                if hotel and (layout.floor(cell)>=0)!=guest:
                    continue
                x,y,z=layout.world(cell)
                ramp=layout.ramp(cell)
                def height(zz):
                    return layout.height_at(zz) if ramp else y
                # Continuous sloping ceiling and walls preserve headroom.
                glColor3f(.76,.69,.56) if guest else glColor3f(.69,.71,.69)
                for xx,zz in ((x-.5,z-.5),(x+.5,z-.5),(x+.5,z+.5),(x-.5,z+.5)):
                    glTexCoord2f(xx,zz)
                    glVertex3f(xx,height(zz)+HEADROOM,zz)
                for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
                    if (dx,dz) in layout.open_dirs(cell):
                        continue
                    a=(x+dx*.5-dz*.5,z+dz*.5+dx*.5)
                    b=(x+dx*.5+dz*.5,z+dz*.5-dx*.5)
                    for (xx,zz),top in ((a,False),(b,False),(b,True),(a,True)):
                        level=height(zz)
                        glColor3f(*((.93,.86,.74) if top else (.64,.56,.47))) if guest else glColor3f(.87,.90,.89) if top else glColor3f(.63,.67,.68)
                        yy=level+HEADROOM if top else level-.12
                        glTexCoord2f(zz if dx else xx,yy)
                        glVertex3f(xx,yy,zz)
            glEnd()
        glDisable(GL_TEXTURE_2D)
        self.draw_tower_rails(layout)
        if hotel:
            self.draw_grandhotel_fronts(layout,seed)
        for cell in layout.cells():
            x,y,z=layout.world(cell)
            if layout.ramp(cell) or (cell[0]+cell[1])%4:
                continue
            self.box((x,y+HEADROOM-.045,z),(.58,.07,.30),(.98,.86,.65) if hotel and layout.floor(cell)>=0 else (.92,.96,.91))
        x,y,z=layout.world(end)
        glColor3f(.63,.75,.36)
        glBegin(GL_QUADS)
        for a,b in ((-.32,-.32),(.32,-.32),(.32,.32),(-.32,.32)):
            glVertex3f(x+a,y+.006,z+b)
        glEnd()
        for cell,kind in relics.items():
            x,y,z=layout.world(cell)
            glPushMatrix()
            glTranslatef(x,y,z)
            self.draw_relics({(0,0):kind})
            glPopMatrix()
        glColor3f(1,1,1)

    def draw_grandhotel_fronts(self,layout,seed):
        # Static fronts on solid guest-floor walls, never across an exit.
        digits=("012345","12","01643","01236","5612","05623","056234","012","0123456","012356")
        segments=((0,.029,.026,.006),(.016,.015,.006,.026),(.016,-.015,.006,.026),(0,-.029,.026,.006),(-.016,-.015,.006,.026),(-.016,.015,.006,.026),(0,0,.026,.006))
        for cell,dx,dz,number,elevator in hotel_fronts(layout,seed):
            x,y,z=layout.world(cell)
            px,pz=x+dx*.48,z+dz*.48
            def panel(h,width,height,color,depth=.032,shift=0.):
                self.box((px-dx*depth-dz*shift,y+h,pz-dz*depth+dx*shift),
                         (depth if dx else width,height,depth if dz else width),color)
            if elevator:
                panel(1.02,.91,2.04,(.22,.19,.15))
                panel(1.02,.78,1.92,(.50,.48,.40),.050)
                panel(1.02,.016,1.92,(.15,.14,.12),.081)
                panel(2.10,.28,.10,(.18,.16,.13),.05)
                panel(2.10,.045,.045,(.88,.53,.18),.085)
            else:
                panel(1.00,.83,2.00,(.24,.13,.075))
                panel(1.00,.72,1.90,(.34,.19,.10),.05)
                panel(1.45,.52,.66,(.26,.13,.07),.064)
                panel(.53,.52,.63,(.26,.13,.07),.064)
                panel(.95,.055,.055,(.83,.62,.25),.08,.25)
                panel(1.74,.24,.10,(.70,.50,.20),.067)
                for i,digit in enumerate(str(number)):
                    for segment in digits[int(digit)]:
                        shift,h,width,height=segments[int(segment)]
                        panel(1.74+h,width,height,(.19,.12,.06),.09,(i-1)*.054+shift)
                panel(2.08,.19,.14,(.49,.31,.13),.05)
                panel(2.08,.14,.09,(.98,.78,.43),.075)
        glColor3f(1,1,1)

    def draw_tower_rails(self,layout):
        # Rectangular metal rail following the stair pitch; no route intrusion.
        glBegin(GL_QUADS)
        for a,b,side in rail_spans(layout):
            for i,j,shade in ((0,1,.72),(1,2,1.),(2,3,.85),(3,0,.55)):
                corners=((-.018,-.022),(.018,-.022),(.018,.022),(-.018,.022))
                glColor3f(.47*shade,.53*shade,.54*shade)
                for point,index in ((a,i),(b,i),(b,j),(a,j)):
                    ox,oy=corners[index]
                    glVertex3f(point[0]+ox,point[1]+oy,point[2])
        glEnd()
        for a,b,side in rail_spans(layout):
            x,y,z=a
            self.box((x+side*.028,y-.06,z+.16),(.05,.12,.045),(.28,.32,.33))
        # Contrasting anti-slip nosings at each rising tread.
        glBegin(GL_QUADS)
        for cell in layout.cells():
            if not layout.ramp(cell):
                continue
            x,y,z=layout.world(cell)
            for i in range(TREADS):
                a=z-.5+i/TREADS
                h=layout.height_at(a+.5/TREADS)
                if h<=0 or h>=RISE:
                    continue
                glColor3f(.19,.22,.23)
                for xx,zz in ((x-.47,a+.003),(x-.47,a+.041),(x+.47,a+.041),(x+.47,a+.003)):
                    glVertex3f(xx,h+.002,zz)
        glEnd()

    def wall_band(self,maze,low,high,color,inset=.008,skip=()):
        glDisable(GL_TEXTURE_2D)
        glBegin(GL_QUADS)
        for x,z,dx,dz in wall_faces(maze):
            if (x,z,dx,dz) in skip:
                continue
            a=(x+dx*(.5-inset)-dz*.5,z+dz*(.5-inset)+dx*.5)
            b=(x+dx*(.5-inset)+dz*.5,z+dz*(.5-inset)-dx*.5)
            glColor3f(*(v*(.86 if dx else 1.) for v in color))
            for (px,pz),y in ((a,low),(b,low),(b,high),(a,high)):
                glVertex3f(px,y,pz)
        glEnd()

    def build_mall_floor(self,maze):
        # Exactly the same polygons as the opaque floor: depth equality masks
        # walls, destination markings and relics without screen-space leakage.
        glNewList(self.mall_floor_list,GL_COMPILE)
        glBegin(GL_QUADS)
        for z,row in enumerate(maze):
            for x,wall in enumerate(row):
                if not wall:
                    for a,b in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5)):
                        glVertex3f(x+a,0.,z+b)
        glEnd()
        glEndList()

    def ensure_mall_reflection(self):
        if self.mall_reflection_failed:
            return False
        if not self.ensure_reflection():
            self.mall_reflection_failed=True
            return False
        if self.mall_program:
            return True
        try:
            self.mall_program=create_shader_program(ROOT/"shaders/mall_floor.vert",ROOT/"shaders/mall_floor.frag")
            self.mall_uniforms={n:glGetUniformLocation(self.mall_program,n) for n in
                ("reflectionTex","screenSize","eyePosition","fogDensity")}
            return True
        except Exception:
            self.mall_reflection_failed=True
            print("MAZE MALL: reflection unavailable; retaining matte terrazzo",flush=True)
            return False

    def draw_mall_reflection(self,atmosphere):
        glUseProgram(self.mall_program)
        u=self.mall_uniforms
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D,self.reflection_color)
        glUniform1i(u["reflectionTex"],0)
        glUniform2f(u["screenSize"],self.width,self.height)
        glUniform3f(u["eyePosition"],*self.camera.position)
        glUniform1f(u["fogDensity"],atmosphere.fog_density)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
        glDepthFunc(GL_EQUAL)
        try:
            glCallList(self.mall_floor_list)
        finally:
            glDepthFunc(GL_LESS)
            glDepthMask(GL_TRUE)
            glDisable(GL_BLEND)
            glUseProgram(0)
            glBindTexture(GL_TEXTURE_2D,0)

    def zone_color(self,kind,x,z,color):
        if not self.environment_detail:
            return color
        profile=zone(self.theme_name,x,z,self.environment_seed)
        return profile.fixture if kind=="fixture" else tint(color,getattr(profile,kind))

    def interior_heights(self,maze,base):
        if self.environment_detail:
            return ceiling_heights(maze,self.theme_name,base)
        return {(x,z):base for z,row in enumerate(maze) for x,wall in enumerate(row) if not wall}

    @staticmethod
    def draw_ceiling_steps(heights,color):
        glDisable(GL_TEXTURE_2D)
        glBegin(GL_QUADS)
        for x,z,dx,dz,low,high in ceiling_steps(heights):
            a=(x+dx*.5-dz*.5,z+dz*.5+dx*.5)
            b=(x+dx*.5+dz*.5,z+dz*.5-dx*.5)
            glColor3f(*(v*(.82 if dx else .93) for v in color))
            for (px,pz),y in ((a,low),(b,low),(b,high),(a,high)):
                glVertex3f(px,y,pz)
        glEnd()

    def draw_mall(self,maze,end,seed):
        cells=[(x,z) for z in range(1,len(maze)-1) for x in range(1,len(maze[0])-1) if not maze[z][x]]
        heights=self.interior_heights(maze,MALL_CEILING)
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D,self.mall_floor)
        glBegin(GL_QUADS)
        for x,z in cells:
            # Contrasting tile stripes make the wide concourse legible.
            glColor3f(*self.zone_color('floor',x,z,(.71,.84,.81) if (x%7==0 or z%7==0) else (.94,.96,.93)))
            for a,b in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5)):
                glTexCoord2f(x+a,z+b)
                glVertex3f(x+a,0,z+b)
        glEnd()
        glDisable(GL_TEXTURE_2D)
        glBegin(GL_QUADS)
        for x,z in cells:
            glColor3f(.78,.79,.75)
            for a,b in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)):
                glVertex3f(x+a,heights[x,z],z+b)
            for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
                if not maze[z+dz][x+dx]:
                    continue
                a=(x+dx*.5-dz*.5,z+dz*.5+dx*.5)
                b=(x+dx*.5+dz*.5,z+dz*.5-dx*.5)
                for low,high,color in ((0,.12,(.35,.47,.45)),(.12,2.55,(.83,.84,.79)),(2.55,2.78,(.54,.73,.71)),(2.78,heights[x,z],(.82,.84,.80))):
                    glColor3f(*self.zone_color('wall',x,z,tuple(v*(.87 if dx else 1.) for v in color)))
                    for (px,pz),y in ((a,low),(b,low),(b,high),(a,high)):
                        glVertex3f(px,y,pz)
        glEnd()
        self.draw_ceiling_steps(heights,(.70,.73,.71))
        self.wall_band(maze,.10,.135,(.20,.30,.29))
        self.wall_band(maze,2.76,2.80,(.26,.47,.45))
        self.wall_band(maze,MALL_CEILING-.12,MALL_CEILING-.08,(.52,.56,.54))
        # Shuttered or dark display windows behind pastel metal frames.
        for x,z,dx,dz,index,shuttered in storefronts(maze,seed):
            px,pz=x+dx*.49,z+dz*.49
            def panel(y,width,height,color,depth=.025,shift=0.):
                self.box((px-dx*depth-dz*shift,y,pz-dz*depth+dx*shift),
                         (depth if dx else width,height,depth if dz else width),color)
            panel(1.16,.90,2.30,(.24,.29,.29))
            if shuttered:
                panel(1.12,.79,2.16,(.48,.51,.50),.040)
                for i in range(13):
                    panel(.16+i*.16,.79,.018,(.27,.30,.30),.055)
            else:
                panel(1.15,.79,2.15,(.07,.14,.16),.040)
                for shift in (-.28,0,.28):
                    panel(1.15,.025,2.15,(.53,.60,.58),.055,shift)
                panel(.42,.79,.036,(.46,.53,.52),.055)
                panel(1.90,.79,.028,(.56,.65,.63),.055)
            panel(2.47,.90,.26,MALL_PALETTES[index],.032)
            panel(2.47,.55,.065,(.92,.92,.83),.050)
        # Raised bays retain the original fixture plane and shaft alignment.
        if self.environment_detail:
            for x,z in cells:
                if (x+z)%3==0 and heights[x,z]>MALL_CEILING:
                    self.box((x,(MALL_CEILING+heights[x,z])/2,z),(.88,heights[x,z]-MALL_CEILING,.52),(.42,.47,.46))
        # Large ceiling light panels above the route; never obstruct the camera.
        glBegin(GL_QUADS)
        for x,z in cells:
            if (x+z)%3==0:
                glColor3f(*self.zone_color('fixture',x,z,(.97,1.,.98)))
                for a,b in ((-.42,-.24),(.42,-.24),(.42,.24),(-.42,.24)):
                    glVertex3f(x+a,MALL_CEILING-.01,z+b)
        glEnd()
        x,z=end
        glColor3f(.43,.68,.65)
        glBegin(GL_QUADS)
        for a,b in ((-.32,-.32),(.32,-.32),(.32,.32),(-.32,.32)):
            glVertex3f(x+a,.006,z+b)
        glEnd()
        glColor3f(1,1,1)

    def draw_hotel(self,maze,end,seed):
        h,w=len(maze),len(maze[0])
        cells=[(x,z) for z in range(1,h-1) for x in range(1,w-1) if not maze[z][x]]
        doors=door_plan(maze,seed)
        heights=self.interior_heights(maze,HOTEL_CEILING)
        glEnable(GL_TEXTURE_2D)
        for variant in (False,True) if self.environment_detail else (False,):
            glBindTexture(GL_TEXTURE_2D,self.textile_variants['hotel_carpet'] if variant else self.hotel_carpet)
            glBegin(GL_QUADS)
            for x,z in cells:
                if self.environment_detail and (zone_index(x,z,self.environment_seed)==1)!=variant:
                    continue
                glColor3f(*self.zone_color('floor',x,z,(.76,.68,.67)))
                for a,b in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5)):
                    glTexCoord2f(x+a,z+b)
                    glVertex3f(x+a,0,z+b)
            glEnd()
        for variant in (False,True) if self.environment_detail else (False,):
            glBindTexture(GL_TEXTURE_2D,self.textile_variants['hotel_wallpaper'] if variant else self.hotel_wallpaper)
            glBegin(GL_QUADS)
            for x,z in cells:
                if self.environment_detail and (zone_index(x,z,self.environment_seed)==1)!=variant:
                    continue
                for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
                    if not maze[z+dz][x+dx]:
                        continue
                    a=(x+dx*.5-dz*.5,z+dz*.5+dx*.5)
                    b=(x+dx*.5+dz*.5,z+dz*.5-dx*.5)
                    for (px,pz),y,u,shade in ((a,0,0,.64),(b,0,1,.64),(b,heights[x,z],1,.91),(a,heights[x,z],0,.91)):
                        glColor3f(*self.zone_color('wall',x,z,(shade,shade*.95,shade*.89)))
                        glTexCoord2f(u,y)
                        glVertex3f(px,y,pz)
            glEnd()
        glDisable(GL_TEXTURE_2D)
        glBegin(GL_QUADS)
        for x,z in cells:
            glColor3f(.71,.64,.52)
            for a,b in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)):
                glVertex3f(x+a,heights[x,z],z+b)
        glEnd()
        self.draw_ceiling_steps(heights,(.47,.36,.24))
        if self.environment_detail:
            for x,z in cells:
                if (x+2*z)%5==1:
                    y=heights[x,z]
                    self.box((x,y-.045,z),(.32,.07,.32),(.52,.36,.20))
                    self.box((x,y-.085,z),(.24,.025,.24),self.zone_color('fixture',x,z,(1.,.87,.66)))
        skip={(x,z,dx,dz) for x,z,dx,dz,_ in doors}
        self.wall_band(maze,.025,.13,(.24,.12,.07),skip=skip)
        self.wall_band(maze,.13,.15,(.55,.36,.18),skip=skip)
        self.wall_band(maze,HOTEL_CEILING-.15,HOTEL_CEILING-.05,(.39,.24,.12))
        # Guest-room fronts are shallow wall attachments, never route obstacles.
        for x,z,dx,dz,num in doors:
            px,pz=x+dx*.48,z+dz*.48
            def panel(y,width,height,color,depth=.032,shift=0.):
                self.box((px-dx*depth-dz*shift,y,pz-dz*depth+dx*shift),
                         (depth if dx else width,height,depth if dz else width),color)
            panel(1.02,.83,2.04,(.24,.13,.075))
            panel(1.02,.72,1.94,(.34,.19,.10),.050)
            panel(1.47,.52,.66,(.26,.13,.07),.064)
            panel(.53,.52,.63,(.26,.13,.07),.064)
            panel(.95,.055,.055,(.83,.62,.25),.08,.25)
            panel(1.74,.24,.10,(.70,.50,.20),.067)
            # Engraved seven-segment room numbers, not floating text.
            segments=((0,.029,.026,.006),(.016,.015,.006,.026),(.016,-.015,.006,.026),(0,-.029,.026,.006),(-.016,-.015,.006,.026),(-.016,.015,.006,.026),(0,0,.026,.006))
            digits=("012345","12","01643","01236","5612","05623","056234","012","0123456","012356")
            for i,digit in enumerate(str(num)[-3:]):
                for segment in digits[int(digit)]:
                    shift,y,width,height=segments[int(segment)]
                    panel(1.74+y,width,height,(.19,.12,.06),.09,(i-1)*.054+shift)
            panel(2.17,.19,.18,(.49,.31,.13),.05)
            panel(2.17,.14,.12,self.zone_color('fixture',x,z,(.98,.78,.43)),.075)
        x,z=end
        glColor3f(.72,.52,.24)
        glBegin(GL_QUADS)
        for a,b in ((-.3,-.3),(.3,-.3),(.3,.3),(-.3,.3)):
            glVertex3f(x+a,.005,z+b)
        glEnd()
        glColor3f(1,1,1)

    def draw_poolrooms(self,maze,end):
        wet=wet_cells(maze)
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D,self.pool_tile)
        glBegin(GL_QUADS)
        for z,row in enumerate(maze):
            for x,wall in enumerate(row):
                if wall:
                    continue
                floor=BASIN if (x,z) in wet else 0.
                glColor3f(*self.zone_color('floor',x,z,(.66,.83,.82) if floor<0 else (.87,.93,.91)))
                for dx,dz in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5)):
                    glTexCoord2f(x+dx,z+dz)
                    glVertex3f(x+dx,floor,z+dz)
                glColor3f(.89,.94,.93)
                for dx,dz in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)):
                    glTexCoord2f(dx+.5,dz+.5)
                    glVertex3f(x+dx,CEILING,z+dz)
                for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
                    n=(x+dx,z+dz)
                    wall=maze[n[1]][n[0]]
                    if not wall and not ((x,z) in wet and n not in wet):
                        continue
                    top=CEILING if wall else 0.
                    a=(x+dx*.5-dz*.5,z+dz*.5+dx*.5)
                    b=(x+dx*.5+dz*.5,z+dz*.5-dx*.5)
                    for (px,pz),y,u in ((a,floor,0),(b,floor,1),(b,top,1),(a,top,0)):
                        shade=.82 if dx else .94
                        glColor3f(*self.zone_color('wall',x,z,(shade,)*3))
                        glTexCoord2f(u,y)
                        glVertex3f(px,y,pz)
        glEnd()
        glDisable(GL_TEXTURE_2D)
        self.wall_band(maze,.22,.28,(.28,.53,.55))
        self.wall_band(maze,.28,.31,(.62,.78,.75))
        self.wall_band(maze,CEILING-.14,CEILING-.10,(.47,.65,.64))
        # Broad recessed luminous ceiling panels, not physical light sources.
        glBegin(GL_QUADS)
        for z,row in enumerate(maze):
            for x,wall in enumerate(row):
                if not wall and (x+2*z)%5==3:
                    glColor3f(*self.zone_color('fixture',x,z,(.98,1.,.98)))
                    for dx,dz in ((-.36,-.32),(.36,-.32),(.36,.32),(-.36,.32)):
                        glVertex3f(x+dx,CEILING-.008,z+dz)
        glEnd()
        x,z=end
        glColor3f(.38,.68,.66)
        glBegin(GL_QUADS)
        for dx,dz in ((-.30,-.30),(.30,-.30),(.30,.30),(-.30,.30)):
            glVertex3f(x+dx,.005,z+dz)
        glEnd()
        glColor3f(1,1,1)

    def build_pool_water(self,maze):
        glNewList(self.water_list,GL_COMPILE)
        glBegin(GL_QUADS)
        for x,z in sorted(wet_cells(maze)):
            for dx,dz in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5)):
                glTexCoord2f((x+dx)*.75,(z+dz)*.75)
                glVertex3f(x+dx,WATER,z+dz)
        glEnd()
        glEndList()

    def build_caustics(self,maze):
        glNewList(self.caustic_list,GL_COMPILE)
        glBegin(GL_QUADS)
        for face in caustic_faces(maze):
            for vertex in face:
                glVertex3f(*vertex)
        glEnd()
        glEndList()

    def draw_caustics(self,atmosphere):
        if self.caustic_failed:
            return
        if not self.caustic_program:
            try:
                self.caustic_program=create_shader_program(ROOT/"shaders/caustic.vert",ROOT/"shaders/caustic.frag")
                self.caustic_uniforms={n:glGetUniformLocation(self.caustic_program,n) for n in
                    ("waterLevel","phase","fogDensity")}
            except Exception:
                self.caustic_failed=True
                print("MAZE WATER: caustic shader unavailable",flush=True)
                return
        glUseProgram(self.caustic_program)
        u=self.caustic_uniforms
        glUniform1f(u["waterLevel"],WATER)
        glUniform1f(u["phase"],atmosphere.water_offset)
        glUniform1f(u["fogDensity"],atmosphere.fog_density)
        glEnable(GL_BLEND)
        glBlendFunc(GL_ONE,GL_ONE)
        glDepthMask(GL_FALSE)
        glDepthFunc(GL_EQUAL)
        try:
            glCallList(self.caustic_list)
        finally:
            glDepthFunc(GL_LESS)
            glDepthMask(GL_TRUE)
            glDisable(GL_BLEND)
            glUseProgram(0)

    def release_reflection(self):
        if self.water_program:
            glDeleteProgram(self.water_program)
        if self.reflection_depth:
            glDeleteRenderbuffers(1,[self.reflection_depth])
        if self.reflection_color:
            glDeleteTextures([self.reflection_color])
        if self.reflection_fbo:
            glDeleteFramebuffers(1,[self.reflection_fbo])
        self.reflection_fbo=self.reflection_color=self.reflection_depth=self.water_program=0

    def ensure_reflection(self):
        if self.reflection_failed:
            return False
        if self.reflection_fbo:
            return True
        w,h=self.reflection_size
        try:
            self.water_program=create_shader_program(ROOT/"shaders/water.vert",ROOT/"shaders/water.frag")
            self.reflection_fbo=glGenFramebuffers(1)
            self.reflection_color=glGenTextures(1)
            self.reflection_depth=glGenRenderbuffers(1)
            glBindTexture(GL_TEXTURE_2D,self.reflection_color)
            glTexImage2D(GL_TEXTURE_2D,0,GL_RGB8,w,h,0,GL_RGB,GL_UNSIGNED_BYTE,None)
            for p,v in ((GL_TEXTURE_MIN_FILTER,GL_LINEAR),(GL_TEXTURE_MAG_FILTER,GL_LINEAR),
                        (GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE),(GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE)):
                glTexParameteri(GL_TEXTURE_2D,p,v)
            glBindRenderbuffer(GL_RENDERBUFFER,self.reflection_depth)
            glRenderbufferStorage(GL_RENDERBUFFER,GL_DEPTH_COMPONENT24,w,h)
            glBindFramebuffer(GL_FRAMEBUFFER,self.reflection_fbo)
            glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,self.reflection_color,0)
            glFramebufferRenderbuffer(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,GL_RENDERBUFFER,self.reflection_depth)
            if glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE:
                raise RuntimeError("reflection framebuffer incomplete")
            self.water_uniforms={n:glGetUniformLocation(self.water_program,n) for n in
                ("reflectionTex","rippleTex","screenSize","eyePosition","offset","fogDensity","fogColor","waterTint")}
            return True
        except Exception:
            self.reflection_failed=True
            self.release_reflection()
            print("MAZE WATER: reflection unavailable; using original water surface",flush=True)
            return False
        finally:
            glBindFramebuffer(GL_FRAMEBUFFER,0)
            glBindRenderbuffer(GL_RENDERBUFFER,0)
            glBindTexture(GL_TEXTURE_2D,0)

    def render_pool_reflection(self,atmosphere,plane=WATER):
        if not self.ensure_reflection():
            return False
        glBindFramebuffer(GL_FRAMEBUFFER,self.reflection_fbo)
        try:
            glViewport(0,0,*self.reflection_size)
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT)
            glMatrixMode(GL_PROJECTION)
            glLoadMatrixf(self.camera.get_projection_matrix().flatten("F"))
            glMatrixMode(GL_MODELVIEW)
            mirror=reflection_matrix()
            mirror[1,3]=2.*plane
            view=self.camera.get_view_matrix()@mirror
            if self.theme_name=='swamp':
                sky_view=view.copy();sky_view[:3,3]=0.
                self.sky(atmosphere,view=sky_view)
            glLoadMatrixf(view.flatten("F"))
            # Clip the submerged geometry at the actual water plane.
            glClipPlane(GL_CLIP_PLANE0,(0.,1.,0.,-plane-1e-5 if plane==0. else -plane))
            glEnable(GL_CLIP_PLANE0)
            glFogfv(GL_FOG_COLOR,(*self.theme['fog'],1.))
            glFogi(GL_FOG_MODE,GL_EXP2)
            glFogf(GL_FOG_DENSITY,atmosphere.fog_density)
            glEnable(GL_FOG)
            glCallList(self.display_list)
        finally:
            glDisable(GL_CLIP_PLANE0)
            glDisable(GL_FOG)
            glBindFramebuffer(GL_FRAMEBUFFER,0)
            glViewport(0,0,self.width,self.height)
        return True

    def draw_reflective_water(self,atmosphere):
        glUseProgram(self.water_program)
        u=self.water_uniforms
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D,self.reflection_color)
        glUniform1i(u["reflectionTex"],0)
        glActiveTexture(GL_TEXTURE1)
        swamp=self.theme_name=='swamp'
        glBindTexture(GL_TEXTURE_2D,self.swamp_textures['ripple'] if swamp else self.pool_water)
        glUniform1i(u["rippleTex"],1)
        glUniform3f(u['waterTint'],*((.085,.18,.12) if swamp else (.12,.43,.45)))
        glUniform2f(u["screenSize"],self.width,self.height)
        glUniform3f(u["eyePosition"],*self.camera.position)
        glUniform1f(u["offset"],atmosphere.water_offset)
        glUniform1f(u["fogDensity"],atmosphere.fog_density)
        glUniform3f(u["fogColor"],*self.theme["fog"])
        glActiveTexture(GL_TEXTURE0)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
        glCallList(self.water_list)
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)
        glUseProgram(0)
        glActiveTexture(GL_TEXTURE1)
        glBindTexture(GL_TEXTURE_2D,0)
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D,0)

    def draw_pool_water(self,offset):
        # One batched translucent surface; texture motion uses the simulation clock.
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D,self.swamp_textures['ripple'] if self.theme_name=='swamp' else self.pool_water)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
        glMatrixMode(GL_TEXTURE)
        glPushMatrix()
        glLoadIdentity()
        glTranslatef(offset,-offset,0.)
        glMatrixMode(GL_MODELVIEW)
        glColor4f(.9,1.,1.,.53)
        glCallList(self.water_list)
        glMatrixMode(GL_TEXTURE)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)
        glDisable(GL_TEXTURE_2D)
        glColor4f(1,1,1,1)

    def draw_observatory(self,maze,end,seed):
        # Capped marble walls, brass pedestals and open celestial instruments.
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D,self.marble_texture)
        glColor3f(.57,.64,.82)
        glBegin(GL_QUADS)
        for z,row in enumerate(maze):
            for x,wall in enumerate(row):
                if wall:
                    for dx,dz in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)):
                        glTexCoord2f(dx+.5,dz+.5)
                        glVertex3f(x+dx,1.4,z+dz)
        glEnd()
        glDisable(GL_TEXTURE_2D)
        for x,z,angle in monuments(maze,seed):
            self.box((x,1.49,z),(.48,.18,.48),(.42,.44,.58))
            self.box((x,1.71,z),(.13,.30,.13),(.70,.50,.21))
            for index,ring in enumerate(armillary_rings(x,z,angle)):
                glColor3f(*((.94,.74,.32),(.71,.85,.96),(.82,.62,.29))[index])
                glBegin(GL_QUAD_STRIP)
                for p in ring:
                    glVertex3f(*p)
                glEnd()
        x,z=end
        for radius,color in ((.43,(.72,.56,.25)),(.31,(.53,.68,.91)),(.17,(.93,.77,.39))):
            glColor3f(*color)
            glBegin(GL_QUAD_STRIP)
            for i in range(65):
                angle=math.tau*i/64
                for rr in (radius-.022,radius):
                    glVertex3f(x+rr*math.cos(angle),.012,z+rr*math.sin(angle))
            glEnd()

    @staticmethod
    def draw_relics(relics,wet=()):
        # Inlaid compass-like floor glyphs: no obstruction, no animated distraction.
        glDisable(GL_TEXTURE_2D)
        for (x,z),kind in relics.items():
            level=BASIN if (x,z) in wet else 0.
            color=RELICS[kind][2]
            glColor3f(*color)
            glBegin(GL_QUAD_STRIP)
            for i in range(33):
                angle=math.tau*i/32
                for radius in (.20,.23):
                    glVertex3f(x+radius*math.cos(angle),level+.015,z+radius*math.sin(angle))
            glEnd()
            glBegin(GL_TRIANGLES)
            for i in range(4+kind*2):
                angle=math.tau*i/(4+kind*2)
                for radius,theta in ((.17,angle),(.04,angle-.35),(.04,angle+.35)):
                    glVertex3f(x+radius*math.cos(theta),level+.017,z+radius*math.sin(theta))
            glEnd()
        glColor3f(1,1,1)

    def draw_woodland_bank_joins(self,maze,seed,redwood=False):
        # Close gaps behind the sloping faces with a lower continuous opaque
        # vegetation volume in each solid cell; never intrude into trails.
        glBegin(GL_QUADS)
        for z,row in enumerate(maze):
            for x,solid in enumerate(row):
                if not solid:continue
                h=brush_height(x,z,seed)*.75 if redwood else 1.18
                glColor3f(.50,.66,.46)
                for a,b in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)):
                    glTexCoord2f(a+.5,b+.5);glVertex3f(x+a,h,z+b)
                for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
                    nx,nz=x+dx,z+dz
                    if not (0<=nx<len(row) and 0<=nz<len(maze)) or maze[nz][nx]:continue
                    for u,y,v in ((-.5,0,0),(.5,0,0),(.5,h,1),(-.5,h,1)):
                        glTexCoord2f(u+.5,v);glVertex3f(x+dx*.5-dz*u,y,z+dz*.5+dx*u)
        glEnd()

    def draw_desert(self,maze,end,seed):
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D,self.desert_textures['sand'])
        glBegin(GL_QUADS)
        for z,row in enumerate(maze):
            for x,solid in enumerate(row):
                if solid:continue
                tone=(.90,.77,.97)[jungle_region(x,z,seed)]
                glColor3f(tone,tone*.95,tone*.86)
                for a,b in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5)):
                    glTexCoord2f((x+a)*.65,(z+b)*.65);glVertex3f(x+a,0.,z+b)
        glEnd()
        glBindTexture(GL_TEXTURE_2D,self.desert_textures['rock'])
        glBegin(GL_TRIANGLES)
        for shade,tri,dx,dz in rock_faces(maze,seed):
            for x,y,z in tri:
                glColor3f(shade,shade*.92,shade*.80)
                glTexCoord2f((z if dx else x)*.8,y*.65);glVertex3f(x,y,z)
        glColor3f(.96,.86,.72)
        for tri in rock_caps(maze,seed):
            for x,y,z in tri:
                glTexCoord2f(x*.8,z*.8);glVertex3f(x,y,z)
        glEnd()
        # Eroded tapered spires on solid cells, not the walking strip.
        glBegin(GL_QUADS)
        for x,z,y,r,h,phase in outcrops(maze,seed):
            for level in range(4):
                lo=level/4;hi=(level+1)/4
                for i in range(7):
                    a,b=phase+i*math.tau/7,phase+(i+1)*math.tau/7
                    tone=.66+.26*max(0.,math.cos(a+.9))
                    glColor3f(tone,tone*.91,tone*.76)
                    for angle,t,u in ((a,lo,i/7),(b,lo,(i+1)/7),(b,hi,(i+1)/7),(a,hi,i/7)):
                        radius=r*(1-.84*t)
                        glTexCoord2f(u,(y+h*t)*.65)
                        glVertex3f(x+radius*math.cos(angle),y+h*t,z+radius*math.sin(angle))
        glEnd()
        glDisable(GL_TEXTURE_2D)
        x,z=end
        self.box((x,.012,z),(.56,.024,.56),(.68,.43,.24))
        glColor3f(1,1,1)

    def build_swamp_water(self,maze):
        glNewList(self.water_list,GL_COMPILE)
        glBegin(GL_QUADS)
        for x,z in water_cells(maze):
            for a,b in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5)):
                glTexCoord2f((x+a)*.75,(z+b)*.75)
                glVertex3f(x+a,SWAMP_WATER,z+b)
        glEnd()
        glEndList()

    def draw_swamp(self,maze,end,seed):
        # Open cells are a continuous dry boardwalk at the navigation plane.
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D,self.swamp_textures['wood'])
        glBegin(GL_QUADS)
        for x,z in boardwalk_cells(maze):
            tone=(.87,.74,.94)[jungle_region(x,z,seed)]
            glColor3f(tone,tone,tone*.91)
            for a,b in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5)):
                glTexCoord2f(x+a,z+b);glVertex3f(x+a,0.,z+b)
        glEnd()
        glBegin(GL_QUADS)
        for x,z,dx,dz in boundary_faces(maze):
            glColor3f(.57,.53,.43)
            for u,y,v in ((-.5,-.14,0),(.5,-.14,0),(.5,0,1),(-.5,0,1)):
                glTexCoord2f(u+.5,v*.15);glVertex3f(x+dx*.5-dz*u,y,z+dz*.5+dx*u)
        glEnd()
        glDisable(GL_TEXTURE_2D)
        glColor3f(.11,.15,.095)
        glBegin(GL_QUADS)
        for x,z in water_cells(maze):
            for a,b in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5)):
                glVertex3f(x+a,SWAMP_BED,z+b)
        glEnd()
        trees=tuple(swamp_trees(maze,seed))
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D,self.swamp_textures['bark'])
        glBegin(GL_QUADS)
        for tree in trees:
            for i in range(10):
                a,b=i*math.tau/10,(i+1)*math.tau/10
                tone=.65+.18*math.cos(a-.7)
                glColor3f(tone,tone,tone*.92)
                for angle,t,u in ((a,0,i/10),(b,0,(i+1)/10),(b,1,(i+1)/10),(a,1,i/10)):
                    rr=tree.radius*(1-.64*t)
                    glTexCoord2f(u,t*tree.height*.6)
                    glVertex3f(tree.x+rr*math.cos(angle),SWAMP_BED+(tree.height-SWAMP_BED)*t,tree.z+rr*math.sin(angle))
        glEnd()
        glDisable(GL_TEXTURE_2D)
        glBegin(GL_TRIANGLES)
        for tree in trees:
            for color,tri in swamp_roots(tree):
                glColor3f(*color)
                for p in tri:glVertex3f(*p)
            for color,tri in swamp_crown(tree):
                glColor3f(*color)
                for p in tri:glVertex3f(*p)
        for color,tri in reed_mesh(maze,seed):
            glColor3f(*color)
            for p in tri:glVertex3f(*p)
        glEnd()
        # Sparse wooden support posts on the water side, outside the path.
        for x,z,dx,dz in boundary_faces(maze):
            if (x+z)%3==0:
                self.box((x+dx*.58,-.20,z+dz*.58),(.11,.74,.11),(.32,.25,.16))
        x,z=end
        self.box((x,.014,z),(.56,.028,.56),(.49,.58,.36))
        glColor3f(1,1,1)

    def draw_library(self,maze,end,seed):
        heights=library_ceiling(maze)
        vaults=vault_cells(heights)
        fixtures=fixture_cells(heights)
        light_cache={}
        def light_at(x,z):
            key=(x,z)
            if key not in light_cache:
                light_cache[key]=fixture_pool(x,z,fixtures)
            return light_cache[key]

        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D,self.library_textures['floor'])
        glBegin(GL_QUADS)
        for x,z in heights:
            # Four quads expose the center of a lamp pool without a decal,
            # a new texture or a per-frame pass. Shared edges are identical.
            for a in (-.5,0.):
                for b in (-.5,0.):
                    for u,v in ((a,b),(a,b+.5),(a+.5,b+.5),(a+.5,b)):
                        px,pz=x+u,z+v
                        light=light_at(px,pz)
                        glColor3f(.69+.30*light,.68+.25*light,.65+.19*light)
                        glTexCoord2f(px*.5,pz*.5);glVertex3f(px,0.,pz)
        glEnd()
        # Bookshelf fronts cover every exposed wall; all book geometry is
        # recessed behind the original wall boundary, never in the route.
        detail=detailed_faces(maze,seed)
        raised={face for face in detail if has_raised_books(face[0],face[1],case_kind(*face,seed))}
        glBindTexture(GL_TEXTURE_2D,self.library_textures['cases'])
        glBegin(GL_QUADS)
        for x,z,dx,dz in boundary_faces(maze):
            if (x,z,dx,dz) in raised:continue
            kind=case_kind(x,z,dx,dz,seed)
            light=light_at(x,z)
            shade=(.73 if dx else .87)*(1.-.035*(kind%3))*(.87+.17*light)
            for u,y,a,b in ((-.5,.12,0,0),(.5,.12,1,0),(.5,2.32,1,1),(-.5,2.32,0,1)):
                glColor3f(shade,shade,shade*.86)
                glTexCoord2f(*case_uv(kind,a,b));glVertex3f(x+dx*.63-dz*u,y,z+dz*.63+dx*u)
        glEnd()
        glDisable(GL_TEXTURE_2D)
        glBegin(GL_QUADS)
        for (x,z),h in heights.items():
            if (x,z) in vaults:
                for i,(color,quad) in enumerate(detailed_vault_quads(x,z)):
                    if i<VAULT_STEPS**2:
                        for px,py,pz in quad:
                            glColor3f(*vault_plaster_color(px-x,pz-z,light_at(px,pz)))
                            glVertex3f(px,py,pz)
                    else:
                        glColor3f(*color)
                        for p in quad:glVertex3f(*p)
                continue
            glColor3f(*((.57,.49,.37) if h>LIB_CEILING else (.61,.54,.43)))
            for a,b in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)):
                glVertex3f(x+a,h,z+b)
        for x,z,dx,dz in boundary_faces(maze):
            for lo,hi,col in ((0.,.12,(.27,.16,.08)),(2.32,heights[x,z],(.48,.35,.22))):
                glColor3f(*col)
                for u,y in ((-.5,lo),(.5,lo),(.5,hi),(-.5,hi)):
                    glVertex3f(x+dx*.50-dz*u,y,z+dz*.50+dx*u)
            if (x,z,dx,dz) in raised:
                glColor3f(.166,.099,.056)
                for u,y in ((-.5,.12),(.5,.12),(.5,2.32),(-.5,2.32)):
                    glVertex3f(x+dx*.63-dz*u,y,z+dz*.63+dx*u)
            # Seal the top and bottom of the recessed bookcase.
            glColor3f(.30,.18,.10)
            for y in (.12,2.32):
                for depth,u in ((.50,-.5),(.63,-.5),(.63,.5),(.50,.5)):
                    glVertex3f(x+dx*depth-dz*u,y,z+dz*depth+dx*u)
            # Close the lateral bookcase recess at both ends.
            glColor3f(.30,.18,.10)
            for u in (-.5,.5):
                for depth,y in ((.50,.12),(.63,.12),(.63,2.32),(.50,2.32)):
                    glVertex3f(x+dx*depth-dz*u,y,z+dz*depth+dx*u)
        glEnd()
        self.draw_ceiling_steps(heights,(.39,.28,.17))
        # Keep the sealed step, then articulate its tall side with a
        # shallow segmental timber surround entirely above headroom.
        glBegin(GL_QUADS)
        for step in transition_arches(ceiling_steps(heights)):
            for color,quad in transition_arch_quads(*step):
                glColor3f(*color)
                for p in quad:glVertex3f(*p)
        glEnd()
        for x,z,dx,dz in detail:
            def panel(u,y,w,h,depth,color,offset=.53):
                self.box((x+dx*offset-dz*u,y,z+dz*offset+dx*u),
                         (depth if dx else w,h,w if dx else depth),color)
            for y in (.16,.58,1.0,1.42,1.84,2.26):
                panel(0.,y,.96,.036,.058,(.33,.177,.085))
                panel(0.,y+.013,.93,.011,.016,(.46,.287,.153),.514)
            for u in (-.46,.46):
                panel(u,1.23,.055,2.18,.06,(.35,.20,.10))
            # Representative near-entrance shelves get real raised spines.
            if (x,z,dx,dz) in raised:
                for u,y,w,h,col in books(x,z,dx,dz,seed):
                    setback=.565+.012*(int(abs(u)*790+x*3+z*5)%4)/3
                    panel(u,y,w,h,.042,col,setback)
                    if w>.048 and int(abs(u)*698+x+z)%3!=0:
                        for offset in (-.33,.28):
                            panel(u,y+h*offset,w*.73,.009,.004,(.47,.32,.15),setback-.022)
        # A diffuser is a luminous surface, not a conventionally shaded box.
        # Keep its existing dimensions and fog/depth behavior. Only the visible
        # underside is near-white so bloom stays localized to the actual lamps.
        def diffuser(x,y,z,width,depth):
            glColor3f(1.,.96,.84)
            glBegin(GL_QUADS)
            for a,b in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5)):
                glVertex3f(x+a*width,y,z+b*depth)
            glEnd()
        # Wide reading bays have taller ceilings and suspended brass fixtures.
        for (x,z),h in fixtures.items():
            bay=h>LIB_CEILING
            if bay:
                if (x,z) in vaults:
                    self.box((x,h+VAULT_RISE*.5-.015,z),(.035,VAULT_RISE+.03,.035),(.46,.30,.13))
                self.box((x,h-.035,z),(.24,.07,.19),(.36,.232,.094))
                self.box((x,h-.22,z),(.026,.39,.026),(.56,.39,.17))
                self.box((x,h-.441,z),(.44,.052,.25),(.45,.30,.12))
                self.box((x,h-.478,z),(.53,.036,.32),(.67,.47,.21))
                self.box((x,h-.506,z),(.468,.024,.258),(1.,.84,.53))
                for dx in (-.193,.193):
                    self.box((x+dx,h-.52,z),(.013,.011,.259),(.54,.36,.15))
                diffuser(x,h-.5185,z,.468,.258)
            else:
                self.box((x,h-.035,z),(.46,.055,.30),(.46,.29,.12))
                self.box((x,h-.07,z),(.37,.025,.23),(1.,.89,.67))
                diffuser(x,h-.083,z,.37,.23)
        x,z=end
        self.box((x,.012,z),(.56,.024,.56),(.68,.51,.24))
        glColor3f(1,1,1)

    def draw_bamboo(self,maze,end,seed):
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D,self.bamboo_textures['ground'])
        glBegin(GL_QUADS)
        for z,row in enumerate(maze):
            for x,solid in enumerate(row):
                for a,b in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5)):
                    glColor3f(*(v*(.66 if solid else 1.) for v in dapple(x+a,z+b,seed)))
                    glTexCoord2f(x+a,z+b);glVertex3f(x+a,0.,z+b)
        glEnd()
        # Low undergrowth fills every solid boundary even on huge mazes.
        glBindTexture(GL_TEXTURE_2D,self.bamboo_textures['brush'])
        self.draw_woodland_bank_joins(maze,seed,True)
        glDisable(GL_TEXTURE_2D)
        culms=tuple(plan_culms(maze,seed))
        glBegin(GL_QUADS)
        for c in culms:
            for color,quad in culm_quads(c):
                glColor3f(*color)
                for p in quad:glVertex3f(*p)
        glEnd()
        glBegin(GL_TRIANGLES)
        for c in culms[::2][:MAX_LEAF_SPRAYS]:
            for color,tri in bamboo_leaves(c):
                glColor3f(*color)
                for p in tri:glVertex3f(*p)
        glEnd()
        x,z=end
        self.box((x,.014,z),(.56,.028,.56),(.45,.59,.31))
        glColor3f(1,1,1)

    def draw_alpine(self,maze,end,seed):
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D,self.alpine_textures['snow'])
        glBegin(GL_QUADS)
        for z,row in enumerate(maze):
            for x,solid in enumerate(row):
                if solid:continue
                tone=(.92,.82,.97)[jungle_region(x,z,seed)]
                glColor3f(tone*.96,tone,tone)
                for a,b in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5)):
                    glTexCoord2f(x+a,z+b);glVertex3f(x+a,0.,z+b)
        glEnd()
        glBegin(GL_QUADS)
        for dx,dz,quad in bank_faces(maze,seed):
            for x,y,z in quad:
                tone=(.76 if dx else .87)*(.82+.18*min(1.,y))
                glColor3f(tone*.94,tone,tone)
                glTexCoord2f((z if dx else x)*.8,y*.9);glVertex3f(x,y,z)
        glEnd()
        glColor3f(.98,.99,1.)
        glBegin(GL_TRIANGLES)
        for tri in bank_caps(maze,seed):
            for x,y,z in tri:
                glTexCoord2f(x,z);glVertex3f(x,y,z)
        glEnd()
        # Weathered exposed granite with a snow cap, wholly inside solid cells.
        glBindTexture(GL_TEXTURE_2D,self.alpine_textures['granite'])
        glBegin(GL_QUADS)
        for x,z,y,r,h in boulders(maze,seed):
            for i in range(7):
                a,b=i*math.tau/7,(i+1)*math.tau/7
                shade=.72+.18*math.cos(a-.9)
                glColor3f(shade,shade,shade)
                for angle,t,u in ((a,0,i/7),(b,0,(i+1)/7),(b,1,(i+1)/7),(a,1,i/7)):
                    radius=r*(1-.38*t)
                    glTexCoord2f(u,t);glVertex3f(x+radius*math.cos(angle),y+h*t,z+radius*math.sin(angle))
        glEnd()
        glBindTexture(GL_TEXTURE_2D,self.alpine_textures['snow'])
        glBegin(GL_TRIANGLES)
        for x,z,y,r,h in boulders(maze,seed):
            for i in range(7):
                a,b=i*math.tau/7,(i+1)*math.tau/7
                glColor3f(.94,.97,1.)
                for p in ((x,y+h+.10,z),(x+r*.62*math.cos(a),y+h,z+r*.62*math.sin(a)),(x+r*.62*math.cos(b),y+h,z+r*.62*math.sin(b))):
                    glTexCoord2f(p[0],p[2]);glVertex3f(*p)
        glEnd()
        trees=tuple(plan_pines(maze,seed))
        glBindTexture(GL_TEXTURE_2D,self.alpine_textures['bark'])
        glBegin(GL_QUADS)
        for tree in trees:
            for i in range(8):
                a,b=i*math.tau/8,(i+1)*math.tau/8
                tone=.55+.18*math.cos(a-.9)
                glColor3f(tone,tone,tone)
                for angle,t,u in ((a,0,i/8),(b,0,(i+1)/8),(b,1,(i+1)/8),(a,1,i/8)):
                    rr=.085*(1-.65*t)
                    glTexCoord2f(u,t*2);glVertex3f(tree.x+rr*math.cos(angle),tree.base+tree.height*t,tree.z+rr*math.sin(angle))
        glEnd()
        glDisable(GL_TEXTURE_2D)
        glBegin(GL_TRIANGLES)
        for tree in trees:
            for color,tri in pine_mesh(tree):
                glColor3f(*color)
                for p in tri:glVertex3f(*p)
        glEnd()
        x,z=end
        self.box((x,.014,z),(.56,.028,.56),(.46,.57,.65))
        glColor3f(1,1,1)

    def draw_redwood(self,maze,end,seed):
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D,self.redwood_textures['trail'])
        glBegin(GL_QUADS)
        for z,row in enumerate(maze):
            for x,solid in enumerate(row):
                tone=(.84,.80,.66)[jungle_region(x,z,seed)]*(.65 if solid else 1.)
                glColor3f(tone,tone,tone*.92)
                for a,b in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5)):
                    glTexCoord2f(x+a,z+b);glVertex3f(x+a,0.,z+b)
        glEnd()
        glBindTexture(GL_TEXTURE_2D,self.redwood_textures['foliage'])
        self.draw_woodland_bank_joins(maze,seed,True)
        glBegin(GL_QUADS)
        for x,z,dx,dz in boundary_faces(maze):
            h=brush_height(x+dx,z+dz,seed)
            for i in range(4):
                a=-.5+i/4;b=a+.25
                for u,t in ((a,0),(b,0),(b,1),(a,1)):
                    y=h*(.68+.32*math.cos(u*math.tau)**2)*t
                    d=.51+.18*t
                    glColor3f(.51+.14*t,.67+.22*t,.45+.11*t)
                    glTexCoord2f(u+.5,t);glVertex3f(x+dx*d-dz*u,y,z+dz*d+dx*u)
        glEnd()
        ferns,trees=plan_forest(maze,seed)
        glBindTexture(GL_TEXTURE_2D,self.redwood_textures['bark'])
        glBegin(GL_QUADS)
        for tree in trees:
            for i in range(12):
                a,b=i*math.tau/12,(i+1)*math.tau/12
                tone=.72+.18*math.cos(a-.9)
                glColor3f(tone,tone,tone)
                for angle,y,r,u in ((a,0,tree.radius,i/12),(b,0,tree.radius,(i+1)/12),
                                    (b,tree.height,tree.radius*.35,(i+1)/12),(a,tree.height,tree.radius*.35,i/12)):
                    glTexCoord2f(u,y*.55);glVertex3f(tree.x+r*math.cos(angle),y,tree.z+r*math.sin(angle))
        glEnd()
        glDisable(GL_TEXTURE_2D)
        glBegin(GL_TRIANGLES)
        for fern in ferns:
            for color,tri in fern_mesh(fern):
                glColor3f(*color)
                for p in tri:glVertex3f(*p)
        for tree in trees:
            for color,tri in crown_mesh(tree):
                glColor3f(*color)
                for p in tri:glVertex3f(*p)
        glEnd()
        x,z=end
        self.box((x,.016,z),(.60,.032,.60),(.38,.43,.31))
        glColor3f(1,1,1)

    def draw_jungle(self,maze,end,seed):
        # The trail floor is continuous and dirt-textured. Solid cells have
        # darker leaf-litter ground instead of architectural wall blocks.
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D,self.jungle_textures['trail'])
        glBegin(GL_QUADS)
        for z,row in enumerate(maze):
            for x,solid in enumerate(row):
                tint=((.91,.88,.71),(.73,.83,.72),(1.,.94,.77))[jungle_region(x,z,seed)]
                glColor3f(*(v*(.56 if solid else 1.) for v in tint))
                for a,b in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5)):
                    glTexCoord2f(x+a,z+b)
                    glVertex3f(x+a,0.,z+b)
        glEnd()
        # Full inexpensive coverage on every trail boundary, shaped as
        # uneven vegetation banks with angled leaf-textured surfaces.
        glBindTexture(GL_TEXTURE_2D,self.jungle_textures['foliage'])
        self.draw_woodland_bank_joins(maze,seed)
        glBegin(GL_QUADS)
        for x,z,dx,dz in boundary_faces(maze):
            height=edge_height(x,z,dx,dz,seed)
            tint=((.77,.94,.77),(.67,.87,.78),(.96,1.,.80))[jungle_region(x,z,seed)]
            for i in range(3):
                a=-.5+i/3
                b=a+1/3
                for u,t,v in ((a,0,0),(b,0,0),(b,1,1),(a,1,1)):
                    top=height*(.91+.09*math.cos((u+.5)*math.tau))
                    depth=.52+.055*math.sin((u+.5)*math.tau)**2+.16*t
                    glColor3f(*(c*(.61+.39*t) for c in tint))
                    glTexCoord2f(u+.5,v*1.3)
                    glVertex3f(x+dx*depth-dz*u,top*t,z+dz*depth+dx*u)
        glEnd()
        ferns,trees=plan_plants(maze,seed)
        glBindTexture(GL_TEXTURE_2D,self.jungle_textures['bark'])
        glBegin(GL_QUADS)
        for tree in trees:
            for i in range(9):
                a,b=i*math.tau/9,(i+1)*math.tau/9
                glColor3f(*((.70+.19*math.cos(a-.8),)*3))
                for angle,y,r,u in ((a,0,tree.radius,i/9),(b,0,tree.radius,(i+1)/9),
                                    (b,tree.height,tree.radius*.58,(i+1)/9),(a,tree.height,tree.radius*.58,i/9)):
                    glTexCoord2f(u,y*.7)
                    glVertex3f(tree.x+r*math.cos(angle),y,tree.z+r*math.sin(angle))
        glEnd()
        glDisable(GL_TEXTURE_2D)
        glBegin(GL_TRIANGLES)
        for plant in ferns:
            for color,tri in fern_mesh(plant):
                glColor3f(*color)
                for point in tri:
                    glVertex3f(*point)
        for tree in trees:
            for color,tri in canopy_mesh(tree):
                glColor3f(*color)
                for point in tri:
                    glVertex3f(*point)
        glEnd()
        # An engraved low-profile mossy waypoint; no new collision body.
        x,z=end
        glBegin(GL_TRIANGLES)
        for i in range(12):
            a,b=i*math.tau/12,(i+1)*math.tau/12
            glColor3f(.44,.61,.30)
            for point in ((x,.009,z),(x+.31*math.cos(a),.009,z+.31*math.sin(a)),(x+.31*math.cos(b),.009,z+.31*math.sin(b))):
                glVertex3f(*point)
        glEnd()
        glColor3f(1,1,1)

    def draw_outdoor_coping(self,maze):
        # Cap existing solid cells; trim lies within the original wall footprint.
        # No new collision geometry or additional walking obstacles.
        glDisable(GL_TEXTURE_2D)
        glBegin(GL_QUADS)
        for z,row in enumerate(maze):
            for x,solid in enumerate(row):
                if not solid:
                    continue
                color=(.45,.36,.26) if self.theme_name=='sanctuary' else (.30,.37,.46)
                glColor3f(*color)
                for dx,dz in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)):
                    glVertex3f(x+dx,1.402,z+dz)
        glEnd()
        self.wall_band(maze,1.32,1.395,(.52,.38,.23) if self.theme_name=='sanctuary' else (.30,.38,.48),inset=.004)

    def draw_overgrowth(self,maze,end,seed):
        # Wall tops restore visible ruined masonry above the original corridor faces.
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D,self.moss_texture)
        glColor3f(.77,.83,.70)
        glBegin(GL_QUADS)
        for z,row in enumerate(maze):
            for x,wall in enumerate(row):
                if wall:
                    for dx,dz in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)):
                        glTexCoord2f(dx+.5,dz+.5)
                        glVertex3f(x+dx,1.4,z+dz)
        glEnd()
        glDisable(GL_TEXTURE_2D)
        glBegin(GL_TRIANGLES)
        for vine in plan_vines(maze,seed):
            for color,triangle in vine_mesh(vine):
                glColor3f(*color)
                for point in triangle:
                    glVertex3f(*point)
        glEnd()
        # Angular foliage crowns use overlapping faceted ellipsoids, with
        # a bounded silhouette and no transparent overdraw.
        for x,z,h in courtyard_trees(maze,seed):
            self.box((x,h/2,z),(.16,h,.16),(.29,.23,.15))
            for ox,oz,y,radius in ((0,0,h,.67),(-.34,.1,h-.12,.43),(.31,-.12,h-.08,.49)):
                glBegin(GL_TRIANGLES)
                center=(x+ox,y,z+oz)
                for i in range(10):
                    a,b=math.tau*i/10,math.tau*(i+1)/10
                    p=(center[0]+radius*math.cos(a),y,center[2]+radius*math.sin(a))
                    q=(center[0]+radius*math.cos(b),y,center[2]+radius*math.sin(b))
                    glColor3f(.20+.035*(i%3),.35+.045*(i%3),.16)
                    for tri in (((center[0],y+.48,center[2]),p,q),((center[0],y-.30,center[2]),q,p)):
                        for point in tri:
                            glVertex3f(*point)
                glEnd()
        # A small engraved destination stone, flush with the ground.
        x,z=end
        glColor3f(.69,.76,.51)
        glBegin(GL_TRIANGLES)
        for i in range(8):
            a,b=math.tau*i/8,math.tau*(i+1)/8
            for p in ((x,.012,z),(x+.31*math.cos(a),.012,z+.31*math.sin(a)),(x+.31*math.cos(b),.012,z+.31*math.sin(b))):
                glVertex3f(*p)
        glEnd()

    def draw_offices(self,maze,end,seed):
        lamps,light=light_plan(maze,seed)
        self.lamp_pools=tuple((lamp,self.lamp_pool_faces(maze,lamp.cells))
                              for lamp in failing_lamps(maze,lamps,seed))
        glEnable(GL_TEXTURE_2D)
        for variant in (False,True) if self.environment_detail else (False,):
            glBindTexture(GL_TEXTURE_2D,self.textile_variants['carpet_texture'] if variant else self.carpet_texture)
            glBegin(GL_QUADS)
            for (x,z),brightness in light.items():
                if self.environment_detail and (zone_index(x,z,self.environment_seed)==1)!=variant:
                    continue
                glColor3f(*self.zone_color('floor',x,z,(brightness*.92,)*3))
                for dx,dz,u,v in ((-.5,-.5,0,0),(-.5,.5,0,2),(.5,.5,2,2),(.5,-.5,2,0)):
                    glTexCoord2f(u,v)
                    glVertex3f(x+dx,0,z+dz)
            glEnd()
        for variant in (False,True) if self.environment_detail else (False,):
            glBindTexture(GL_TEXTURE_2D,self.textile_variants['wallpaper_texture'] if variant else self.wallpaper_texture)
            glBegin(GL_QUADS)
            for (x,z),brightness in light.items():
                if self.environment_detail and (zone_index(x,z,self.environment_seed)==1)!=variant:
                    continue
                for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
                    if not maze[z+dz][x+dx]:
                        continue
                    a=(x+dx*.5-dz*.5,z+dz*.5+dx*.5)
                    b=(x+dx*.5+dz*.5,z+dz*.5-dx*.5)
                    shade=brightness*(.91 if dx else .98)
                    for (px,pz),y,u,v,gradient in ((a,0,0,0,.72),(b,0,2,0,.72),
                        (b,CEILING_HEIGHT,2,3,1.),(a,CEILING_HEIGHT,0,3,1.)):
                        glColor3f(*self.zone_color('wall',x,z,(shade*gradient,)*3))
                        glTexCoord2f(u,v)
                        glVertex3f(px,y,pz)
            glEnd()
        glDisable(GL_TEXTURE_2D)
        # Suspended tile ceiling and flush grid. No obstacles in the walking strip.
        glBegin(GL_QUADS)
        for (x,z),brightness in light.items():
            tone=.78*brightness
            glColor3f(tone,tone*.98,tone*.88)
            for dx,dz in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)):
                glVertex3f(x+dx,CEILING_HEIGHT,z+dz)
        glEnd()
        glBegin(GL_QUADS)
        for (x,z),brightness in light.items():
            tone=.36*brightness
            glColor3f(tone,tone,tone*.91)
            for x0,x1,z0,z1 in ((-.5,.5,-.5,-.486),(-.5,.5,.486,.5),
                (-.5,-.486,-.5,.5),(.486,.5,-.5,.5)):
                for dx,dz in ((x0,z0),(x1,z0),(x1,z1),(x0,z1)):
                    glVertex3f(x+dx,CEILING_HEIGHT-.002,z+dz)
        glEnd()
        # Fluorescent light geometry is static; light pools are baked-style vertex colors.
        for x,z in sorted(lamps):
            self.box((x,(CEILING_HEIGHT+LAMP_BOTTOM)/2,z),
                     (.56,CEILING_HEIGHT-LAMP_BOTTOM,.32),(.55,.54,.46))
            glColor3f(*self.zone_color('fixture',x,z,(.99,.97,.83)))
            glBegin(GL_QUADS)
            for a,b in ((-.245,-.125),(.245,-.125),(.245,.125),(-.245,.125)):
                glVertex3f(x+a,LAMP_BOTTOM-.001,z+b)
            glEnd()
        x,z=end
        glColor3f(.58,.64,.31)
        glBegin(GL_QUADS)
        for dx,dz in ((-.32,-.32),(.32,-.32),(.32,.32),(-.32,.32)):
            glVertex3f(x+dx,.004,z+dz)
        glEnd()
        glColor3f(1,1,1)

    @staticmethod
    def lamp_pool_faces(maze,cells):
        # Exactly match the existing floor, ceiling and exposed wall geometry.
        faces=[]
        for x,z in cells:
            faces.append(tuple((x+a,0,z+b) for a,b in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5))))
            faces.append(tuple((x+a,CEILING_HEIGHT,z+b) for a,b in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))))
            for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
                if maze[z+dz][x+dx]:
                    a=(x+dx*.5-dz*.5,z+dz*.5+dx*.5)
                    b=(x+dx*.5+dz*.5,z+dz*.5-dx*.5)
                    faces.append(tuple((px,y,pz) for (px,pz),y in ((a,0),(b,0),(b,CEILING_HEIGHT),(a,CEILING_HEIGHT))))
        return tuple(faces)

    def draw_failing_lamps(self,seconds):
        # Depth equality restricts the dimming to existing visible surfaces;
        # foreground relics, fittings and occluding walls retain their own depth.
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
        glDepthFunc(GL_EQUAL)
        glBegin(GL_QUADS)
        for lamp,faces in self.lamp_pools:
            dim=lamp.dim(seconds)
            glColor4f(0,0,0,MAX_POOL_DIM*dim)
            for face in faces:
                for vertex in face:
                    glVertex3f(*vertex)
            x,z=lamp.cell
            glColor4f(0,0,0,MAX_PANEL_DIM*dim)
            for a,b in ((-.245,-.125),(.245,-.125),(.245,.125),(-.245,.125)):
                glVertex3f(x+a,LAMP_BOTTOM-.001,z+b)
        glEnd()
        glDepthFunc(GL_LESS)
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)
        glColor4f(1,1,1,1)

    @staticmethod
    def box(center,size,color):
        x,y,z=center
        a,b,c=(v*.5 for v in size)
        v=[(x-a,y-b,z-c),(x+a,y-b,z-c),(x+a,y+b,z-c),(x-a,y+b,z-c),
           (x-a,y-b,z+c),(x+a,y-b,z+c),(x+a,y+b,z+c),(x-a,y+b,z+c)]
        glBegin(GL_QUADS)
        for face,shade in (((0,1,2,3),.82),((4,7,6,5),.92),((0,4,5,1),.65),
                           ((3,2,6,7),1.),((0,3,7,4),.76),((1,5,6,2),.70)):
            glColor3f(*(min(1.,channel*shade) for channel in color))
            for i in face:
                glVertex3f(*v[i])
        glEnd()

    def draw_landmarks(self,maze,end,seed):
        accents=((.9,.62,.23),(.36,.76,.68),(.78,.41,.22))
        for threshold in plan_thresholds(maze,(1,1),end,seed):
            colors={"stone":(.24,.20,.17),"bronze":(.58,.37,.17),
                    "accent":accents[threshold.accent]}
            for center,size,material in threshold_boxes(threshold):
                self.box(center,size,colors[material])
        # Inlaid destination seal: concentric rings and compass-like rays,
        # just above the floor, leaving every approach physically open.
        x,z=end
        for radius,width,color in ((.43,.032,(.35,.23,.11)),(.34,.028,(.95,.70,.28)),
                                    (.22,.018,(.95,.70,.28))):
            glColor3f(*color)
            glBegin(GL_QUAD_STRIP)
            for i in range(49):
                angle=math.tau*i/48
                for r in (radius-width,radius):
                    glVertex3f(x+math.cos(angle)*r,.009,z+math.sin(angle)*r)
            glEnd()
        glColor3f(.94,.71,.29)
        glBegin(GL_TRIANGLES)
        for i in range(8):
            angle=math.tau*i/8
            for r,theta in ((.30,angle),(.09,angle-.18),(.09,angle+.18)):
                glVertex3f(x+math.cos(theta)*r,.011,z+math.sin(theta)*r)
        glEnd()

    @staticmethod
    def draw_encounter(pose):
        (x,z),(dx,dz),alpha=pose
        # A depth-tested silhouette in corridor space, with no collision body.
        # Two layers give the hooded figure a dim, cool rim against dark walls.
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
        def polygon(points,color,offset=0.):
            glColor4f(*color,alpha)
            glBegin(GL_POLYGON)
            for u,y in points:
                glVertex3f(x-dz*u-dx*offset,y,z+dx*u-dz*offset)
            glEnd()
        polygon(((-.21,.13),(.21,.13),(.13,.79),(.08,.96),(-.08,.96),(-.13,.79)),(.16,.26,.29))
        polygon(((-.185,.15),(.185,.15),(.105,.77),(.065,.91),(-.065,.91),(-.105,.77)),(.035,.05,.065),.003)
        polygon(((-.102,.86),(.102,.86),(.115,1.01),(.065,1.13),(-.065,1.13),(-.115,1.01)),(.19,.30,.33),.004)
        polygon(((-.073,.90),(.073,.90),(.078,1.015),(.038,1.08),(-.038,1.08),(-.078,1.015)),(.025,.035,.045),.007)
        polygon(((-.12,.04),(-.04,.04),(-.04,.22),(-.12,.22)),(.045,.065,.075),.008)
        polygon(((.04,.04),(.12,.04),(.12,.22),(.04,.22)),(.045,.065,.075),.008)
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)
        glColor4f(1,1,1,1)

    @staticmethod
    def draw_threshold(pose):
        (x,z),(dx,dz),alpha=pose
        # A short-lived, depth-tested architectural apparition. It does not
        # modify topology, unlock a secret world, or replace opaque geometry.
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
        def panel(left,right,bottom,top,offset,color,opacity):
            glColor4f(*color,alpha*opacity)
            glBegin(GL_QUADS)
            for u,y in ((left,bottom),(right,bottom),(right,top),(left,top)):
                glVertex3f(x-dz*u-dx*offset,y,z+dx*u-dz*offset)
            glEnd()
        try:
            panel(-.37,.37,.035,1.46,0.,(.025,.045,.065),.92)
            for u in (-.35,.29):
                panel(u,u+.06,.035,1.46,.006,(.42,.66,.70),.85)
                panel(u+.015,u+.032,.05,1.43,.012,(.68,.91,.89),.9)
            panel(-.35,.35,1.39,1.46,.008,(.48,.73,.75),.95)
            panel(-.28,.28,.08,.13,.01,(.24,.44,.48),.7)
            # An inset receding opening and unreachable warm light.
            panel(-.20,.20,.17,1.30,.014,(.06,.10,.15),.88)
            panel(-.09,.09,.34,1.12,.020,(.13,.24,.31),.7)
            panel(-.025,.025,.53,.88,.025,(.85,.70,.40),.88)
        finally:
            glDepthMask(GL_TRUE)
            glDisable(GL_BLEND)
            glColor4f(1,1,1,1)

    def render(self,fade=0.0,encounter=None,atmosphere=NEUTRAL,threshold=False):
        reflected=False
        mall_reflected=False
        if self.theme_name=='mall' and self.mall_reflections and self.ensure_mall_reflection():
            mall_reflected=self.render_pool_reflection(atmosphere,plane=0.)
        if self.theme_name in ('poolrooms','swamp') and self.pool_reflections:
            reflected=self.render_pool_reflection(atmosphere,plane=SWAMP_WATER if self.theme_name=='swamp' else WATER)
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT)
        if self.theme_name not in ('backrooms','poolrooms','hotel','mall','tower','transit','grandhotel','library'):
            self.sky(atmosphere)
        glMatrixMode(GL_PROJECTION)
        glLoadMatrixf(self.camera.get_projection_matrix().flatten("F"))
        glMatrixMode(GL_MODELVIEW)
        glLoadMatrixf(self.camera.get_view_matrix().flatten("F"))
        if self.theme['fog'] is not None:
            glFogfv(GL_FOG_COLOR,(*self.theme['fog'],1.0))
            glFogi(GL_FOG_MODE,GL_EXP2)
            glFogf(GL_FOG_DENSITY,atmosphere.fog_density)
            glEnable(GL_FOG)
        glCallList(self.display_list)
        if self.theme_name=='transit' and self.transit_trains:
            self.draw_transit_train(atmosphere.transit_time)
        if mall_reflected:
            self.draw_mall_reflection(atmosphere)
        if self.contact_enabled and self.theme_name in INTERIORS:
            self.contact.draw(self.camera)
        if self.theme_name in ('poolrooms','swamp'):
            if self.theme_name=='poolrooms' and self.pool_caustics:
                self.draw_caustics(atmosphere)
            if reflected:
                self.draw_reflective_water(atmosphere)
            else:
                self.draw_pool_water(atmosphere.water_offset)
        if self.theme_name=='backrooms' and atmosphere.lamp_time is not None:
            self.draw_failing_lamps(atmosphere.lamp_time)
        if self.shafts_enabled:
            self.shafts.draw(self.camera,self.theme_name,atmosphere,self.lamp_pools)
        if encounter:
            if threshold:
                self.draw_threshold(encounter)
            else:
                self.draw_encounter(encounter)
        glDisable(GL_FOG)
        if self.bloom_enabled:
            self.bloom.draw(self.theme_name)
        # Compose the slow ambient dip and passage fade in one screen quad.
        alpha=1-(1-fade)*(1-atmosphere.dim)
        if alpha>0:
            self.fade_overlay(alpha)

    @staticmethod
    def fade_overlay(alpha):
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA)
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        glColor4f(0,0,0,min(1.,alpha))
        glBegin(GL_QUADS)
        for x,y in ((-1,-1),(1,-1),(1,1),(-1,1)):
            glVertex2f(x,y)
        glEnd()
        glColor4f(1,1,1,1)
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)

    def close(self):
        if self.desert_textures:
            glDeleteTextures(list(self.desert_textures.values()))
        if self.swamp_textures:
            glDeleteTextures(list(self.swamp_textures.values()))
        if self.library_textures:
            glDeleteTextures(list(self.library_textures.values()))
        if self.bamboo_textures:
            glDeleteTextures(list(self.bamboo_textures.values()))
        if self.alpine_textures:
            glDeleteTextures(list(self.alpine_textures.values()))
        if self.redwood_textures:
            glDeleteTextures(list(self.redwood_textures.values()))
        if self.jungle_textures:
            glDeleteTextures(list(self.jungle_textures.values()))
        if self.environment_skies:
            glDeleteTextures(list(self.environment_skies.values()))
        if self.textile_variants:
            glDeleteTextures(list(self.textile_variants.values()))
        if self.outdoor_masonry:
            glDeleteTextures(list(self.outdoor_masonry.values()))
        self.shafts.close()
        self.bloom.close()
        self.contact.close()
        self.release_reflection()
        if self.caustic_program:
            glDeleteProgram(self.caustic_program)
        glDeleteLists(self.caustic_list,1)
        glDeleteLists(self.display_list,1)
        glDeleteLists(self.water_list,1)
        glDeleteLists(self.train_list,1)
        glDeleteLists(self.mall_floor_list,1)
        if self.mall_program:
            glDeleteProgram(self.mall_program)
        glDeleteBuffers(1,[self.vbo])
        glDeleteVertexArrays(1,[self.vao])
        glDeleteProgram(self.program)
        glDeleteTextures([self.wall_texture,self.skybox_texture,self.wallpaper_texture,self.carpet_texture,self.moss_texture,self.garden_texture,self.astral_sky,self.marble_texture,self.pool_tile,self.pool_water,self.hotel_carpet,self.hotel_wallpaper,self.mall_floor,self.concrete,self.tread_texture,self.transit_sign])
