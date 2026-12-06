import math
import numpy as np


class Camera:
    def __init__(self):
        self.position = [1.0,0.62,1.0]
        self.look_at = [1.0,0.62,0.0]
        self.up = [0,1,0]
        self.fov = 70
        self.aspect_ratio = 800/600
        self.near_plane = 0.04
        self.far_plane = 120.0

    def follow(self, position, yaw, elevation=0.):
        x,z = position
        self.position = [x,elevation+0.62,z]
        self.look_at = [x+math.sin(yaw),elevation+0.62,z-math.cos(yaw)]

    def get_projection_matrix(self):
        f = 1.0 / np.tan(np.radians(self.fov)/2)
        n,z = self.near_plane,self.far_plane
        return np.array([[f/self.aspect_ratio,0,0,0],[0,f,0,0],
                         [0,0,(z+n)/(n-z),2*z*n/(n-z)],[0,0,-1,0]],dtype=np.float32)

    def get_view_matrix(self):
        eye = np.array(self.position,dtype=np.float64)
        forward = np.array(self.look_at)-eye
        forward /= np.linalg.norm(forward)
        right = np.cross(forward,self.up)
        right /= np.linalg.norm(right)
        up = np.cross(right,forward)
        matrix = np.identity(4,dtype=np.float32)
        matrix[:3,:3] = np.stack((right,up,-forward))
        matrix[:3,3] = -matrix[:3,:3] @ eye
        return matrix

    def get_view_matrix_without_translation(self):
        matrix = self.get_view_matrix()
        matrix[:3,3] = 0
        return matrix
