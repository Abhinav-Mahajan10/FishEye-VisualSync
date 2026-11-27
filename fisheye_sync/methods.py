"""The three objectives compared in the project.

Each method turns a sequence (left/right 2D tracks for the same joints) into
per-view features once, and then evaluates signed residuals (pixels) for any
pairing of left frame i with right frame k.

  ray      : unproject with the exact fisheye model, tangent Sampson on b_r^T E b_l.
  pinhole  : classic Sampson with F = K^-T E K^-1 applied to the raw distorted pixels,
             K = the pinhole a naive user reads off the fisheye calibration.
  rectify  : map each observation into one virtual perspective view per camera
             (same optical axis, FOV given), drop what falls outside, classic Sampson.

Validity: an observation must lie inside the fisheye image (sensor rectangle and
image circle) for every method; `rectify` additionally drops what leaves the
perspective view.
"""
import numpy as np

from .cameras import perspective_for_fov
from .geometry import essential, fundamental, sampson_pixels, tangent_sampson


class Method:
    name = "base"

    def __init__(self, cam_l, cam_r, R, t):
        self.cam_l, self.cam_r = cam_l, cam_r
        self.R, self.t = np.asarray(R, float), np.asarray(t, float)
        self.E = essential(self.R, self.t)

    def prepare(self, uv_l, uv_r):
        """uv_*: (T, J, 2). Stores features and validity masks (T, J)."""
        raise NotImplementedError

    def residual(self, i, k):
        """Signed residuals (n, J) for left frames i paired with right frames k (int arrays)."""
        raise NotImplementedError


class RayTangentSampson(Method):
    name = "ray"

    def prepare(self, uv_l, uv_r):
        self.valid_l = self.cam_l.in_image(uv_l)
        self.valid_r = self.cam_r.in_image(uv_r)
        self.b_l = self.cam_l.unproject(uv_l)
        self.b_r = self.cam_r.unproject(uv_r)
        self.M_l = self.cam_l.unproject_jacobian(uv_l)
        self.M_r = self.cam_r.unproject_jacobian(uv_r)
        return self

    def residual(self, i, k):
        return tangent_sampson(self.E, self.b_l[i], self.b_r[k], self.M_l[i], self.M_r[k])


class PinholeSampson(Method):
    name = "pinhole"

    def prepare(self, uv_l, uv_r):
        self.valid_l = self.cam_l.in_image(uv_l)
        self.valid_r = self.cam_r.in_image(uv_r)
        self.F = fundamental(self.E, self.cam_l.pinhole_K(), self.cam_r.pinhole_K())
        self.x_l, self.x_r = np.asarray(uv_l, float), np.asarray(uv_r, float)
        return self

    def residual(self, i, k):
        return sampson_pixels(self.F, self.x_l[i], self.x_r[k])


class RectifiedSampson(Method):
    name = "rectify"

    def __init__(self, cam_l, cam_r, R, t, fov_deg=120.0, size=1024):
        super().__init__(cam_l, cam_r, R, t)
        self.fov_deg = fov_deg
        self.persp = perspective_for_fov(fov_deg, size)

    def prepare(self, uv_l, uv_r):
        fl = self.cam_l.in_image(uv_l)
        fr = self.cam_r.in_image(uv_r)
        self.x_l = self.persp.project(self.cam_l.unproject(uv_l))
        self.x_r = self.persp.project(self.cam_r.unproject(uv_r))
        self.fish_valid_l, self.fish_valid_r = fl, fr
        self.valid_l = fl & self.persp.in_image(self.x_l)
        self.valid_r = fr & self.persp.in_image(self.x_r)
        # same rotation as each fisheye camera, so E is unchanged
        self.F = fundamental(self.E, self.persp.K, self.persp.K)
        return self

    def residual(self, i, k):
        return sampson_pixels(self.F, self.x_l[i], self.x_r[k])


def make_methods(cam_l, cam_r, R, t, fov_deg=120.0):
    return [RayTangentSampson(cam_l, cam_r, R, t),
            PinholeSampson(cam_l, cam_r, R, t),
            RectifiedSampson(cam_l, cam_r, R, t, fov_deg=fov_deg)]
