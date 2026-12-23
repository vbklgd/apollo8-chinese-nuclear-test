"""Find where the spacecraft was and how the camera was turned for each frame.

1. The edge of the Earth's disc gives the distance.
2. Small windows of the photo are matched against NASA Blue Marble rendered
   from the same viewpoint. Each good match is a tie point.
3. Pose and tie points are refined together, outliers are dropped.
4. The two dark frames taken before the flash have too little contrast for the
   map, so they are matched against frame 2650 instead.

Output: results/georeference.json
"""
import json

import cv2
import numpy as np
from scipy.optimize import least_squares

import config as cfg
from camera import (FOCAL_PX, ecef, find_limb, limb_residual, load_crop, load_map,
                    project, sample_map, unproject)

PP = cfg.PRINCIPAL_POINT
img = {n: load_crop(n) for n in cfg.CROP_BOX}

# Blue Marble paints open water by depth, real water looks flat: fill it with one colour.
world = load_map()
_water = (world[..., 2] > world[..., 0] * 1.35) & (world[..., 2] > world[..., 1] * 1.1)
world[_water] = (12, 28, 60)

# Where to look for tie points: Australia, India and Central Asia.
WINDOWS = []
for lat, lons in ((-36, range(116, 146, 5)), (-32, range(116, 144, 4)),
                  (-28, range(114, 144, 4)), (-24, range(114, 142, 4)),
                  (-20, range(116, 140, 4)), (-16, range(124, 142, 4)), (-13, (131, 136)),
                  (8, (78, 80)), (12, (76, 79, 108)), (16, (75, 78, 81, 105)),
                  (20, (73, 77, 81, 85, 105)), (24, (72, 76, 80, 84, 88, 102)),
                  (27, (78, 82, 86, 90, 94)), (30, (79, 82, 86, 90)), (34, (80, 84, 88)),
                  (36, (78, 81, 84, 87, 90, 94)),
                  (38, (76, 79, 82, 85, 88, 91, 94, 98)),
                  (40, (78, 81, 84, 87, 93, 96, 100)),
                  (42, (82, 85, 88, 91, 95, 99, 104)), (44, (86, 90, 94, 98))):
    WINDOWS += [(lat, lon) for lon in lons]


def first_pose(frame):
    c, dist, angles = cfg.FIRST_GUESS[frame]
    return np.array([*angles, dist * 6371, *c])


def limb_radius(dist):
    return FOCAL_PX / np.sqrt(dist ** 2 - 1)


def fit_disc(frame, pose, limb, haze=10.0):
    """Distance and disc centre from the limb alone."""
    q = least_squares(lambda q: limb_residual(np.r_[pose[:3], q[0] * 1000, q[1:]],
                                              PP[frame], limb, haze),
                      [pose[3] / 1000, pose[4], pose[5]], loss="soft_l1").x
    return np.r_[pose[:3], q[0] * 1000, q[1:]]


def render_map(frame, pose):
    h, w = img[frame].shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(float)
    lat, lon = unproject(pose, PP[frame], x, y)
    out = sample_map(world, lat, lon)
    out[~np.isfinite(lat)] = 0
    return out


def features(a, offset=12):
    """Two channels that survive haze: red/blue ratio and local contrast."""
    r, g, b = [cv2.GaussianBlur(a[..., i], (0, 0), 1.5) for i in range(3)]
    highpass = lambda z: z - cv2.GaussianBlur(z, (0, 0), 18)
    return (highpass(np.log(r + offset) - np.log(b + offset)),
            highpass(np.log(r + g + offset)))


def match(photo, model, x, y, half, search):
    """Best NCC position of a model window in the photo, with sub-pixel peak."""
    t = model[y - half:y + half + 1, x - half:x + half + 1].astype(np.float32)
    s = photo[y - half - search:y + half + search + 1,
              x - half - search:x + half + search + 1].astype(np.float32)
    r = cv2.matchTemplate(s, t, cv2.TM_CCOEFF_NORMED)
    j, i = np.unravel_index(np.argmax(r), r.shape)
    if not (0 < i < 2 * search and 0 < j < 2 * search):
        return None
    peak = r[j, i]
    others = r.copy()
    others[max(j - 6, 0):j + 7, max(i - 6, 0):i + 7] = -1
    dx = (r[j, i + 1] - r[j, i - 1]) / (2 * (2 * peak - r[j, i + 1] - r[j, i - 1]))
    dy = (r[j + 1, i] - r[j - 1, i]) / (2 * (2 * peak - r[j + 1, i] - r[j - 1, i]))
    return peak, i - search + dx, j - search + dy, peak - others.max()


def tie_points(frame, pose, photo, model, windows, search, half, threshold, map_mode=True):
    """Rows: lat, lon, x, y, correlation."""
    h, w = photo[0].shape
    rows = []
    for lat, lon in windows:
        x, y, visible = project(pose, PP[frame], ecef(lat, lon))
        m = half + search
        if not visible or not (m < x < w - m and m < y < h - m):
            continue
        x, y = int(round(float(x))), int(round(float(y)))
        la, lo = unproject(pose, PP[frame], np.array([float(x)]), np.array([float(y)]))
        if not np.isfinite(la[0]):
            continue
        best = None
        for p, q in zip(photo, model):
            if q[y - half:y + half + 1, x - half:x + half + 1].std() < (0.02 if map_mode else 0.03):
                continue
            hit = match(p, q, x, y, half, search)
            if hit and (hit[3] > 0.04 or not map_mode) and (best is None or hit[0] > best[0]):
                best = hit
        if best and best[0] > threshold:
            rows.append((la[0], lo[0], x + best[1], y + best[2], best[0]))
    return np.array(rows)


def terrain_height(lat, lon):
    """Rough elevation, km: Tibet, the rest of Central Asia, lowlands."""
    tibet = (lat > 28) & (lat < 36) & (lon > 78) & (lon < 104)
    asia = (lat > 36) & (lon < 105)
    return np.where(tibet, 4.5, np.where(asia, 1.2, 0.2))


def fit_pose(frame, pose, ties, limb):
    """Tie points and limb together. The height of the visible limb is free too."""
    X = ecef(ties[:, 0], ties[:, 1], terrain_height(ties[:, 0], ties[:, 1]))

    def residual(q):
        p = np.r_[q[:3], q[3] * 1000, q[4:6]]
        x, y, _ = project(p, PP[frame], X)
        r = np.r_[x - ties[:, 2], y - ties[:, 3]] / 1.5
        robust = np.sign(r) * np.sqrt(2 * (np.sqrt(1 + r * r) - 1))
        return np.r_[robust, limb_residual(p, PP[frame], limb, q[6]) / 0.6 * 0.35,
                     (q[6] - 10) / 10]

    q = least_squares(residual, np.r_[pose[:3], pose[3] / 1000, pose[4:], 10.0]).x
    pose = np.r_[q[:3], q[3] * 1000, q[4:6]]
    x, y, _ = project(pose, PP[frame], X)
    return pose, np.hypot(x - ties[:, 2], y - ties[:, 3])


def refine(frame, pose, limb, make_ties, schedule, floor):
    for search, half, threshold in schedule:
        ties = make_ties(pose, search, half, threshold)
        pose, err = fit_pose(frame, pose, ties, limb)
        keep = err < max(floor, 2.5 * np.median(err))
        ties = ties[keep]
        pose, err = fit_pose(frame, pose, ties, limb)
    return pose, ties, err


def georeference_on_map(frame):
    guess = first_pose(frame)
    limb = find_limb(img[frame], guess[4:], limb_radius(cfg.FIRST_GUESS[frame][1]))
    pose = fit_disc(frame, guess, limb)
    photo = features(img[frame])
    make = lambda p, s, h, t: tie_points(frame, p, photo, features(render_map(frame, p)),
                                         WINDOWS, s, h, t)
    pose, ties, err = refine(frame, pose, limb, make,
                             ((22, 50, .45), (12, 40, .42), (8, 32, .45), (8, 32, .45)), 3.5)
    return pose, ties, err, limb


def georeference_dark(frame, pose_2650):
    """Frames taken before the flash: match them to 2650."""
    centre, radius = cfg.FIRST_GUESS_DARK[frame]
    dist = np.sqrt((FOCAL_PX / radius) ** 2 + 1)
    limb = find_limb(img[frame], centre, radius)
    haze = 18.0
    start = np.array([1.7, 159.5, 19.0, dist * 6371, *centre])
    q = least_squares(lambda q: limb_residual(np.r_[start[:3], q[0] * 1000, q[1:]],
                                              PP[frame], limb, haze),
                      [start[3] / 1000, *centre], loss="soft_l1", f_scale=0.7).x
    pose = np.r_[start[:3], q[0] * 1000, q[1:]]
    limb = limb[np.abs(limb_residual(pose, PP[frame], limb, haze)) < 2.5]

    h, w = img[frame].shape[:2]
    gy, gx = np.mgrid[0:h, 0:w].astype(float)

    def render(p):
        lat, lon = unproject(p, PP[frame], gx, gy)
        X = ecef(np.nan_to_num(lat), np.nan_to_num(lon))
        u, v, visible = project(pose_2650, PP[2650], X)
        z = cv2.remap(img[2650], u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR)
        z[~np.isfinite(lat) | ~visible] = 0
        return z

    def contrast(a, s=3.0):
        z = np.log(cv2.GaussianBlur(a[..., 1], (0, 0), s) + 12)
        return z - cv2.GaussianBlur(z, (0, 0), 25)

    # coarse search over longitude and roll
    target, best = contrast(img[frame], 5.0), None
    for lon in (156, 158, 160, 162):
        for roll in np.arange(0, 40, 3.0):
            p = pose.copy()
            p[:3] = (1.8, lon, roll)
            z = render(p)
            m = z[..., 1] > 25
            m[:, :400] = False
            c = np.corrcoef(target[m], contrast(z, 5.0)[m])[0, 1]
            if best is None or c > best[0]:
                best = (c, p)
    grid = [(la, lo) for la in range(-60, 56, 4) for lo in range(75, 205, 5)]
    photo = (contrast(img[frame]),)

    def make(p, s, half, t):
        windows = [g for g in grid if project(pose_2650, PP[2650], ecef(*g))[2]]
        return tie_points(frame, p, photo, (contrast(render(p)),), windows, s, half, t, False)

    pose, ties, err = refine(frame, best[1], limb, make,
                             ((40, 70, .4), (20, 50, .5), (10, 40, .55), (8, 36, .6)), 3.0)
    return pose, ties, err, limb


def main():
    out = {}

    def store(frame, pose, ties, err, limb):
        out[str(frame)] = {"pose": pose.tolist(), "ties": ties.tolist(), "limb": limb.tolist()}
        print(f"{frame}: {len(ties):3d} tie points, median error {np.median(err):.2f} px, "
              f"altitude {pose[3] - 6371:8.0f} km")

    for frame in cfg.FIRST_GUESS:
        store(frame, *georeference_on_map(frame))
    pose_2650 = np.array(out["2650"]["pose"])
    for frame in cfg.FIRST_GUESS_DARK:
        store(frame, *georeference_dark(frame, pose_2650))
    cfg.RESULTS.mkdir(exist_ok=True)
    (cfg.RESULTS / "georeference.json").write_text(json.dumps(out), encoding="utf8")


if __name__ == "__main__":
    main()
