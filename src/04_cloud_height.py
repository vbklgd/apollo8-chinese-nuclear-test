"""How high the cloud was, from its shift between frames and the 1968 wind.

We see the site almost edge-on, so a high cloud looks displaced away from us
even with no wind at all. That part of the shift appears at once. The drift
grows with time. Two groups of frames, 32 and 56 minutes after the flash,
separate the two, and archived wind narrows the answer down.

Output: results/cloud.json
"""
import csv

import numpy as np
from scipy.optimize import least_squares

import config as cfg
from camera import unproject_point
from common import PP, load_georeference, save

KM_PER_DEG = np.array([111.05, 111.32 * np.cos(np.radians(40.7))])
# Mean of the three exposures in each series, minutes after the flash series
MINUTES = {2654: 32.2, 2656: 55.9}
SECONDS_KM = 60 / 1000          # m/s * minutes -> km
PIXEL_ERROR = 0.4               # cloud centre, px


class Cloud:
    def __init__(self, geo):
        self.pose = {n: geo[n]["pose"] for n in cfg.SITE_PX}
        flash = lambda h: unproject_point(self.pose[2650], PP[2650], cfg.FLASH_PX[2650], h)
        lift = flash(cfg.FLASH_HEIGHT_KM) - flash(cfg.GROUND_KM)
        self.origin = {n: unproject_point(self.pose[n], PP[n], cfg.SITE_PX[n], cfg.GROUND_KM) + lift
                       for n in MINUTES}

    def shift(self, n, h, dx=0.0, dy=0.0):
        """East and north displacement (km) if the cloud is at height h."""
        x, y = cfg.CLOUD_PX[n]
        p = unproject_point(self.pose[n], PP[n], (x + dx, y + dy), h)
        return ((p - self.origin[n]) * KM_PER_DEG)[::-1]

    def covariance(self, h, wind_error):
        """Pixel error (independent) plus archive wind error (common to both frames)."""
        C = np.zeros((4, 4))
        for i, n in enumerate(MINUTES):
            jx = self.shift(n, h, dx=.5) - self.shift(n, h, dx=-.5)
            jy = self.shift(n, h, dy=.5) - self.shift(n, h, dy=-.5)
            C[2 * i:2 * i + 2, 2 * i:2 * i + 2] = PIXEL_ERROR ** 2 * (np.outer(jx, jx) + np.outer(jy, jy))
        g = np.vstack([np.eye(2) * m * SECONDS_KM for m in MINUTES.values()]) * wind_error
        return C + g @ g.T


def load_wind():
    with open(cfg.DATA / "wind_1968-12-27_08utc.csv") as fh:
        rows = [[float(r[k]) for k in ("height_km", "east_m_s", "north_m_s")]
                for r in csv.DictReader(fh)]
    return np.array(rows).T


def chi_squared(cloud, wind, wind_error, heights):
    z, east, north = wind
    out = []
    for h in heights:
        w = np.array([np.interp(h, z, east), np.interp(h, z, north)])
        r = np.concatenate([cloud.shift(n, h) - w * m * SECONDS_KM for n, m in MINUTES.items()])
        out.append(r @ np.linalg.solve(cloud.covariance(h, wind_error), r))
    return np.array(out)


def images_only(cloud, rng, tries=1000):
    """No weather data: solve for height and a constant wind."""
    def solve(e):
        def f(q):
            return np.concatenate([cloud.shift(n, q[0], *e[i]) - q[1:] * m * SECONDS_KM
                                   for i, (n, m) in enumerate(MINUTES.items())])
        return least_squares(f, [14, 23, 5]).x
    noise = [solve(rng.normal(0, PIXEL_ERROR, (2, 2))) for _ in range(tries)]
    return solve(np.zeros((2, 2))), np.std(noise, 0)


def main():
    cloud, wind = Cloud(load_georeference()), load_wind()
    res = {"shift_if_on_the_ground_km": {}}
    for n in MINUTES:
        s = cloud.shift(n, cfg.GROUND_KM)
        res["shift_if_on_the_ground_km"][n] = s.tolist()
        print(f"{n}: +{MINUTES[n]:.0f} min, {s[0]:.0f} km east, {s[1]:.0f} km north (if on the ground)")
    q, s = images_only(cloud, np.random.default_rng(1))
    print(f"images only: height {q[0]:.0f} +- {s[0]:.0f} km, wind {q[1]:.0f} +- {s[1]:.0f} m/s east")
    res["images_only"] = {"height_km": q[0], "sigma_km": s[0], "east_m_s": q[1], "north_m_s": q[2]}
    heights = np.arange(3, 23.6, 0.5)
    for err in (3.0, 5.0):
        chi = chi_squared(cloud, wind, err, heights)
        p = np.exp(-0.5 * (chi - chi.min()))
        lo, hi = np.interp([.16, .84], np.cumsum(p) / p.sum(), heights)
        print(f"with wind (+-{err:.0f} m/s): best {heights[chi.argmin()]:.1f} km, 68 % {lo:.0f}-{hi:.0f} km")
        res[f"with_wind_error_{err:.0f}_m_s"] = {
            "best_km": heights[chi.argmin()], "low_km": lo, "high_km": hi,
            "chi_squared": {f"{h:g}": round(float(c), 2) for h, c in zip(heights, chi)}}
    save("cloud.json", res)


if __name__ == "__main__":
    main()
