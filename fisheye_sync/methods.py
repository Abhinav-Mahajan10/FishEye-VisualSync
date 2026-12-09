"""The three epipolar errors compared in the project, in pixels.

ray      unproject with the exact lens model, tangent Sampson error (ours)
pinhole  Sampson error with F = K^-T E K^-1 on the raw distorted pixels, K the pinhole at the image centre
rectify  map to a virtual perspective view with the same optical axis, Sampson error; points outside it are dropped
"""

from .cameras import perspective_K
from .geometry import essential, fundamental, sampson, tangent_sampson


class Method:
    def __init__(self, name, residual, valid_l, valid_r):
        self.name, self.residual, self.valid_l, self.valid_r = name, residual, valid_l, valid_r


def make_methods(cam_l, cam_r, R, t, uv_l, uv_r, vis_l=True, vis_r=True, fov=120, size=1024):
    """uv: (T, J, 2) per view. method.residual(i, k) scores left frames i against right frames k;
    valid_l / valid_r (T, J) mark the observations a method can use (vis and inside the image)."""
    E = essential(R, t)
    vis_l, vis_r = vis_l & cam_l.in_image(uv_l), vis_r & cam_r.in_image(uv_r)
    b_l, b_r = cam_l.unproject(uv_l), cam_r.unproject(uv_r)
    M_l, M_r = cam_l.unproject_jacobian(uv_l), cam_r.unproject_jacobian(uv_r)
    F = fundamental(E, cam_l.K, cam_r.K)
    K_v = perspective_K(fov, size)
    F_v = fundamental(E, K_v, K_v)            # the views keep the cameras' orientation, so E is unchanged
    x_l, x_r = b_l @ K_v.T, b_r @ K_v.T
    x_l, x_r = x_l[..., :2] / x_l[..., 2:], x_r[..., :2] / x_r[..., 2:]
    kept_l = vis_l & (b_l[..., 2] > 0) & ((x_l >= 0) & (x_l < size)).all(-1)
    kept_r = vis_r & (b_r[..., 2] > 0) & ((x_r >= 0) & (x_r < size)).all(-1)
    return [Method("ray", lambda i, k: tangent_sampson(E, b_l[i], b_r[k], M_l[i], M_r[k]), vis_l, vis_r),
            Method("pinhole", lambda i, k: sampson(F, uv_l[i], uv_r[k]), vis_l, vis_r),
            Method("rectify", lambda i, k: sampson(F_v, x_l[i], x_r[k]), kept_l, kept_r)]
