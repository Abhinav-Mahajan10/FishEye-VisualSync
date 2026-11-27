"""Camera models used in the project.

Convention everywhere: camera frame is OpenCV (x right, y down, z forward),
bearings are unit 3-vectors in that frame, pixels are (u, v) = (column, row).

ScaramuzzaCamera implements the OCamCalib model exactly as the UnrealEgo
datasets use it. We verified (scripts/00_gates.py) that the dataset's 2D
joints equal project(camera_*_pts3d) to < 1e-4 px with this convention:
    OCam z axis points backwards (z_ocam = -Z_opencv),
    theta = atan(z_ocam / ||(X, Y)||),  rho = polyW2C(theta),
    [u, v] = A @ (rho * (X, Y) / ||(X, Y)||) + (xc, yc),  A = [[c, d], [e, 1]].
No axis swap; image_center is stored as (x, y) = (u, v).

unproject() is the exact inverse of project(): it inverts the affine part
in closed form and solves polyW2C(theta) = rho for theta with Newton's
method (initialised from the provided polynomialC2W). The provided C2W
polynomial alone is only an approximate inverse; see gates for its error.
"""
import json
import numpy as np


class ScaramuzzaCamera:
    def __init__(self, calib):
        if isinstance(calib, str):
            calib = json.load(open(calib))
        self.name = calib.get("name", "")
        self.width, self.height = calib["size"]          # stored [width, height]
        self.radius = float(calib["imageCircleRadius"])
        self.xc, self.yc = calib["image_center"]          # stored [x, y]
        self.w2c = np.asarray(calib["polynomialW2C"], float)   # rho(theta), ascending powers
        self.c2w = np.asarray(calib["polynomialC2W"], float)   # z(rho), ascending powers
        c, d, e = calib["affine"]
        self.A = np.array([[c, d], [e, 1.0]])
        self.Ainv = np.linalg.inv(self.A)
        self.dw2c = self.w2c[1:] * np.arange(1, len(self.w2c))
        # focal length of the pinhole approximation at the image centre:
        # near rho = 0 the C2W model is z = a0, so f = |a0| pixels.
        self.f0 = abs(self.c2w[0])

    # ---- forward ---------------------------------------------------------
    def project(self, P):
        P = np.asarray(P, float)
        X, Y, Z = P[..., 0], P[..., 1], P[..., 2]
        n = np.hypot(X, Y)
        n_safe = np.where(n > 0, n, 1.0)
        theta = np.arctan2(-Z, n)           # = atan(z_ocam / n), z_ocam = -Z
        rho = np.polynomial.polynomial.polyval(theta, self.w2c)
        x = np.where(n > 0, X / n_safe * rho, 0.0)
        y = np.where(n > 0, Y / n_safe * rho, 0.0)
        u = self.A[0, 0] * x + self.A[0, 1] * y + self.xc
        v = self.A[1, 0] * x + y + self.yc
        return np.stack([u, v], -1)

    # ---- inverse ---------------------------------------------------------
    def _xy(self, uv):
        uv = np.asarray(uv, float)
        d = np.stack([uv[..., 0] - self.xc, uv[..., 1] - self.yc], -1)
        return d @ self.Ainv.T

    def unproject_c2w(self, uv):
        """Approximate inverse using the dataset's polynomialC2W (for reference)."""
        xy = self._xy(uv)
        rho = np.linalg.norm(xy, axis=-1)
        z_ocam = np.polynomial.polynomial.polyval(rho, self.c2w)
        b = np.concatenate([xy, -z_ocam[..., None]], -1)
        return b / np.linalg.norm(b, axis=-1, keepdims=True)

    def theta_of_rho(self, rho, iters=30):
        # initial guess from the C2W polynomial
        z0 = np.polynomial.polynomial.polyval(rho, self.c2w)
        th = np.arctan2(z0, np.maximum(rho, 1e-12))
        for _ in range(iters):
            f = np.polynomial.polynomial.polyval(th, self.w2c) - rho
            df = np.polynomial.polynomial.polyval(th, self.dw2c)
            step = f / df
            th = th - step
            if np.nanmax(np.abs(step)) < 1e-14:
                break
        return th

    def unproject(self, uv):
        """Exact inverse of project(): pixels -> unit bearings (OpenCV frame)."""
        xy = self._xy(uv)
        rho = np.linalg.norm(xy, axis=-1)
        th = self.theta_of_rho(rho)
        rho_safe = np.where(rho > 0, rho, 1.0)
        dirx = np.where(rho > 0, xy[..., 0] / rho_safe, 0.0)
        diry = np.where(rho > 0, xy[..., 1] / rho_safe, 0.0)
        c = np.cos(th)
        # OCam ray (n*dir, z_ocam) with tan(theta) = z_ocam / n  ->  unit: (cos*dir, sin)
        # OpenCV Z = -z_ocam
        return np.stack([c * dirx, c * diry, -np.sin(th)], -1)

    def unproject_jacobian(self, uv, h=1e-3):
        """d bearing / d pixel, shape (..., 3, 2), by central differences."""
        uv = np.asarray(uv, float)
        du = np.zeros_like(uv); du[..., 0] = h
        dv = np.zeros_like(uv); dv[..., 1] = h
        Ju = (self.unproject(uv + du) - self.unproject(uv - du)) / (2 * h)
        Jv = (self.unproject(uv + dv) - self.unproject(uv - dv)) / (2 * h)
        return np.stack([Ju, Jv], -1)

    # ---- validity ----------------------------------------------------------
    def in_image(self, uv):
        """Pixel lies inside the sensor rectangle and inside the image circle."""
        uv = np.asarray(uv, float)
        inside = (uv[..., 0] >= 0) & (uv[..., 0] < self.width) & \
                 (uv[..., 1] >= 0) & (uv[..., 1] < self.height)
        r = np.hypot(uv[..., 0] - self.xc, uv[..., 1] - self.yc)
        return inside & (r <= self.radius) & np.isfinite(uv).all(-1)

    def pinhole_K(self):
        """The pinhole a naive user would take from this calibration."""
        return np.array([[self.f0, 0, self.xc], [0, self.f0, self.yc], [0, 0, 1.0]])


class KannalaBrandtCamera:
    """OpenCV fisheye (KB4) model. Only used to show it does NOT match the data."""

    def __init__(self, calib):
        if isinstance(calib, str):
            calib = json.load(open(calib))
        self.K = np.asarray(calib["K"], float)
        self.D = np.ravel(calib["D"]).astype(float)

    def project(self, P):
        P = np.asarray(P, float)
        X, Y, Z = P[..., 0], P[..., 1], P[..., 2]
        r = np.hypot(X, Y)
        th = np.arctan2(r, Z)
        t2 = th * th
        k1, k2, k3, k4 = self.D
        td = th * (1 + k1 * t2 + k2 * t2 ** 2 + k3 * t2 ** 3 + k4 * t2 ** 4)
        s = np.where(r > 0, td / np.where(r > 0, r, 1.0), 0.0)
        return np.stack([self.K[0, 0] * X * s + self.K[0, 2],
                         self.K[1, 1] * Y * s + self.K[1, 2]], -1)


class PinholeCamera:
    def __init__(self, K, width, height):
        self.K = np.asarray(K, float)
        self.Kinv = np.linalg.inv(self.K)
        self.width, self.height = width, height

    def project(self, b):
        b = np.asarray(b, float)
        z = b[..., 2]
        z_safe = np.where(z > 0, z, np.nan)
        x = b[..., 0] / z_safe
        y = b[..., 1] / z_safe
        return np.stack([self.K[0, 0] * x + self.K[0, 2], self.K[1, 1] * y + self.K[1, 2]], -1)

    def in_image(self, uv):
        uv = np.asarray(uv, float)
        return np.isfinite(uv).all(-1) & (uv[..., 0] >= 0) & (uv[..., 0] < self.width) & \
               (uv[..., 1] >= 0) & (uv[..., 1] < self.height)


def perspective_for_fov(fov_deg, size):
    """Square virtual perspective camera with the given full FOV, same axis as the fisheye."""
    f = (size / 2.0) / np.tan(np.deg2rad(fov_deg) / 2.0)
    K = np.array([[f, 0, size / 2.0], [0, f, size / 2.0], [0, 0, 1.0]])
    return PinholeCamera(K, size, size)


class OpenCVFisheyeCamera:
    """OpenCV fisheye / Kannala-Brandt (k1..k4) with an exact Newton inverse.

    project:  theta = atan2(r, Z),  theta_d = theta (1 + k1 t^2 + k2 t^4 + k3 t^6 + k4 t^8),
              (u, v) = (fx theta_d X / r + cx, fy theta_d Y / r + cy).
    Validity: theta below the first turning point of theta_d(theta) (and below theta_max,
    default 90 deg, i.e. in front of the camera), inside the image.
    """

    def __init__(self, fx, fy, cx, cy, k, width, height, theta_max_deg=90.0):
        self.fx, self.fy, self.cx, self.cy = float(fx), float(fy), float(cx), float(cy)
        self.k = np.asarray(k, float)
        self.width, self.height = int(width), int(height)
        th = np.linspace(0, np.deg2rad(theta_max_deg), 20001)
        d = self._dtheta_d(th)
        bad = np.nonzero(d <= 0)[0]
        self.theta_max = th[bad[0] - 1] if len(bad) else th[-1]
        self.theta_d_max = self._theta_d(self.theta_max)

    def _theta_d(self, th):
        t2 = th * th
        k1, k2, k3, k4 = self.k
        return th * (1 + k1 * t2 + k2 * t2 ** 2 + k3 * t2 ** 3 + k4 * t2 ** 4)

    def _dtheta_d(self, th):
        t2 = th * th
        k1, k2, k3, k4 = self.k
        return 1 + 3 * k1 * t2 + 5 * k2 * t2 ** 2 + 7 * k3 * t2 ** 3 + 9 * k4 * t2 ** 4

    def project(self, P):
        P = np.asarray(P, float)
        X, Y, Z = P[..., 0], P[..., 1], P[..., 2]
        r = np.hypot(X, Y)
        th = np.arctan2(r, Z)
        td = self._theta_d(th)
        s = np.where(r > 0, td / np.where(r > 0, r, 1.0), 0.0)
        uv = np.stack([self.fx * X * s + self.cx, self.fy * Y * s + self.cy], -1)
        return np.where((th <= self.theta_max)[..., None], uv, np.nan)

    def unproject(self, uv):
        uv = np.asarray(uv, float)
        xd = (uv[..., 0] - self.cx) / self.fx
        yd = (uv[..., 1] - self.cy) / self.fy
        td = np.hypot(xd, yd)
        th = np.clip(td, 0, self.theta_max)
        for _ in range(30):
            step = (self._theta_d(th) - td) / self._dtheta_d(th)
            th = np.clip(th - step, 0, self.theta_max)
            if np.nanmax(np.abs(step)) < 1e-14:
                break
        s = np.where(td > 0, np.sin(th) / np.where(td > 0, td, 1.0), 0.0)
        b = np.stack([xd * s, yd * s, np.cos(th)], -1)
        return b

    def unproject_jacobian(self, uv, h=1e-3):
        uv = np.asarray(uv, float)
        du = np.zeros_like(uv); du[..., 0] = h
        dv = np.zeros_like(uv); dv[..., 1] = h
        Ju = (self.unproject(uv + du) - self.unproject(uv - du)) / (2 * h)
        Jv = (self.unproject(uv + dv) - self.unproject(uv - dv)) / (2 * h)
        return np.stack([Ju, Jv], -1)

    def in_image(self, uv):
        uv = np.asarray(uv, float)
        xd = (uv[..., 0] - self.cx) / self.fx
        yd = (uv[..., 1] - self.cy) / self.fy
        ok = np.isfinite(uv).all(-1)
        uvs = np.where(ok[..., None], uv, -1.0)
        return ok & (uvs[..., 0] >= 0) & (uvs[..., 0] < self.width) & (uvs[..., 1] >= 0) & \
            (uvs[..., 1] < self.height) & (np.hypot(xd, yd) < self.theta_d_max)

    def pinhole_K(self):
        """The pinhole a naive user takes from this calibration: the K of the fisheye model."""
        return np.array([[self.fx, 0, self.cx], [0, self.fy, self.cy], [0, 0, 1.0]])
