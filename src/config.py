"""Everything that is an input rather than a result lives here."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CROPS = DATA / "crops"
RESULTS = ROOT / "results"
MEDIA = ROOT / "media"

# --- raw scans -------------------------------------------------------------
# 16-bit RGB TIFFs from the NASA/JSC/ASU film scans, 1.36 GB each. They are
# uncompressed, so a frame can be memory-mapped without reading all of it.
SCAN_SHAPE = (16021, 14161, 3)
SCAN_OFFSET = 128513            # bytes before the first pixel

# Where each crop sits in the full scan: (x0, y0, x1, y1, rotated).
# Frames 2648, 2649 and 2656 were taken with the camera turned on its side, so
# their crops are rotated by 90 degrees to match the others.
CROP_BOX = {
    2648: (5100, 9360, 7560, 11000, True),
    2649: (4240, 9560, 6700, 11200, True),
    2650: (7224, 7672, 8568, 9992, False),
    2651: (6776, 8008, 8168, 10344, False),
    2652: (7160, 7832, 8440, 10136, False),
    2654: (7624, 7624, 9000, 10040, False),
    2655: (7528, 6104, 8952, 8536, False),
    2656: (6584, 7816, 9096, 9304, True),
}

# --- camera ----------------------------------------------------------------
FOCAL_MM = 80.0                 # Hasselblad 80 mm. Some catalogues say 250 mm: wrong
PERFORATION_MM = 4.7498         # pitch of the film perforations (film standard)
PERFORATION_PX = 959.3          # the same pitch measured on the scans
PIXEL_MM = 4.9514e-3            # film size of one scan pixel

# Centre of the 70 mm frame in crop pixels, i.e. where the lens axis hits the
# film. It is outside most crops because the Earth is far off-centre.
PRINCIPAL_POINT = {
    2648: (-1350, 645), 2649: (-1550, -229),
    2650: (-282, 338), 2651: (194, 2), 2652: (-167, 178),
    2654: (-654, 386), 2655: (-586, 1906), 2656: (194, 2191),
}

# First guess for the fit: Earth-disc centre (px), distance from the Earth's
# centre (Earth radii), sub-spacecraft latitude, longitude, roll (deg).
FIRST_GUESS = {
    2650: ((151.82, 1177.32), 16.5555, (1.4305, 152.249, 19.022)),
    2651: ((200.03, 1177.12), 16.5183, (1.6176, 152.122, 19.279)),
    2652: ((91.97, 1150.18), 16.5576, (2.1000, 152.100, 23.400)),
    2654: ((138.0886, 1219.4913), 15.7664, (1.96877, 144.34309, 19.43314)),
    2655: ((187.489, 1221.696), 15.7487, (2.06305, 144.1596, 20.396)),
    2656: ((219.712, 1270.104), 15.2325, (2.452, 139.8504, 18.2062)),
}
# The two dark "before" frames: only the disc centre and radius in pixels.
FIRST_GUESS_DARK = {2648: ((336, 1218), 934), 2649: ((355, 1240), 939)}

# --- things measured on the film (crop pixels) -----------------------------
FLASH_PX = {2650: (564.73, 2001.93), 2651: (609.98, 2003.76)}

# The same ground point in later frames, where the flash is gone. Found by
# registering those frames to 2650 by image correlation over the whole disc.
SITE_PX = {2650: (564.73, 2001.93), 2654: (514.11, 2068.15), 2656: (592.36, 2124.78)}

# Centre of the brown cloud (peak of the red/blue excess).
CLOUD_PX = {2654: (509.22, 2068.97), 2656: (582.21, 2124.78)}

# --- mission clock ---------------------------------------------------------
LIFTOFF_UTC = "1968-12-21T12:51:00"
# Altitudes with exact times from the Apollo 8 Flight Journal:
# ground elapsed time (hours) -> altitude (km)
JOURNAL_ALTITUDE = [(137 + 32 / 60, 110226.0), (138 + 18 / 60, 103373.0),
                    (138 + 57 / 60, 97684.0), (139.25, 94819.0), (139.867, 88900.0)]
CATALOGUE_TIME_UTC = "07:30"    # time of the test in reference lists, approximate

# --- the site and the bomb -------------------------------------------------
FLASH_HEIGHT_KM = 4.0           # assumed height of the fireball above sea level
GROUND_KM = 0.8                 # elevation of the desert floor near Lop Nur
YIELD_KT = 3000.0
REFERENCE_POINTS = {"Rupert Deese": (40.8, 89.9), "1967 H-bomb": (40.744, 89.775)}
