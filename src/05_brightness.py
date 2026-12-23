"""How bright the flash was, and how long after the burst each frame was taken.

Needs the 16-bit crops made by 01_extract_crops.py (data/raw).

Film does not respond to light linearly, but the three frames are the same scene
with exposures one stop apart (2651: +1, 2650: 0, 2652: -1). Comparing the same
ground in all three gives the response curve of the film. With it, the flash is
measured in units of the background around it.

Turning that into kilotons per second needs an assumption about how bright that
background is. This is the weakest link: treat the absolute numbers as an order
of magnitude. The ratios between frames are much better.

Output: results/brightness.json
"""
import cv2
import numpy as np
from scipy import ndimage
from scipy.optimize import least_squares

import config as cfg
from camera import ecef, project, unproject, unproject_point
from common import PP, load_georeference, save

STOPS = {2650: 0, 2651: 1, 2652: -1}
KT = 4.184e12                   # J

# Assumptions for the absolute scale
SOLAR_CONSTANT = 1400.0         # W/m2 at the end of December
SUN_ELEVATION_SIN = 0.38        # Sun 23 deg above the horizon at Lop Nur
REFLECTANCE = 0.4               # hazy ground near the limb; 0.25-0.6 is plausible


def load_raw(frame):
    return np.load(cfg.DATA / "raw" / f"AS08-16-{frame}.npy").astype(np.float32)


def response_curves(raw, geo):
    """log10(exposure) as a function of scan value, for red and green."""
    smooth = {n: cv2.GaussianBlur(raw[n], (0, 0), 3) for n in STOPS}
    y, x = np.mgrid[300:1950:6, 320:1080:6].astype(float)
    lat, lon = unproject(geo[2650]["pose"], PP[2650], x, y)
    ok = np.isfinite(lat)
    X = ecef(np.nan_to_num(lat), np.nan_to_num(lon))
    values = {}
    for n in STOPS:
        u, v, _ = project(geo[n]["pose"], PP[n], X)
        values[n] = np.stack([ndimage.map_coordinates(smooth[n][..., c], [v, u], order=1)[ok]
                              for c in range(2)], -1)
    knots = np.log(np.geomspace(250, 64500, 14))
    curves = []
    for c in range(2):
        mid, up, down = [], [], []
        edges = np.geomspace(500, 58000, 26)
        for a, b in zip(edges[:-1], edges[1:]):
            m = (values[2650][:, c] > a) & (values[2650][:, c] < b)
            if m.sum() > 40:
                mid.append(np.median(values[2650][m, c]))
                up.append(np.median(values[2651][m, c]))
                down.append(np.median(values[2652][m, c]))
        mid, up, down = map(np.array, (mid, up, down))
        f = lambda p, t: np.interp(np.log(np.clip(t, 200, 65500)), knots, p)

        def residual(p):
            return np.r_[(f(p, up) - f(p, mid) - 0.301) * (up < 63500),
                         f(p, mid) - f(p, down) - 0.301,
                         0.12 * np.diff(p, 2), 0.02 * p[7]]

        p = least_squares(residual, (knots - knots[7]) / 1.8 / 2.303).x
        curves.append(lambda t, p=p: 10 ** f(p, t))
    return curves


def flash_profile(raw, curve, centre, stops, channel):
    """(flash - background) / background: radial profile and sum over the spot."""
    cx, cy = centre
    yy, xx = np.mgrid[int(cy) - 60:int(cy) + 61, int(cx) - 60:int(cx) + 61]
    r = np.hypot(xx - cx, yy - cy)
    z = cv2.GaussianBlur(raw[..., channel], (0, 0), 1.0)[yy, xx]
    e = curve(z) / 2.0 ** stops
    bg = np.median(e[(r > 26) & (r < 34)])
    e = (e - bg) / bg
    radii = np.arange(0, 12, 1.5)
    return np.array([e[(r >= k) & (r < k + 1.5)].mean() for k in radii]), e[r < 9].sum()


def power_after(t, yield_kt):
    """Thermal power of an air burst, kt/s (Glasstone & Dolan, chapter 7)."""
    p_max, t_max = 3.18 * yield_kt ** 0.56, 0.0417 * yield_kt ** 0.44
    x = t / t_max
    return p_max * 2 * x ** 2 / (1 + x ** 4)


def seconds_after_burst(power, yield_kt):
    """Inverse of power_after on the decaying side."""
    p_max, t_max = 3.18 * yield_kt ** 0.56, 0.0417 * yield_kt ** 0.44
    q = power / p_max
    return t_max * np.sqrt((1 + np.sqrt(1 - q * q)) / q)


def main():
    geo = load_georeference()
    raw = {n: load_raw(n) for n in STOPS}
    curves = response_curves(raw, geo)

    # 2652 is too faint to centre on its own: take the position from the other two
    where = np.mean([unproject_point(geo[n]["pose"], PP[n], cfg.FLASH_PX[n], 3.0)
                     for n in cfg.FLASH_PX], 0)
    x, y, _ = project(geo[2652]["pose"], PP[2652], ecef(*where, 3.0))
    centre = {**cfg.FLASH_PX, 2652: (float(x), float(y))}

    prof, total = {}, {}
    for n in STOPS:
        for c in (0, 1):
            prof[n, c], total[n, c] = flash_profile(raw[n], curves[c], centre[n], STOPS[n], c)
        print(f"{n}: flash / background, summed over the spot: "
              f"red {total[n, 0]:.0f} px, green {total[n, 1]:.0f} px")

    # The core of the flash is burnt out in 2650, so compare the wings of the
    # spot, 4.5 to 10.5 px from the centre, where neither frame is saturated.
    ratio = np.concatenate([prof[2650, c][3:7] / prof[2651, c][3:7] for c in (0, 1)])
    fade_1, (lo, hi) = float(np.median(ratio)), np.percentile(ratio, [16, 84])
    fade_2 = {"red": total[2651, 0] / total[2652, 0], "green": total[2651, 1] / total[2652, 1]}
    print(f"2650 -> 2651: fainter by {fade_1:.0f} (68 % {lo:.0f}-{hi:.0f})")
    print(f"2651 -> 2652: fainter by {fade_2['red']:.1f} (red), {fade_2['green']:.1f} (green)")

    # absolute scale
    range_m = 1000 * float(np.linalg.norm(
        ecef(*where) - ecef(geo[2650]["pose"][0], geo[2650]["pose"][1], geo[2650]["pose"][3] - 6378)))
    pixel_area = (range_m * cfg.PIXEL_MM / cfg.FOCAL_MM) ** 2
    background = SOLAR_CONSTANT * SUN_ELEVATION_SIN * REFLECTANCE / np.pi   # W/m2/sr
    per_pixel = 4 * np.pi * background * pixel_area / KT                    # kt/s
    power = {2651: total[2651, 0] * per_pixel, 2652: total[2652, 0] * per_pixel}
    power[2650] = power[2651] * fade_1
    out = {}
    for n in STOPS:
        irradiance = power[n] * KT / (4 * np.pi * range_m ** 2)
        mag = -26.74 + 2.5 * np.log10(1361 / irradiance)
        t = seconds_after_burst(power[n], cfg.YIELD_KT)
        out[n] = {"power_kt_s": power[n], "magnitude": mag, "seconds_after_burst": t}
        print(f"{n}: ~{power[n]:.2g} kt/s, magnitude {mag:.0f}, ~{t:.0f} s after the burst")
    lo_hi = [seconds_after_burst(power[2650] * k, cfg.YIELD_KT) for k in (2.5, 1 / 2.5)]
    print(f"first frame, allowing a factor of 2.5 either way: {lo_hi[0]:.0f}-{lo_hi[1]:.0f} s")
    save("brightness.json", {
        "frames": out, "fade_2650_to_2651": fade_1, "fade_2650_to_2651_range": [lo, hi],
        "fade_2651_to_2652": fade_2, "first_frame_seconds_range": lo_hi,
        "peak_kt_s": power_after(0.0417 * cfg.YIELD_KT ** .44, cfg.YIELD_KT),
        "assumed_reflectance": REFLECTANCE})


if __name__ == "__main__":
    main()
