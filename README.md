<div align="center">

# Apollo 8 and the flash over Lop Nur

**On 27 December 1968, on the way home from the Moon, Apollo 8 photographed a Chinese hydrogen bomb test.<br>
This repository measures it from the original film scans.**

[Русская версия](README.ru.md) · [The bomb](#the-bomb) · [Results](#results) · [How it works](#how-it-works) · [Run it](#run-it) · [What is uncertain](#what-is-uncertain)

<img src="media/flash_en.gif" width="560" alt="The test site before the flash, the flash itself, and the cloud half an hour later">

</div>

## What happened

On 24 December 1968 William Anders took [*Earthrise*](https://en.wikipedia.org/wiki/Earthrise), one of the most famous photographs ever made. Three days later Apollo 8 was on its way home, about eight hours from splashdown and 99,000 km from Earth. Anders was on watch. Three frames were taken in a row with different exposures: AS08-16-2650, 2651 and 2652.

The first one has a bright point near the edge of the disc. It went unnoticed for 58 years.

> [!NOTE]
> **The flash was found by [@nitarshan](https://x.com/nitarshan/status/2135440252584055211) with Claude Opus 5.6** on 22 December 2026. Rupert Deese published [an independent analysis](https://rh.deese.org/posts/apollo-8-flash/). My part is the measurements from the raw scans: position, time, brightness, and the cloud that shows up afterwards.

![Frames 2650 and 2651](media/frames_2650_2651_en.jpg)

**Why it is not a speck of dust.** The second frame had a longer exposure: the whole Earth came out brighter, but the point is fainter. In the third it is almost gone. A film defect does not behave like that, a fading fireball does. Half an hour later there is a brown cloud at the same spot, and before the flash there is nothing.

**Why nobody noticed.** One possible reason is the catalogue. NASA's [1969 photo index](https://ntrs.nasa.gov/citations/19700005062) lists these frames as taken on the way *to* the Moon, days before the test. The size of the Earth and the match with the flight journal show that they were taken on the way back.

## The bomb

The time and place match **CHIC-8**, the eighth Chinese nuclear test: about 3 Mt, roughly 200 Hiroshimas, dropped from an aircraft over Lop Nur.

A thermonuclear bomb has two stages. The first is an ordinary fission charge, and its radiation compresses and ignites the second. Until 1968 the Chinese first stages used uranium. This was [the first one with plutonium](https://physicstoday.aip.org/features/the-chinese-nuclear-tests-1964-1996). You need less of it, so the warhead gets lighter, which matters if a missile has to carry it.

| Date | Yield | What was tested |
| :-- | :-- | :-- |
| 16 Oct 1964 | 22 kt | First atomic bomb |
| 14 May 1965 | 35 kt | First drop from an aircraft |
| 9 May 1966 | 200–300 kt | A device with thermonuclear material |
| 27 Oct 1966 | 12 kt | A live warhead on a missile |
| 28 Dec 1966 | 122 kt | Test of the two-stage design |
| 17 Jun 1967 | 3.3 Mt | First full-yield hydrogen bomb |
| 24 Dec 1967 | 10–20 kt | Failure |
| **27 Dec 1968** | **about 3 Mt** | **The one Apollo 8 photographed** |

From the first atomic bomb to a hydrogen bomb China took 32 months. The US needed 86, the USSR 75, France 103.

China announced the test the next day. [*Peking Review*](https://massline.org/PekingReview/PR1969/PR1969-01.pdf) called it a gift to the Ninth Party Congress, but gave neither the exact time nor the place.

## Results

| | Value | How sure |
| :-- | :-- | :-- |
| **Position** | 40.65° N, 90.1° E | about 20 km |
| **Time of frame 2650** | 07:37 UTC | about 10 min. Reference lists give 07:30, also approximate |
| **Distance from Earth** | 99,300 km | about 1 % |
| **First frame after the burst** | 3–8 s | depends on the brightness estimate |
| **Radiated power** | ~45, ~2, ~0.3 kt/s in the three frames | order of magnitude |
| **Cloud height** | 16.5 km | 14–19 km |
| **Before the flash** | nothing at the site ~42 min earlier | those frames are dark and hazy |

One kt/s is the energy of a kiloton of TNT released every second, or 4.2 TW. All the power stations in the world together average about 3.5 TW.

Seen from the spacecraft, the flash was about magnitude −12 in the first frame: a little fainter than the full Moon and far brighter than any planet. Anyone looking at the right spot could have seen it with the naked eye.

![Lop Nur before and after the test](media/before_after_en.jpg)

## How it works

### 1. Time from the size of the Earth

There is no clock on the film, but there is the Earth. The spacecraft was falling towards it, so the disc grew from frame to frame.

The film perforations give the scale of the scan: their pitch is a known standard, 4.7498 mm, and it takes 959.3 pixels, so one pixel is 4.951 µm. With an 80 mm lens, the disc radius $r$ gives the altitude:

```math
H = \frac{R_\oplus}{\sin\left(\arctan\frac{r}{f}\right)} - R_\oplus
```

This is the simple version. The code uses an ellipsoidal Earth that is off-centre in the frame. The altitude is then compared with the Apollo 8 Flight Journal, which has altitudes with exact times.

### 2. Position from the map

Small windows of the photo are matched automatically with NASA Blue Marble, rendered from the same viewpoint. The matches (yellow circles) fix the position and rotation of the camera. Three frames give the same point within 0.1° of longitude: 2650 with the flash, 2654 and 2656 through the terrain around it.

![Tie points and the photo unwrapped onto a map](media/georeference_en.jpg)

### 3. Brightness from three exposures

The three frames show the same ground with exposures one stop apart, and that gives the response curve of the film. With it, the flash can be compared with the background. For a yield $W$ in kilotons, Glasstone and Dolan give the peak power and its time:

```math
P_{max} = 3.18\,W^{0.56} \approx 280\ \text{kt/s}, \qquad t_{max} = 0.0417\,W^{0.44} \approx 1.4\ \text{s}
```

The decay after the peak is roughly

```math
\frac{P}{P_{max}} = \frac{2\tau^2}{1+\tau^4}, \qquad \tau = \frac{t}{t_{max}}
```

The first frame is at about 15 % of the peak, which puts it 3–8 seconds after the burst.

### 4. Cloud height from its shift

Half an hour later a brown patch appears at the same spot, and by 55 minutes it has moved east.

![Difference images](media/cloud_difference_en.jpg)

We see Lop Nur almost edge-on, so a high cloud looks displaced even without wind. That part of the shift is there from the start, while the wind drift grows with time. The archived wind for that day (NCEP/NCAR Reanalysis) then shows which height fits both series of frames:

![Which cloud height explains the shift best](media/cloud_height_en.jpg)

Without any weather data, from the pictures alone, the answer is 16 ± 6 km.

## Did the crew know?

The coincidence is almost too good. Anders had a [master's degree in nuclear engineering](https://usna.edu/Notables/Bios/1955anders.php), he was on watch, and the first frame came seconds after the burst. So could someone have tipped the crew off? I looked, and found no trace of it:

- **The series was routine.** On his watches Anders photographed the Earth every 15–35 minutes. This one looks like the others: three exposures, then half an hour of nothing.
- **The radio is silent.** In the air-to-ground recording around the burst there is only noise, and the first conversation starts about forty minutes later. It does not mention a flash.
- **The logbooks have nothing.** But the photo log has no entries for the way back at all, so this is weak evidence.
- **Intelligence was not that precise.** The day before the first Chinese test in 1964, [the CIA](https://history.state.gov/historicaldocuments/frus1964-68v30/d56) said it could come at any time and expected it within 6–8 months.

With this shooting rhythm, the chance of catching such a flash is about 1–3 %. Rare, but not a miracle. A private word before launch would leave no trace, so it cannot be ruled out completely.

In 1975 Anders became the first chairman of the US Nuclear Regulatory Commission. He died in a plane crash in June 2024, two and a half years before the flash was found.

## Run it

```bash
pip install -r requirements.txt

python src/02_georeference.py       # camera position for 8 frames, a few minutes
python src/03_locate_and_time.py    # where and when
python src/04_cloud_height.py       # cloud height
python src/06_figures.py            # figures in media/
```

Everything these steps need is in the repository. Steps 01 and 05 start from the raw scans, 1.36 GB per frame, which are not included:

```bash
python src/01_extract_crops.py /path/to/scans    # AS08-16-2648.tif and so on
python src/05_brightness.py
```

The scans are in the [March to the Moon](https://tothemoon.im-ldi.com) archive. You need the raw 16-bit TIFFs of frames 2648–2652 and 2654–2656 (2650–2652 are enough for step 05).

<details>
<summary><b>What is where</b></summary>

| Path | What it is |
| :-- | :-- |
| `src/config.py` | all inputs: lens, scale, crop positions, measured points |
| `src/camera.py` | camera model over the WGS84 ellipsoid |
| `src/01…06_*.py` | the steps, in order |
| `src/get_wind.py` | downloads the 1968 wind from NOAA |
| `data/crops/` | crops of the scans, 8-bit with a square-root tone curve |
| `data/film_timeline.csv` | frames 2619–2658 dated by the size of the Earth. Made from smaller JPEGs, so dark frames can be off by 10 min or more |
| `results/` | the numbers behind this page, JSON |
| `media/` | figures, English and Russian |

</details>

## What is uncertain

- **Nobody outside has reviewed this.** I did the calculations together with Claude. If you find a mistake, please open an issue.
- **The absolute brightness rests on an assumption** about how bright hazy ground near the limb is (`REFLECTANCE` in step 05). The core of the flash is also burnt out in 2650. A factor of 2–3 either way is possible.
- **The interval between the frames is not settled.** The decay formula stretches 2650–2652 to 20 seconds or more, Deese estimates about 10. The formula is rough that long after the burst.
- **A 1 % error in the focal length moves the clock by 7 minutes.** The intervals between series are much more reliable.
- **It is not a mushroom cloud in the picture.** The patch is a few scan pixels across and seen from the side, so its shape cannot be resolved.
- **Some points were measured by separate scripts** that are not here: the centre of the flash, the centre of the cloud, and the test site in frames 2654 and 2656. Their pixel coordinates are in `src/config.py`.

## Sources

- [Rupert Deese, Apollo 8 flash](https://rh.deese.org/posts/apollo-8-flash/)
- [Thomas Reed, The Chinese nuclear tests, 1964–1996, Physics Today](https://physicstoday.aip.org/features/the-chinese-nuclear-tests-1964-1996)
- [Hui Zhang, The short march to China's hydrogen bomb, Bulletin of the Atomic Scientists](https://thebulletin.org/2024/04/the-short-march-to-chinas-hydrogen-bomb/)
- [US intelligence on Chinese tests, appendix D](https://irp.fas.org/dia/product/prc_72/app_d.htm)
- Glasstone and Dolan, *The Effects of Nuclear Weapons*, 1977, chapter 7
- Apollo 8 Flight Journal, NASA
- NCEP/NCAR Reanalysis 1, NOAA PSL

## Licence and credits

Code: [MIT](LICENSE). Text and figures: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), please credit Viktor Bulybenko.

Film scans: NASA/JSC/ASU. Map: NASA Blue Marble. Neither NASA nor ASU endorses this work.
