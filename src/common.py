"""Small helpers shared by the analysis steps."""
import json
from datetime import datetime, timedelta

import numpy as np

import config as cfg
from camera import unproject_point

PP = cfg.PRINCIPAL_POINT


def load_georeference():
    path = cfg.RESULTS / "georeference.json"
    data = json.loads(path.read_text(encoding="utf8"))
    return {int(k): {name: np.array(v) for name, v in d.items()} for k, d in data.items()}


def flash_position(geo, frame, height=cfg.FLASH_HEIGHT_KM, pose=None):
    """Latitude and longitude of the flash.

    The site is first placed on the ground using the given frame, then moved
    from ground level to the height of the fireball. The second step always uses
    the geometry of 2650, the frame in which the fireball itself was seen.
    """
    pose = geo[frame]["pose"] if pose is None else pose
    ground = unproject_point(pose, PP[frame], cfg.SITE_PX[frame], cfg.GROUND_KM)
    ref = geo[2650]["pose"]
    at = lambda h: unproject_point(ref, PP[2650], cfg.FLASH_PX[2650], h)
    return ground + at(height) - at(cfg.GROUND_KM)


def mission_time(altitude_km):
    """Altitude above the surface -> ground elapsed time, hours."""
    t, alt = np.array(cfg.JOURNAL_ALTITUDE).T
    return np.polyval(np.polyfit(alt, t, 2), altitude_km)


def utc(hours):
    """Ground elapsed time (hours) -> UTC."""
    return datetime.fromisoformat(cfg.LIFTOFF_UTC) + timedelta(hours=float(hours))


def clock(hours):
    """UTC as HH:MM, rounded to the nearest minute."""
    return (utc(hours) + timedelta(seconds=30)).strftime("%H:%M")


def save(name, obj):
    cfg.RESULTS.mkdir(exist_ok=True)
    (cfg.RESULTS / name).write_text(json.dumps(obj, indent=2, ensure_ascii=False),
                                    encoding="utf8")
