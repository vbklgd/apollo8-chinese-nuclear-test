"""Where the flash was and when the frames were taken.

Output: results/location.json, results/timing.json
"""
import importlib

import numpy as np

import config as cfg
from camera import distance_km
from common import clock, flash_position, load_georeference, mission_time, save

fit_pose = importlib.import_module("02_georeference").fit_pose
BOOTSTRAP = 120


def locate(geo):
    """Position from each frame, with a bootstrap over tie points."""
    rng = np.random.default_rng(1)
    rows = []
    for n in cfg.SITE_PX:
        pose, ties, limb = geo[n]["pose"], geo[n]["ties"], geo[n]["limb"]
        spread = []
        for _ in range(BOOTSTRAP):
            sample = ties[rng.integers(0, len(ties), len(ties))]
            spread.append(flash_position(geo, n, pose=fit_pose(n, pose, sample, limb)[0]))
        lat, lon = flash_position(geo, n)
        s = np.std(spread, 0)
        rows.append({"frame": n, "tie_points": len(ties), "lat": lat, "lon": lon,
                     "sigma_lat": s[0], "sigma_lon": s[1]})
        print(f"{n}: {lat:.2f} N {lon:.2f} E   +-{s[0]:.2f} / {s[1]:.2f}   {len(ties)} points")
    p = np.array([[r["lat"], r["lon"]] for r in rows])
    w = 1 / np.array([[r["sigma_lat"], r["sigma_lon"]] for r in rows]) ** 2
    lat, lon = (p * w).sum(0) / w.sum(0)
    print(f"combined: {lat:.2f} N {lon:.2f} E")
    # distances from the rounded position quoted in the README: more digits mean nothing
    lat, lon = round(lat * 20) / 20, round(lon * 10) / 10
    far = {k: distance_km((lat, lon), v) for k, v in cfg.REFERENCE_POINTS.items()}
    for k, v in far.items():
        print(f"  {v:.0f} km from the {k} point")
    height = {str(h): flash_position(geo, 2650, h).tolist() for h in (1.0, 4.0, 8.0)}
    save("location.json", {"lat": lat, "lon": lon, "frames": rows,
                           "distance_to_km": far, "effect_of_flash_height_km": height})


def timing(geo):
    alt = {n: geo[n]["pose"][3] - 6371 for n in sorted(geo)}
    t = {n: mission_time(a) for n, a in alt.items()}
    out = {}
    for n in alt:
        out[n] = {"altitude_km": alt[n], "elapsed_time_h": t[n],
                  "utc": clock(t[n]),
                  "minutes_from_2650": (t[n] - t[2650]) * 60}
        print(f"{n}: {alt[n]:7.0f} km  {out[n]['utc']} UTC  {out[n]['minutes_from_2650']:+6.1f} min")
    # a 1 % error in focal length moves the clock, but hardly the intervals
    shift = abs(mission_time(alt[2650] * 1.01) - t[2650]) * 60
    print(f"1 % error in focal length = {shift:.0f} min")
    save("timing.json", {"frames": out, "minutes_per_percent_of_focal_length": shift})


if __name__ == "__main__":
    geo = load_georeference()
    locate(geo)
    timing(geo)
