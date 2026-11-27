"""Epipolar residuals.

Pose convention: X_right = R @ X_left + t  (left camera coordinates -> right camera
coordinates), E = [t]_x R, constraint  b_right^T E b_left = 0.
"""
import numpy as np


def skew(t):
    t = np.asarray(t, float)
    return np.array([[0, -t[2], t[1]], [t[2], 0, -t[0]], [-t[1], t[0], 0]])


def essential(R, t):
    return skew(t) @ R


def fundamental(E, K_left, K_right):
    return np.linalg.inv(K_right).T @ E @ np.linalg.inv(K_left)


def kabsch(P_left, P_right):
    """Least-squares rigid transform with P_right ~= R P_left + t. Inputs (N, 3)."""
    P_left = np.asarray(P_left, float); P_right = np.asarray(P_right, float)
    mu_l, mu_r = P_left.mean(0), P_right.mean(0)
    H = (P_left - mu_l).T @ (P_right - mu_r)
    U, S, Vt = np.linalg.svd(H)
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ D @ U.T
    t = mu_r - R @ mu_l
    resid = np.linalg.norm(P_left @ R.T + t - P_right, axis=1)
    return R, t, resid


def sampson_pixels(F, x_left, x_right):
    """Standard (signed) Sampson distance in pixels. x_*: (..., 2)."""
    xl = np.concatenate([x_left, np.ones(x_left.shape[:-1] + (1,))], -1)
    xr = np.concatenate([x_right, np.ones(x_right.shape[:-1] + (1,))], -1)
    Fxl = xl @ F.T            # F x_left
    Ftxr = xr @ F             # F^T x_right
    num = np.sum(xr * Fxl, -1)
    den = Fxl[..., 0] ** 2 + Fxl[..., 1] ** 2 + Ftxr[..., 0] ** 2 + Ftxr[..., 1] ** 2
    return num / np.sqrt(den)


def tangent_sampson(E, b_left, b_right, M_left, M_right):
    """Tangent Sampson error (Terekhov & Larsson, ICCV 2023), signed, in pixels.

    b_*: unit bearings (..., 3); M_*: unprojection Jacobians d b / d pixel (..., 3, 2).
    Linearising b(x + dx) ~= b + M dx in both images and applying first-order
    (Sampson) correction to  b_r^T E b_l = 0  gives
        e = b_r^T E b_l / sqrt(|M_l^T E^T b_r|^2 + |M_r^T E b_l|^2).
    With b = K^-1 [x; 1] and M = K^-1[:, :2] this is exactly the classic Sampson error.
    """
    Ebl = b_left @ E.T                    # E b_l
    Etbr = b_right @ E                    # E^T b_r
    num = np.sum(b_right * Ebl, -1)
    gl = np.einsum("...ki,...k->...i", M_left, Etbr)    # M_l^T E^T b_r
    gr = np.einsum("...ki,...k->...i", M_right, Ebl)    # M_r^T E b_l
    den = np.sum(gl ** 2, -1) + np.sum(gr ** 2, -1)
    return num / np.sqrt(den)


def algebraic_ray(E, b_left, b_right):
    """Raw ray residual b_r^T E b_l (unitless), for reference."""
    return np.sum(b_right * (b_left @ E.T), -1)
