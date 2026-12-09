"""Two-view geometry. Pose convention: X_r = R X_l + t, E = [t]x R, constraint b_r^T E b_l = 0."""
import numpy as np


def essential(R, t):
    tx = np.array([[0, -t[2], t[1]], [t[2], 0, -t[0]], [-t[1], t[0], 0]])
    return tx @ R


def fundamental(E, K_l, K_r):
    return np.linalg.inv(K_r).T @ E @ np.linalg.inv(K_l)


def sampson(F, x_l, x_r):
    """Signed Sampson error in pixels; x: (..., 2)."""
    x_l = np.concatenate([x_l, np.ones_like(x_l[..., :1])], -1)
    x_r = np.concatenate([x_r, np.ones_like(x_r[..., :1])], -1)
    Fx_l, Ftx_r = x_l @ F.T, x_r @ F
    den = np.sum(Fx_l[..., :2] ** 2, -1) + np.sum(Ftx_r[..., :2] ** 2, -1)
    return np.sum(x_r * Fx_l, -1) / np.sqrt(den)


def tangent_sampson(E, b_l, b_r, M_l, M_r):
    """Tangent Sampson error (Terekhov and Larsson, ICCV 2023), signed, in pixels:
    b_r^T E b_l / sqrt(|M_l^T E^T b_r|^2 + |M_r^T E b_l|^2), with M = d bearing / d pixel (..., 3, 2)."""
    Eb_l, Etb_r = b_l @ E.T, b_r @ E
    g_l = np.einsum("...ki,...k->...i", M_l, Etb_r)
    g_r = np.einsum("...ki,...k->...i", M_r, Eb_l)
    return np.sum(b_r * Eb_l, -1) / np.sqrt(np.sum(g_l ** 2, -1) + np.sum(g_r ** 2, -1))


def kabsch(P_l, P_r):
    """Rigid transform with P_r ~ R P_l + t; P: (N, 3). Returns R, t and the residual distances."""
    mu_l, mu_r = P_l.mean(0), P_r.mean(0)
    U, _, Vt = np.linalg.svd((P_l - mu_l).T @ (P_r - mu_r))
    R = Vt.T @ np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]) @ U.T
    t = mu_r - R @ mu_l
    return R, t, np.linalg.norm(P_l @ R.T + t - P_r, axis=1)
