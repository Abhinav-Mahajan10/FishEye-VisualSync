"""Fisheye camera models. Camera frame: x right, y down, z forward; pixels (u, v) = (column, row)."""
import json

import numpy as np
from numpy.polynomial import polynomial as P


class Fisheye:
    def unproject_jacobian(self, uv, h=1e-3):
        """d bearing / d pixel, (..., 3, 2), by central differences."""
        du, dv = np.array([h, 0.0]), np.array([0.0, h])
        return np.stack([self.unproject(uv + du) - self.unproject(uv - du),
                         self.unproject(uv + dv) - self.unproject(uv - dv)], -1) / (2 * h)

    def off_axis(self, uv):
        """Angle between the viewing ray and the optical axis, degrees."""
        return np.degrees(np.arccos(np.clip(self.unproject(uv)[..., 2], -1, 1)))


class ScaramuzzaCamera(Fisheye):
    """OCamCalib model as UnrealEgo uses it (checked in prepare.py). The OCam z axis points backwards:
    theta = atan(-Z / |(X, Y)|), rho = polyW2C(theta), (u, v) = A rho (X, Y) / |(X, Y)| + image_center."""

    def __init__(self, path):
        c = json.load(open(path))
        self.width, self.height = c["size"]
        self.xc, self.yc = c["image_center"]
        self.radius = c["imageCircleRadius"]
        self.w2c, self.c2w = np.array(c["polynomialW2C"]), np.array(c["polynomialC2W"])
        self.A = np.array([[c["affine"][0], c["affine"][1]], [c["affine"][2], 1.0]])
        f = abs(self.c2w[0])                  # the pinhole that matches the lens at the centre
        self.K = np.array([[f, 0, self.xc], [0, f, self.yc], [0, 0, 1]])

    def project(self, X):
        n = np.hypot(X[..., 0], X[..., 1])
        rho = P.polyval(np.arctan2(-X[..., 2], n), self.w2c)
        return X[..., :2] * (rho / np.where(n > 0, n, 1))[..., None] @ self.A.T + [self.xc, self.yc]

    def unproject(self, uv):
        """Exact inverse of project: Newton on polyW2C(theta) = rho, started from the provided polyC2W."""
        xy = (uv - [self.xc, self.yc]) @ np.linalg.inv(self.A).T
        rho = np.linalg.norm(xy, axis=-1)
        th = np.arctan2(P.polyval(rho, self.c2w), np.maximum(rho, 1e-12))
        dw2c = P.polyder(self.w2c)
        for _ in range(30):
            step = (P.polyval(th, self.w2c) - rho) / P.polyval(th, dw2c)
            th = th - step
            if np.nanmax(np.abs(step), initial=0) < 1e-14:
                break
        d = xy / np.where(rho > 0, rho, 1)[..., None]
        return np.concatenate([np.cos(th)[..., None] * d, -np.sin(th)[..., None]], -1)

    def in_image(self, uv):
        u, v = uv[..., 0], uv[..., 1]
        return (u >= 0) & (u < self.width) & (v >= 0) & (v < self.height) & \
            (np.hypot(u - self.xc, v - self.yc) <= self.radius)


class OpenCVFisheyeCamera(Fisheye):
    """OpenCV fisheye (Kannala-Brandt): theta_d = theta (1 + k1 theta^2 + ... + k4 theta^8),
    (u, v) = (fx theta_d X / r + cx, fy theta_d Y / r + cy). Valid up to the first turning point
    of theta_d(theta), at most 90 degrees."""

    def __init__(self, fx, fy, cx, cy, k, width, height):
        self.K = np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1]])
        self.k, self.width, self.height = np.asarray(k), width, height
        th = np.linspace(0, np.pi / 2, 20001)
        bad = np.flatnonzero(self.dtheta_d(th) <= 0)
        self.theta_max = th[bad[0] - 1] if len(bad) else th[-1]

    def theta_d(self, th):
        return th * P.polyval(th ** 2, np.r_[1, self.k])

    def dtheta_d(self, th):
        return P.polyval(th ** 2, np.r_[1, 3 * self.k[0], 5 * self.k[1], 7 * self.k[2], 9 * self.k[3]])

    def project(self, X):
        r = np.hypot(X[..., 0], X[..., 1])
        th = np.arctan2(r, X[..., 2])
        xy = X[..., :2] * (self.theta_d(th) / np.where(r > 0, r, 1))[..., None]
        uv = xy * self.K[[0, 1], [0, 1]] + self.K[:2, 2]
        return np.where((th <= self.theta_max)[..., None], uv, np.nan)

    def unproject(self, uv):
        xy = (uv - self.K[:2, 2]) / self.K[[0, 1], [0, 1]]
        td = np.linalg.norm(xy, axis=-1)
        th = np.clip(td, 0, self.theta_max)
        for _ in range(30):
            step = (self.theta_d(th) - td) / self.dtheta_d(th)
            th = np.clip(th - step, 0, self.theta_max)
            if np.nanmax(np.abs(step), initial=0) < 1e-14:
                break
        s = np.sin(th) / np.where(td > 0, td, 1)
        return np.concatenate([xy * s[..., None], np.cos(th)[..., None]], -1)

    def in_image(self, uv):
        u, v = uv[..., 0], uv[..., 1]
        xy = (uv - self.K[:2, 2]) / self.K[[0, 1], [0, 1]]
        return (u >= 0) & (u < self.width) & (v >= 0) & (v < self.height) & \
            (np.linalg.norm(xy, axis=-1) < self.theta_d(self.theta_max))


def perspective_K(fov, size):
    """Square virtual perspective view with the given full field of view (degrees)."""
    f = size / 2 / np.tan(np.radians(fov) / 2)
    return np.array([[f, 0, size / 2], [0, f, size / 2], [0, 0, 1]])
