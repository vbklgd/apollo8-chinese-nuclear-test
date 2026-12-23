"""Figures from the results of the previous steps, in English and Russian.

    python src/06_figures.py          both languages
"""
import json

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import config as cfg
from camera import ecef, load_crop, load_map, project, sample_map
from common import PP, load_georeference

BG, FG, DIM = "#0c0c0c", "#f0f0f0", "#9a9a9a"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": FG,
                     "axes.facecolor": BG, "figure.facecolor": BG, "savefig.facecolor": BG,
                     "axes.edgecolor": DIM, "axes.labelcolor": FG,
                     "xtick.color": DIM, "ytick.color": DIM})

TEXT = {
    "en": {
        "ties": "Frame 2656: {} tie points", "map": "Ordinary map (NASA Blue Marble)",
        "warp": "Frame 2656 unwrapped onto the map", "here": "this work, {} N {} E",
        "deese": "Rupert Deese, 40.8 N 89.9 E", "bomb": "1967 H-bomb, 40.7 N 89.8 E",
        "basin": "Tarim Basin", "title": "Lop Nur before and after the test, 27 December 1968",
        "panels": ["2648 + 2649: ~42 min before", "2650: the flash", "2651: seconds later",
                   "2654 + 2655: +33 min", "2656: +55 min"],
        "note": "All frames are unwrapped onto\none map and matched in brightness.\n"
                "The marks point at the test site.\nThe \"before\" frames are dark and hazy.",
        "km": "200 km", "height": "Which cloud height explains the shift best?",
        "xh": "assumed cloud height, km", "yh": "chi-squared, lower is better",
        "err": "archive wind error ±{} m/s",
        "credit": "Scans: NASA/JSC/ASU. Processing: Viktor Bulybenko"},
    "ru": {
        "ties": "Кадр 2656: {} опорных точек", "map": "Обычная карта (NASA Blue Marble)",
        "warp": "Кадр 2656, развёрнутый на карту", "here": "эта работа, {} с. ш. {} в. д.",
        "deese": "Руперт Диз, 40,8 с. ш. 89,9 в. д.", "bomb": "бомба 1967 года, 40,7 с. ш. 89,8 в. д.",
        "basin": "Таримская котловина", "title": "Лобнор до и после взрыва, 27 декабря 1968 года",
        "panels": ["2648 + 2649: за ~42 мин до", "2650: вспышка", "2651: секунды спустя",
                   "2654 + 2655: +33 мин", "2656: +55 мин"],
        "note": "Все кадры развёрнуты на одну карту\nи выровнены по яркости.\n"
                "Метки указывают на место взрыва.\nКадры «до» тёмные, с дымкой.",
        "km": "200 км", "height": "Какая высота облака лучше объясняет сдвиг?",
        "xh": "предполагаемая высота облака, км", "yh": "хи-квадрат, меньше значит лучше",
        "err": "ошибка архивного ветра ±{} м/с",
        "credit": "Сканы: NASA/JSC/ASU. Обработка: Виктор Булыбенко"},
}


def save(fig, name, lang):
    cfg.MEDIA.mkdir(exist_ok=True)
    fig.savefig(cfg.MEDIA / f"{name}_{lang}.jpg", dpi=130, pil_kwargs={"quality": 90})
    plt.close(fig)


def warp(img, pose, pp, lat, lon):
    x, y, _ = project(pose, pp, ecef(lat, lon, 1.0))
    return cv2.remap(img, x.astype(np.float32), y.astype(np.float32), cv2.INTER_CUBIC)


def georeference_figure(geo, loc, lang):
    t = TEXT[lang]
    num = (lambda v, d: f"{v:.{d}f}".replace(".", ",")) if lang == "ru" else (lambda v, d: f"{v:.{d}f}")
    pose, ties = geo[2656]["pose"], geo[2656]["ties"]
    fig = plt.figure(figsize=(14, 8.6))
    grid = fig.add_gridspec(2, 2, width_ratios=[1, 1.72], left=.01, right=.99, top=.94,
                            bottom=.05, wspace=.03, hspace=.12)
    ax = fig.add_subplot(grid[:, 0])
    img = np.clip(load_crop(2656) * 1.05, 0, 255).astype(np.uint8)
    ax.imshow(img)
    ax.scatter(ties[:, 2], ties[:, 3], s=26, facecolors="none", edgecolors="#ffd746", lw=1.4)
    ax.scatter(*cfg.SITE_PX[2656], s=90, facecolors="none", edgecolors="#ff5a46", lw=2)
    ax.set_xlim(1310, 90)       # both axes flipped: north is up
    ax.set_ylim(2345, 185)
    ax.set_title(t["ties"].format(len(ties)), loc="left")
    ax.axis("off")
    lat, lon = np.meshgrid(np.linspace(46, 34, 520), np.linspace(74, 102, 1100), indexing="ij")
    photo = warp(load_crop(2656), pose, PP[2656], lat, lon)
    photo = np.clip(photo / np.percentile(photo, 99.3), 0, 1) ** 1.2 * 255
    marks = [(t["here"].format(num(loc["lat"], 2), num(loc["lon"], 1)), loc["lat"], loc["lon"], "#ff5a46"),
             (t["deese"], 40.8, 89.9, "#ffffff"), (t["bomb"], 40.744, 89.775, "#5adcff")]
    for k, (name, pic) in enumerate(((t["map"], sample_map(load_map(), lat, lon, cv2.INTER_CUBIC)),
                                     (t["warp"], photo))):
        ax = fig.add_subplot(grid[k, 1])
        ax.imshow(np.clip(pic, 0, 255).astype(np.uint8), extent=(74, 102, 34, 46), aspect="auto")
        for label, la, lo, c in marks:
            ax.scatter(lo, la, s=46, facecolors="none", edgecolors=c, lw=1.8, label=label)
        if k == 0:
            ax.legend(loc="upper right", facecolor=BG, edgecolor="none", labelcolor=FG,
                      fontsize=9.5, framealpha=.9)
            ax.text(82.5, 38.7, t["basin"], ha="center", color="black")
        ax.set_title(name, loc="left")
        ax.axis("off")
    fig.text(.01, .015, t["credit"], fontsize=9, color=DIM)
    save(fig, "georeference", lang)


def before_after_figure(geo, loc, lang):
    t = TEXT[lang]
    y, x = np.mgrid[-110:110, -150:150] * 2.0        # km around the site
    lat = loc["lat"] - y / 111.05
    lon = loc["lon"] + x / (111.32 * np.cos(np.radians(loc["lat"])))
    far = np.hypot(x, y) > 55
    # the dark frames are grainy, so they get a stronger blur
    m = {n: warp(cv2.GaussianBlur(load_crop(n), (0, 0), 3.0 if n < 2650 else 1.2),
                 geo[n]["pose"], PP[n], lat, lon) for n in (2648, 2649, 2650, 2651, 2654, 2655, 2656)}
    ref = m[2654]

    def match(z, flash=False):
        out = np.zeros_like(z)
        for c in range(3):
            a, b = z[..., c][far], ref[..., c][far]
            out[..., c] = (z[..., c] - np.median(a)) / a.std() * b.std() + np.median(b)
        out *= 1.15
        if flash:               # keep the burnt-out core of the flash white
            w = np.clip((z.min(-1) - 215) / 35, 0, 1)[..., None]
            out = out * (1 - w) + w * np.array([255, 246, 235])
        return np.clip(out, 0, 255).astype(np.uint8)

    pics = [match((m[2648] + m[2649]) / 2), match(m[2650], True), match(m[2651]),
            match((m[2654] + m[2655]) / 2), match(m[2656])]
    fig, axes = plt.subplots(2, 3, figsize=(14, 7.7))
    fig.subplots_adjust(left=.01, right=.99, top=.88, bottom=.02, wspace=.03, hspace=.13)
    fig.suptitle(t["title"], x=.01, ha="left", fontsize=17)
    for ax, pic, name in zip(axes.flat, pics, t["panels"]):
        ax.imshow(pic, extent=(-300, 300, -220, 220), interpolation="bicubic")
        for s in (-1, 1):
            ax.plot([s * 40, s * 62], [0, 0], color="#ffdc50", lw=1.6)
            ax.plot([0, 0], [s * 40, s * 62], color="#ffdc50", lw=1.6)
        ax.set_title(name, loc="left")
        ax.axis("off")
    ax = axes.flat[5]
    ax.set_xlim(-300, 300), ax.set_ylim(-220, 220)
    ax.text(-285, 200, t["note"], va="top", linespacing=1.6)
    ax.plot([-285, -85], [-60, -60], color=FG, lw=2.5)
    ax.text(-285, -92, t["km"])
    ax.text(-285, -205, t["credit"], fontsize=9, color=DIM)
    ax.axis("off")
    save(fig, "before_after", lang)


def height_figure(lang):
    t = TEXT[lang]
    res = json.loads((cfg.RESULTS / "cloud.json").read_text(encoding="utf8"))
    fig, ax = plt.subplots(figsize=(10, 4.8))
    fig.subplots_adjust(left=.08, right=.97, top=.86, bottom=.14)
    for err, c in ((3, "#5adcff"), (5, "#ffb454")):
        r = res[f"with_wind_error_{err}_m_s"]
        h = np.array([float(k) for k in r["chi_squared"]])
        ax.plot(h, list(r["chi_squared"].values()), color=c, lw=2.2, label=t["err"].format(err))
        if err == 5:
            ax.axvspan(r["low_km"], r["high_km"], color=c, alpha=.13, lw=0)
    ax.axvline(res["with_wind_error_5_m_s"]["best_km"], color=FG, lw=1, ls=":")
    ax.set(xlabel=t["xh"], ylabel=t["yh"], ylim=(0, None), xlim=(3, 23.5))
    ax.set_title(t["height"], loc="left", fontsize=14)
    ax.legend(frameon=False, labelcolor=FG)
    ax.spines[["top", "right"]].set_visible(False)
    save(fig, "cloud_height", lang)


if __name__ == "__main__":
    geo = load_georeference()
    loc = json.loads((cfg.RESULTS / "location.json").read_text(encoding="utf8"))
    for lang in TEXT:
        georeference_figure(geo, loc, lang)
        before_after_figure(geo, loc, lang)
        height_figure(lang)
        print(lang, "done")
