"""Round 6: covariance-weighted Sampson errors for all three objectives.

Every objective scores a correspondence (x_l, x_r) with an algebraic residual  f(x_l, x_r)  and
normalises it by its first-order sensitivity to the pixel measurements. The classical (and
tangent) Sampson error assumes every pixel measurement has the same isotropic noise (Σ = I):

    e = f / sqrt(|∇_l f|² + |∇_r f|²).

Detections do not have the same noise: a sharp detection is a few pixels off, a blurry one at
the fisheye rim tens of pixels. With per-observation covariances Σ_l, Σ_r (in fisheye pixels)
the first-order (Sampson) Mahalanobis distance is

    e_Σ = f / sqrt(∇_l fᵀ Σ_l ∇_l f + ∇_r fᵀ Σ_r ∇_r f),

which is the residual in units of standard deviations. With Σ = σ² I it is the unweighted
error divided by σ, so a single global σ never changes the argmin of the offset search; only
the *relative* uncertainties matter.

  ray      f = b_rᵀ E b_l,           ∇_l f = M_lᵀ Eᵀ b_r,   ∇_r f = M_rᵀ E b_l   (M = d bearing / d px)
  pinhole  f = x̃_rᵀ F x̃_l,           ∇_l f = (Fᵀ x̃_r)[:2],  ∇_r f = (F x̃_l)[:2]
  rectify  f = ỹ_rᵀ F_v ỹ_l (y = rectified px), ∇ w.r.t. y, then chained to fisheye px
           through J = d y / d x (central differences), so all three use the same Σ.

Σ per observation = diag(σ_x², σ_y²) + σ_0² I, where σ_x, σ_y come from the detector's own output
distribution (scripts/25_det_full.py) and σ_0 is a floor (tuned on held-out sequences only).
σ_0 → ∞ recovers the unweighted objective.
"""
import numpy as np


def _rect_jacobian(cam, persp, uv, h=1e-2):
    """d (rectified px) / d (fisheye px), shape (..., 2, 2)."""
    uv = np.asarray(uv, float)
    f = lambda x: persp.project(cam.unproject(x))  # noqa: E731
    du = np.zeros_like(uv); du[..., 0] = h
    dv = np.zeros_like(uv); dv[..., 1] = h
    Ju = (f(uv + du) - f(uv - du)) / (2 * h)
    Jv = (f(uv + dv) - f(uv - dv)) / (2 * h)
    return np.stack([Ju, Jv], -1)


def parts(method, i, k):
    """Algebraic residual f and its pixel gradients for left frames i paired with right frames k.

    method: a prepared fisheye_sync.methods.Method. Returns f (n, J), g_l (n, J, 2), g_r (n, J, 2).
    """
    name = method.name
    if name == "ray":
        bl, br = method.b_l[i], method.b_r[k]
        Ebl = bl @ method.E.T
        Etbr = br @ method.E
        f = np.sum(br * Ebl, -1)
        gl = np.einsum("...ki,...k->...i", method.M_l[i], Etbr)
        gr = np.einsum("...ki,...k->...i", method.M_r[k], Ebl)
        return f, gl, gr
    if name in ("pinhole", "rectify"):
        xl, xr = method.x_l[i], method.x_r[k]
        one = np.ones(xl.shape[:-1] + (1,))
        xl = np.concatenate([xl, one], -1); xr = np.concatenate([xr, one], -1)
        Fxl = xl @ method.F.T
        Ftxr = xr @ method.F
        f = np.sum(xr * Fxl, -1)
        gl, gr = Ftxr[..., :2], Fxl[..., :2]
        if name == "rectify":
            if not hasattr(method, "J_l"):
                raise RuntimeError("call prepare_rectify_jacobians(method, uv_l, uv_r) first")
            gl = np.einsum("...ji,...j->...i", method.J_l[i], gl)    # J_lᵀ ∇_y f
            gr = np.einsum("...ji,...j->...i", method.J_r[k], gr)
        return f, gl, gr
    raise ValueError(name)


def prepare_rectify_jacobians(method, uv_l, uv_r):
    method.J_l = _rect_jacobian(method.cam_l, method.persp, uv_l)
    method.J_r = _rect_jacobian(method.cam_r, method.persp, uv_r)
    return method


def weighted_residual(f, gl, gr, var_l, var_r):
    """e_Σ for diagonal covariances var_* = (σ_x², σ_y²), shape (n, J, 2)."""
    den = np.sum(gl ** 2 * var_l, -1) + np.sum(gr ** 2 * var_r, -1)
    return f / np.sqrt(den)


def unweighted_residual(f, gl, gr):
    """Σ = I: tangent Sampson (ray) / Sampson (pinhole); rectify here measures noise in fisheye px."""
    return f / np.sqrt(np.sum(gl ** 2, -1) + np.sum(gr ** 2, -1))
