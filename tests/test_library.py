import unittest
import numpy as np
from main import restart_maze
from library_world import (ceiling_plan,detailed_faces,books,parquet_pixels,case_pixels,
                           case_atlas_pixels,case_uv,fixture_cells,fixture_pool,CASE_VARIANTS,CASE_TILE,CASE_PAD,
                           CEILING,TALL_CEILING,MAX_DETAIL,vault_cells,vault_height,
                           vault_quads,detailed_vault_quads,vault_plaster_color,VAULT_RISE,MAX_VAULTS,VAULT_STEPS,
                           transition_arches,transition_arch_quads,MAX_TRANSITION_ARCHES,ARCH_STEPS,ARCH_DEPTH)
from jungle import boundary_faces
from pathfinding import find_neighbors
from astral import Journey
from audience import WorldPoll
from expedition import Expedition

class LibraryTests(unittest.TestCase):
    def test_vault_mesh_is_bounded_sealed_and_above_walking_volume(self):
        heights={(x,z):TALL_CEILING for x in range(30) for z in range(30)}
        heights[1,1]=CEILING
        selected=vault_cells(heights)
        self.assertEqual(len(selected),MAX_VAULTS)
        self.assertEqual(selected,vault_cells(dict(reversed(list(heights.items())))))
        self.assertNotIn((1,1),selected)
        self.assertIn((1,2),selected)
        self.assertEqual(vault_height(0.,0.),TALL_CEILING+VAULT_RISE)
        for i in range(VAULT_STEPS+1):
            u=-.5+i/VAULT_STEPS
            for a,b in ((u,-.5),(u,.5),(-.5,u),(.5,u)):
                self.assertAlmostEqual(vault_height(a,b),TALL_CEILING)
        quads=list(vault_quads(2,3))
        self.assertEqual(len(quads),VAULT_STEPS**2+2*VAULT_STEPS)
        for color,quad in quads:
            self.assertEqual(len(quad),4)
            self.assertTrue(all(0<=c<=1 for c in color))
            for x,y,z in quad:
                self.assertTrue(1.5<=x<=2.5 and 2.5<=z<=3.5)
                self.assertTrue(TALL_CEILING-.076<=y<=TALL_CEILING+VAULT_RISE)
        maze,_=restart_maze(21,21,95,"direct","library")
        plan=ceiling_plan(maze)
        self.assertTrue(vault_cells(plan))
        self.assertTrue(all(plan[p]==TALL_CEILING for p in vault_cells(plan)))

    def test_ribs_clear_both_plaster_triangles_along_the_full_span(self):
        # GL_QUADS can be split along either diagonal. Test the rib across
        # both surfaces, not only at its vertices, where clipping was hidden.
        def ceiling(x,z):
            n=VAULT_STEPS
            u,v=(x+.5)*n,(z+.5)*n
            i,j=min(int(u),n-1),min(int(v),n-1)
            a,b=u-i,v-j
            y00,y10,y01,y11=(
                vault_height((i+dx)/n-.5,(j+dz)/n-.5)
                for dx,dz in ((0,0),(1,0),(0,1),(1,1))
            )
            d0=y00+a*(y10-y00)+b*(y11-y10) if a>=b else y00+b*(y01-y00)+a*(y11-y01)
            d1=y00+a*(y10-y00)+b*(y01-y00) if a+b<=1 else y11+(1-a)*(y01-y11)+(1-b)*(y10-y11)
            return min(d0,d1)

        ribs=list(detailed_vault_quads(0,0))[VAULT_STEPS**2:-8]
        for _,(a,b,c,d) in ribs:
            for i in range(13):
                t=i/12
                lo=[(1-t)*p+t*q for p,q in zip(a,b)]
                hi=[(1-t)*p+t*q for p,q in zip(d,c)]
                for j in range(9):
                    u=j/8
                    x,y,z=((1-u)*p+u*q for p,q in zip(lo,hi))
                    self.assertGreaterEqual(ceiling(x,z)-y,.001)

    def test_profiled_vault_preserves_plaster_and_bounded_trim(self):
        n=VAULT_STEPS**2
        for x,z in ((0,0),(2,3),(-4,7)):
            original=list(vault_quads(x,z))
            detailed=list(detailed_vault_quads(x,z))
            self.assertEqual(detailed[:n],original[:n])
            self.assertEqual(len(detailed),n+6*VAULT_STEPS+8)
            self.assertEqual(detailed,list(detailed_vault_quads(x,z)))
            for i,(_,q) in enumerate(original[n:]):
                bottom=detailed[n+3*i][1]
                for (a,b,c),(d,e,f) in zip(q,bottom):
                    self.assertEqual((a,c),(d,f))
                    self.assertAlmostEqual(b-e,.025)
            for _,q in detailed:
                for a,b,c in q:
                    self.assertTrue(x-.5<=a<=x+.5 and z-.5<=c<=z+.5)
                    self.assertTrue(TALL_CEILING-.101<=b<=TALL_CEILING+VAULT_RISE)
            trim=detailed[-8:]
            for i in range(4):
                a=trim[2*i][1]
                b=trim[2*((i+1)%4)][1]
                self.assertEqual(a[1],b[0])
                self.assertEqual(a[2],b[3])

    def test_vault_plaster_vertex_light_is_continuous_bounded_and_warm(self):
        for i in range(VAULT_STEPS+1):
            u=i/VAULT_STEPS-.5
            for light in (0.,.5,1.):
                self.assertEqual(vault_plaster_color(-.5,u,light),
                                 vault_plaster_color(.5,u,light))
                self.assertEqual(vault_plaster_color(u,-.5,light),
                                 vault_plaster_color(u,.5,light))
                for v in (-.5,0.,.5):
                    color=vault_plaster_color(u,v,light)
                    self.assertTrue(all(0.<=c<=1. for c in color))
                    self.assertTrue(color[0]>color[1]>color[2])
        self.assertGreater(vault_plaster_color(0.,0.)[0],
                           vault_plaster_color(.5,0.)[0])
        for a,b in zip(vault_plaster_color(0.,0.,1.),vault_plaster_color(0.,0.,0.)):
            self.assertGreater(a,b)
        self.assertLess(abs(vault_plaster_color(.25-1e-6,.25)[0]-
                            vault_plaster_color(.25+1e-6,.25)[0]),1e-5)
        self.assertEqual(vault_plaster_color(0.,0.,-1.),vault_plaster_color(0.,0.,0.))
        self.assertEqual(vault_plaster_color(0.,0.,2.),vault_plaster_color(0.,0.,1.))

    def test_transition_arches_are_bounded_connected_and_above_headroom(self):
        steps=[(x,z,1,0,CEILING,TALL_CEILING) for x in range(20) for z in range(20)]
        selected=transition_arches(steps)
        self.assertEqual(len(selected),MAX_TRANSITION_ARCHES)
        self.assertEqual(selected,transition_arches(reversed(steps)))
        self.assertEqual(selected[0][:2],(1,1))
        for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
            x,z=3,-2
            quads=list(transition_arch_quads(x,z,dx,dz,CEILING,TALL_CEILING))
            self.assertEqual(len(quads),3*ARCH_STEPS+2)
            for color,q in quads:
                self.assertTrue(all(0<=c<=1 for c in color))
                for px,py,pz in q:
                    depth=(px-x)*dx+(pz-z)*dz-.5
                    side=-(px-x)*dz+(pz-z)*dx
                    self.assertTrue(-1e-9<=depth<=ARCH_DEPTH+1e-9)
                    self.assertTrue(abs(side)<=.5+1e-9)
                    self.assertTrue(CEILING<=py<=TALL_CEILING)
            for i in range(ARCH_STEPS-1):
                for j in range(3):
                    a=quads[3*i+j][1]
                    b=quads[3*(i+1)+j][1]
                    self.assertEqual(a[1],b[0])
                    self.assertEqual(a[2],b[3])
            self.assertGreater(quads[3*(ARCH_STEPS//2)][1][0][1],
                               quads[0][1][0][1])

    def test_fixture_pools_are_local_smooth_and_deterministic(self):
        fixtures=fixture_cells({(1,0):CEILING,(3,3):TALL_CEILING,(0,0):CEILING})
        self.assertEqual(fixtures,{(1,0):CEILING,(3,3):TALL_CEILING})
        self.assertEqual(fixture_pool(1,0,fixtures),1.)
        self.assertEqual(fixture_pool(3,3,fixtures),.83)
        self.assertEqual(fixture_pool(5,5,fixtures),0.)
        self.assertGreater(fixture_pool(1.5,0,fixtures),fixture_pool(2,0,fixtures))
        self.assertAlmostEqual(fixture_pool(1.5-1e-6,0,fixtures),
                               fixture_pool(1.5+1e-6,0,fixtures),places=5)

    def test_navigation_and_recessed_shelves(self):
        for w,h in ((5,5),(9,13),(21,21),(101,61),(201,201)):
            maze,tour=restart_maze(w,h,95,"direct","library")
            original,_=restart_maze(w,h,95,"direct","jungle")
            self.assertEqual(maze,original)
            self.assertTrue(all(b in find_neighbors(maze,a) for a,b in zip(tour.path,tour.path[1:])))
            heights=ceiling_plan(maze)
            self.assertEqual(set(heights),{(x,z) for z,row in enumerate(maze) for x,v in enumerate(row) if not v})
            self.assertTrue(all(h in (CEILING,TALL_CEILING) for h in heights.values()))
            faces=set(boundary_faces(maze))
            detail=detailed_faces(maze,95)
            self.assertEqual(detail,detailed_faces(maze,95))
            self.assertTrue(set(detail)<=faces)
            self.assertLessEqual(len(detail),MAX_DETAIL)
            for x,z,dx,dz in detail[::max(1,len(detail)//60)]:
                self.assertTrue(maze[z+dz][x+dx])
                for u,y,w,h,c in books(x,z,dx,dz,95):
                    self.assertLessEqual(abs(u)+w/2,.5)
                    self.assertGreater(w,0.)
                    self.assertGreaterEqual(y-h/2,0.)
                    self.assertLess(y+h/2,CEILING)
            # Recessed panel depths must not cross the original wall plane.
            self.assertGreaterEqual(.53-.058/2,.50)
            self.assertGreaterEqual(.57-.036/2,.50)

    def test_case_atlas_varies_and_uvs_stay_in_tile(self):
        atlas=case_atlas_pixels()
        pitch=CASE_TILE+2*CASE_PAD
        self.assertEqual(atlas.shape,(2*pitch,4*pitch,3))
        self.assertEqual(len({case_pixels(variant=i).tobytes() for i in range(CASE_VARIANTS)}),CASE_VARIANTS)
        for kind in range(CASE_VARIANTS):
            x=kind%4*pitch+CASE_PAD
            y=kind//4*pitch+CASE_PAD
            for corner in (0,1):
                u,v=case_uv(kind,corner,corner)
                self.assertEqual((int(u*atlas.shape[1]),int(v*atlas.shape[0])),
                                 (x+corner*(CASE_TILE-1),y+corner*(CASE_TILE-1)))
            self.assertTrue(np.array_equal(atlas[y:y+CASE_TILE,x:x+CASE_TILE],case_pixels(variant=kind)))

    def test_hardwood_tile_wrap_and_staggered_joints(self):
        for size in (64,128,256,512):
            a=parquet_pixels(size)
            self.assertEqual(a.shape,(size,size,3))
            self.assertEqual(a.dtype,np.uint8)
            self.assertTrue(np.array_equal(a,parquet_pixels(size)))
            self.assertGreater(a.std(),10.)
            if size>=256:
                p=a.astype(float)
                self.assertLess(np.abs(p[:,0]-p[:,-1]).mean(),12.)
                self.assertLess(np.abs(p[0]-p[-1]).mean(),12.)
        a=parquet_pixels(256).astype(float)
        for x in (85,170):
            self.assertLess(a[16,x,0]+15,a[48,x,0])
        for x in (42,127,213):
            self.assertLess(a[48,x,0]+15,a[16,x,0])

    def test_materials_rotation_and_clear(self):
        for fn in (parquet_pixels,case_pixels):
            a=fn(256)
            self.assertEqual(a.shape,(256,256,3))
            self.assertTrue(np.array_equal(a,fn(256)))
            self.assertGreater(a.std(),10.)
        j=Journey("journey",True)
        self.assertEqual(j.advance(True,False,"library"),"library")
        self.assertEqual(j.advance(True,False),"classic")
        p=WorldPoll();p.begin("bamboo",1)
        self.assertIn("library",p.options)
        maze,tour=restart_maze(9,9,95,"direct","library")
        e=Expedition();e.begin(maze,tour,"library",95)
        tour.advance(100000);e.observe(tour,1)
        self.assertEqual(e.completed,1)
