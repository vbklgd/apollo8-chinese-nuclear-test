"""Raw scans -> the small crops used by every other step.

You only need this to start from the original film scans. The crops for the
geometry are already in data/crops, so steps 02-04 run without it.

    python src/01_extract_crops.py /path/to/scans [frame ...]

Writes data/crops/AS08-16-XXXX.jpg (8-bit, square-root tone curve) and, for
the brightness step, data/raw/AS08-16-XXXX.npy (untouched 16-bit values).
"""
import sys
from pathlib import Path

import cv2
import numpy as np

import config as cfg


def read_crop(scan_dir, frame):
    scan = np.memmap(Path(scan_dir) / f"AS08-16-{frame}.tif", dtype="<u2", mode="r",
                     offset=cfg.SCAN_OFFSET, shape=cfg.SCAN_SHAPE)
    x0, y0, x1, y1, rotated = cfg.CROP_BOX[frame]
    crop = np.asarray(scan[y0:y1, x0:x1])
    return (np.rot90(crop, 1) if rotated else crop).copy()


def main():
    scan_dir = sys.argv[1]
    frames = [int(a) for a in sys.argv[2:]] or list(cfg.CROP_BOX)
    raw_dir = cfg.DATA / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    cfg.CROPS.mkdir(parents=True, exist_ok=True)
    for frame in frames:
        crop = read_crop(scan_dir, frame)
        np.save(raw_dir / f"AS08-16-{frame}.npy", crop)
        img = crop.astype(np.float32)
        white = np.percentile(img, 99.9)
        img = np.clip(cv2.GaussianBlur(img, (0, 0), 0.8) / white, 0, 1) ** 0.5
        # imencode + tofile instead of imwrite: works with non-ASCII paths on Windows
        ok, buf = cv2.imencode(".jpg", (img * 255).astype(np.uint8)[..., ::-1],
                               [cv2.IMWRITE_JPEG_QUALITY, 95])
        buf.tofile(cfg.CROPS / f"AS08-16-{frame}.jpg")
        print(frame, crop.shape, "white level", round(float(white)))


if __name__ == "__main__":
    main()
