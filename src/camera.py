"""Pinhole camera looking at an ellipsoidal Earth.

A camera pose is a vector of six numbers:
    [lat, lon, roll, D, cx, cy]
lat, lon  geocentric sub-spacecraft point, degrees
roll      rotation of the picture, degrees
D         distance from the Earth's centre, km
cx, cy    where the Earth's centre falls on the film, crop pixels

The Earth is far from the centre of the frame, so perspective stretches the
disc a little. Ignoring that (and the flattening) shifted the flash by 140 km
in an early version of this work, hence the full model.
"""
import cv2
import numpy as np
from scipy import ndimage

import config as cfg

A = 6378.137                    # WGS84 equatorial radius, km
F = 1 / 298.257223563           # WGS84 flattening
B = A * (1 - F)                 # polar radius, km
FOCAL_PX = cfg.FOCAL_MM / cfg.PIXEL_MM


def load_crop(frame):
    """Crop as float RGB. Stored with a square-root tone curve."""
    img = cv2.imread(str(cfg.CROPS / f"AS08-16-{frame}.jpg"))
    return img[..., ::-1].astype(np.float32)


def load_map():
    """NASA Blue Marble, plate carree, RGB."""
    img = cv2.imread(str(cfg.DATA / "blue_marble_4096.jpg"))
    return img[..., ::-1].astype(np.float32)


def sample_map(world, lat, lon, interp=cv2.INTER_LINEAR):
    h, w = world.shape[:2]
    x = (np.nan_to_num(lon) + 180) / 360 * w - 0.5
    y = (90 - np.nan_to_num(lat)) / 180 * h - 0.5
    return cv2.remap(world, x.astype(np.float32), y.astype(np.float32), interp)


def ecef(lat, lon, h=0.0):
    """Geodetic latitude, longitude (deg) and height (km) -> x, y, z (km)."""
    lat, lon = np.radians(lat), np.radians(lon)
    e2 = F * (2 - F)
    N = A / np.sqrt(1 - e2 * np.sin(lat) ** 2)
    return np.stack([(N + h) * np.cos(lat) * np.cos(lon),
                     (N + h) * np.cos(lat) * np.sin(lon),
                     (N * (1 - e2) + h) * np.sin(lat)], -1)


def _axes(pose):
    """Camera axes (rows) for a camera aimed at the Earth's centre, and its position."""
    la, lo, roll = np.radians(pose[:3])
    up = np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])
    east = np.array([-np.sin(lo), np.cos(lo), 0])
    north = np.cross(up, east)
    M = np.array([np.cos(roll) * east + np.sin(roll) * north,
                  -np.sin(roll) * east + np.cos(roll) * north, up])
    return M, up * pose[3]


def _tilt(pose, pp):
    """Rotation that moves the Earth's centre from the lens axis to (cx, cy)."""
    d = np.array([pose[4] - pp[0], pose[5] - pp[1], FOCAL_PX])
    d /= np.linalg.norm(d)
    v = np.cross([0, 0, 1.0], d)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + d[2])


def project(pose, pp, X):
    """Points in space (km) -> film x, y (px) and a visibility flag."""
    M, C = _axes(pose)
    w = (X - C) @ M.T
    q = np.stack([-w[..., 0], w[..., 1], -w[..., 2]], -1) @ _tilt(pose, pp).T
    visible = ((X - C) * (X / np.array([A * A, A * A, B * B]))).sum(-1) < 0
    return (pp[0] + FOCAL_PX * q[..., 0] / q[..., 2],
            pp[1] + FOCAL_PX * q[..., 1] / q[..., 2], visible)


def _rays(pose, pp, x, y):
    M, C = _axes(pose)
    x, y = np.asarray(x, float), np.asarray(y, float)
    q = np.stack([(x - pp[0]) / FOCAL_PX, (y - pp[1]) / FOCAL_PX, np.ones_like(x)], -1)
    q = q @ _tilt(pose, pp)
    return np.stack([-q[..., 0], q[..., 1], -q[..., 2]], -1) @ M, C


def unproject(pose, pp, x, y, h=0.0):
    """Film x, y -> latitude and longitude at height h (km). NaN off the disc."""
    d, C = _rays(pose, pp, x, y)
    s = 1 / np.array([A + h, A + h, B + h])
    a = ((d * s) ** 2).sum(-1)
    b = (d * s * C * s).sum(-1)
    c = ((C * s) ** 2).sum() - 1
    disc = b * b - a * c
    t = (-b - np.sqrt(np.where(disc < 0, np.nan, disc))) / a
    X = C + d * t[..., None]
    lat = np.arctan2(X[..., 2] * ((A + h) / (B + h)) ** 2, np.hypot(X[..., 0], X[..., 1]))
    return np.degrees(lat), np.degrees(np.arctan2(X[..., 1], X[..., 0]))


def unproject_point(pose, pp, xy, h=0.0):
    lat, lon = unproject(pose, pp, np.array([xy[0]]), np.array([xy[1]]), h)
    return np.array([lat[0], lon[0]])


def find_limb(img, centre, radius):
    """Edge of the disc: the steepest brightness drop along rays from the centre."""
    g = cv2.GaussianBlur(img[..., 2], (0, 0), 2)
    pts = []
    for t in np.radians(np.arange(-84, 85, 1.0)):
        r = np.arange(radius - 30, radius + 30, 0.25)
        z = ndimage.map_coordinates(g, [centre[1] + r * np.sin(t),
                                        centre[0] + r * np.cos(t)], order=1)
        i = np.argmin(np.gradient(z))
        pts.append((centre[0] + r[i] * np.cos(t), centre[1] + r[i] * np.sin(t)))
    return np.array(pts)


def limb_residual(pose, pp, limb, haze_km):
    """How far each limb ray passes from the ellipsoid + haze_km, in pixels."""
    d, C = _rays(pose, pp, limb[:, 0], limb[:, 1])
    s = 1 / np.array([A, A, B])
    u, v = d * s, C * s
    dist = np.sqrt((v @ v) - (u @ v) ** 2 / (u * u).sum(-1))
    return ((dist - 1) * A - haze_km) / (pose[3] * cfg.PIXEL_MM / cfg.FOCAL_MM)


def distance_km(a, b):
    """Straight-line distance between two (lat, lon) points."""
    return float(np.linalg.norm(ecef(*a) - ecef(*b)))
