# Lord Krishna: ASCII-art reel in Python

A 30-second vertical video (1080×1920, 30 fps) of Lord Krishna holding the Sudarshan Chakra. The whole picture is drawn as coloured text characters by one Python script.

<img src="preview.jpg" width="300" alt="ASCII-art Krishna with a golden Sudarshan Chakra on his index finger, in front of a blue nebula">

**What happens in the video**

| Time | Scene |
|---|---|
| 0–10 s | Characters rain down and lock together into Krishna, then the lotus lights up |
| 10–16 s | The chakra builds on his index finger: collar, spokes, rim, blades |
| 16–23 s | The chakra spins while stars appear one by one |
| 23–30 s | The nebula spreads out from behind him, then the finished scene holds |

The video has no sound, so you can add your own.

## Setup

You need **Python 3.9 or newer** and **FFmpeg**.

### 1. Install FFmpeg

| System | Command |
|---|---|
| Windows | `winget install Gyan.FFmpeg`, then open a new terminal |
| macOS | `brew install ffmpeg` |
| Ubuntu / Debian | `sudo apt install ffmpeg` |

Check it with `ffmpeg -version`.

### 2. Get the code

```bash
git clone https://github.com/vaib-pod/lord_krishna.git
cd lord_krishna
```

### 3. Install the Python packages

**Windows**

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

**macOS**

```bash
brew install cairo pkg-config
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Ubuntu / Debian**

```bash
sudo apt install python3-venv python3-dev build-essential pkg-config libcairo2-dev
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run it

Start with a single frame. It takes a few seconds and proves the setup works:

```bash
python krishna_ascii.py still still.png
```

Then render the full video:

```bash
python krishna_ascii.py
```

This saves `krishna_reel.mp4` in the current folder. All 900 frames are drawn on the CPU, so expect over 10 minutes on 2 cores and less with more (it uses up to 8).

| Command | Result |
|---|---|
| `python krishna_ascii.py` | Full video, `krishna_reel.mp4` |
| `python krishna_ascii.py reel my_video.mp4` | Full video with your own file name |
| `python krishna_ascii.py still out.png` | The finished scene as one image |
| `python krishna_ascii.py frame 13.5 out.png` | The frame at 13.5 seconds |

## Change it

These settings are near the top of `krishna_ascii.py`:

| Setting | What it does |
|---|---|
| `T_START`, `T_CROWN`, `T_LOTUS` | When Krishna starts forming, is complete, and the lotus lights up |
| `T_CHAKRA`, `T_FORGED` | When the chakra starts and finishes building |
| `T_STARS`, `T_SPACE`, `T_FULL` | When the stars appear, the nebula opens, and it fills the frame |
| `DURATION` | Length of the video in seconds |
| `SPIN` | Chakra speed, in radians per second |
| `CHARS` | The characters used to draw the picture |

Use `frame` to preview a change before rendering the whole video.

The hand, chakra and lotus positions are set for this artwork, so a different picture needs new coordinates and a new mask.

## How it works

1. **Layers.** `krishna_mask.png` separates Krishna from the background of `krishna_art.jpg`. The raised hand is redrawn in code so the index finger holds the chakra.
2. **Chakra.** The wheel is drawn flat with Cairo, then projected in perspective so you look up at its underside.
3. **ASCII.** Each frame is split into 5×8 pixel cells, a grid of 216×240 characters. Each cell gets a character whose shape fits it, coloured from the picture underneath.
4. **Video.** Frames go straight to FFmpeg, with one process per CPU core, and the parts are joined at the end.

## Files

| File | Purpose |
|---|---|
| `krishna_ascii.py` | The whole program |
| `krishna_art.jpg` | Source artwork |
| `krishna_mask.png` | Cutout mask of Krishna |
| `DejaVuSansMono-Bold.ttf` | Font used for the characters |
| `requirements.txt` | Python packages |

Keep these files in the same folder.

## Problems

| Problem | Fix |
|---|---|
| `ffmpeg was not found` | Install FFmpeg and open a new terminal |
| `pycairo` fails to install | Install the Cairo system packages from step 3. You can also run `pip install numpy opencv-python pillow cairocffi` instead; the script accepts either, but `cairocffi` needs the Cairo library on your system |
| `ImportError: libGL.so.1` on a server | `pip uninstall opencv-python`, then `pip install opencv-python-headless` |
| It runs out of memory | Lower the `8` in `min(cpu_count(), 8)` inside `render_reel` |

## Credits and usage

The source artwork is by another artist and is used here with permission. That permission does not extend to you: ask the artist before reusing `krishna_art.jpg`, `krishna_mask.png`, `preview.jpg` or videos made from them.

The font is [DejaVu Sans Mono Bold](https://dejavu-fonts.github.io/), which is free to redistribute under its own licence.
