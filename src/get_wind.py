"""Wind over Lop Nur at 08:00 UTC, 27 December 1968, from NCEP/NCAR Reanalysis 1.

Needs internet. The result is already in data/wind_1968-12-27_08utc.csv.
"""
import csv
import re
import urllib.request

import numpy as np

import config as cfg

URL = "https://psl.noaa.gov/thredds/dodsC/Datasets/ncep.reanalysis/pressure/{v}.1968.nc.ascii?{q}"
LEVELS = [1000, 925, 850, 700, 600, 500, 400, 300, 250, 200, 150, 100, 70, 50, 30, 20, 10]
LAT, LON, HOUR = 40.9, 91.0, 8.0


def fetch(var):
    """Three 6-hour steps (00, 06, 12 UTC) on a small 2.5-degree grid."""
    q = (var + "[1444:1:1446][0:1:16][19:1:20][35:1:38]").replace("[", "%5B").replace("]", "%5D")
    req = urllib.request.Request(URL.format(v=var, q=q), headers={"User-Agent": "Mozilla/5.0"})
    text = urllib.request.urlopen(req, timeout=60).read().decode()
    body = text.split("-" * 45)[1]
    grid = np.full((3, 17, 2, 4), np.nan)
    for m in re.finditer(r"^(?:\w+\.\w+)?\[(\d+)\]\[(\d+)\]\[(\d+)\], (.+)$", body, re.M):
        grid[int(m[1]), int(m[2]), int(m[3])] = [float(v) for v in m[4].split(",")]
    return grid


def interpolate(grid):
    f = (HOUR - 6) / 6
    a = grid[1] * (1 - f) + grid[2] * f
    j, i = (42.5 - LAT) / 2.5, (LON - 87.5) / 2.5
    k = int(i)
    row = lambda c: a[:, 0, c] * (1 - j) + a[:, 1, c] * j
    return row(k) * (1 - (i - k)) + row(k + 1) * (i - k)


if __name__ == "__main__":
    z, u, v = (interpolate(fetch(name)) for name in ("hgt", "uwnd", "vwnd"))
    with open(cfg.DATA / "wind_1968-12-27_08utc.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["pressure_hpa", "height_km", "east_m_s", "north_m_s"])
        for row in zip(LEVELS, z / 1000, u, v):
            w.writerow([row[0], *(f"{x:.1f}" for x in row[1:])])
