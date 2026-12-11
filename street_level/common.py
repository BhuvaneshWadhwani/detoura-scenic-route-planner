"""
Shared helpers for the street-level comparison notebook (Apple Look Around vs Mapillary).

Everything here is the same logic as in lookaround_demo.ipynb (cache, segmentation, formula),
moved into one file so the comparison notebook stays short.
"""
import io
import json
import math
import pickle
import time
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from PIL import Image
import pillow_heif
import requests
import torch
import torch.nn.functional as F
from streetlevel import lookaround
from transformers import SegformerImageProcessor, SegformerForSemanticSegmentation

pillow_heif.register_heif_opener()
torch.set_num_threads(6)

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache"
OUT = ROOT / "outputs"
FIG = OUT / "figures"
for d in [CACHE / "tiles", CACHE / "faces", CACHE / "masks", CACHE / "mapillary" / "img", FIG]:
    d.mkdir(parents=True, exist_ok=True)

CONFIG = {
    "center": (49.4142, 8.7100),                 # Alte Brücke
    "bbox": (8.700, 49.408, 8.715, 49.416),      # (west, south, east, north) — same as lookaround_demo
    "face_zoom": 4,                              # chosen in lookaround_demo (1104×944 px)
    "faces": [0, 1, 2, 3],                       # back, left, front, right
    "pause_s": 0.4,
    "model": "nvidia/segformer-b2-finetuned-ade-512-512",
    "weights": {"G": 0.45, "S": 0.20, "W": 0.20, "C": 0.15},
    "sky_cap": 0.4,
    "water_cap": 0.3,
}

# ---------------------------------------------------------------- style
BG, ACC1, ACC2, FG, MUTED = "#080B12", "#23E6A8", "#00D9FF", "#E6EDF3", "#8B95A7"
SRC_COLORS = {"Look Around": ACC2, "Mapillary": "#F5A524"}
APPLE_CREDIT = "Imagery © Apple (Look Around), accessed via streetlevel"
MLY_CREDIT = "Imagery © Mapillary contributors, CC BY-SA 4.0"
OSM_CREDIT = "© OpenStreetMap contributors"


def setup_style():
    plt.rcParams.update({
        "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG,
        "text.color": FG, "axes.labelcolor": FG, "xtick.color": FG, "ytick.color": FG,
        "axes.edgecolor": "#2A3140", "font.size": 11, "figure.dpi": 70,
    })


def credit(fig, text):
    fig.text(0.995, 0.008, text, ha="right", va="bottom", fontsize=8, color=MUTED)


SAVED = []


def save_fig(fig, name):
    path = FIG / name
    fig.savefig(path, dpi=160, bbox_inches="tight", pad_inches=0.15)
    SAVED.append(path.name)
    print("saved", path.relative_to(ROOT))


def dist_m(lat1, lon1, lat2, lon2):
    """Distance in metres (fine for a few hundred metres)."""
    return math.hypot((lat2 - lat1) * 111_320, (lon2 - lon1) * 111_320 * math.cos(math.radians(lat1)))


# ---------------------------------------------------------------- Look Around (cache first)
session = requests.Session()
_AUTH = None


def latlon_to_tile(lat, lon, z=17):
    n = 2 ** z
    x = int((lon + 180) / 360 * n)
    y = int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
    return x, y


def get_tile(x, y):
    path = CACHE / "tiles" / f"{x}_{y}.pkl"
    if path.exists():
        return pickle.loads(path.read_bytes())
    tile = lookaround.get_coverage_tile(x, y, session=session)
    path.write_bytes(pickle.dumps(tile))
    time.sleep(CONFIG["pause_s"])
    return tile


def la_face(pano, face, zoom=None):
    """Look Around face from cache (downloads only if it is missing)."""
    global _AUTH
    zoom = CONFIG["face_zoom"] if zoom is None else zoom
    path = CACHE / "faces" / f"{pano.id}_{pano.build_id}_f{face}_z{zoom}.jpg"
    if path.exists():
        return Image.open(path).convert("RGB")
    _AUTH = _AUTH or lookaround.Authenticator()
    heic = lookaround.get_panorama_face(pano, face, zoom, _AUTH, session=session)
    img = Image.open(io.BytesIO(heic)).convert("RGB")
    img.save(path, quality=92)
    time.sleep(CONFIG["pause_s"])
    return img


# ---------------------------------------------------------------- segmentation + formula
KEYWORDS = {
    "green":   ["tree", "grass", "plant", "flower", "palm", "field", "vegetation", "terrain"],
    "sky":     ["sky"],
    "water":   ["water", "river", "sea", "lake", "waterfall"],
    "clutter": ["car", "bus", "truck", "van", "motorcycle", "motorbike", "minibike"],
    "building": ["building", "house"],
    "road":    ["road", "sidewalk"],
}


class Segmenter:
    """SegFormer wrapper: label mask + mean confidence (max softmax probability)."""

    def __init__(self, name=CONFIG["model"]):
        self.name = name
        self.tag = name.split("/")[-1]
        self.proc = SegformerImageProcessor.from_pretrained(name)
        self.model = SegformerForSemanticSegmentation.from_pretrained(name).eval()
        self.id2label = {int(k): v.strip() for k, v in self.model.config.id2label.items()}
        self.groups = {g: [i for i, lab in self.id2label.items() if lab.lower() in kws]
                       for g, kws in KEYWORDS.items()}

    @torch.inference_mode()
    def predict(self, img):
        inputs = self.proc(images=img, return_tensors="pt")
        logits = self.model(**inputs).logits
        logits = F.interpolate(logits, size=(img.height // 2, img.width // 2), mode="bilinear")
        prob = logits.softmax(1)
        conf, mask = prob.max(1)
        return mask[0].numpy().astype(np.uint8), float(conf.mean())

    def shares(self, mask):
        return {g: float(np.isin(mask, ids).sum() / mask.size) for g, ids in self.groups.items()}


def cached_prediction(seg, key, img_fn, folder):
    """Mask + confidence + seconds, cached as PNG + JSON in cache/<folder>/<model>/."""
    d = CACHE / folder / seg.tag
    d.mkdir(parents=True, exist_ok=True)
    mpath, jpath = d / f"{key}.png", d / f"{key}.json"
    if mpath.exists() and jpath.exists():
        return np.array(Image.open(mpath)), json.loads(jpath.read_text(encoding="utf-8"))
    t = time.perf_counter()
    mask, conf = seg.predict(img_fn())
    meta = {"confidence": conf, "seconds": time.perf_counter() - t}
    Image.fromarray(mask).save(mpath)
    jpath.write_text(json.dumps(meta), encoding="utf-8")
    return mask, meta


def indicators(shares):
    return pd.DataFrame({
        "G": shares["green"],
        "S": np.minimum(shares["sky"], CONFIG["sky_cap"]) / CONFIG["sky_cap"],
        "W": np.minimum(shares["water"], CONFIG["water_cap"]) / CONFIG["water_cap"],
        "C": shares["clutter"],
    })


def visual_score(ind, weights=None):
    w = weights or CONFIG["weights"]
    return (w["G"] * ind.G + w["S"] * ind.S + w["W"] * ind.W + w["C"] * (1 - ind.C)).clip(0, 1)


# ---------------------------------------------------------------- image quality (no labels needed)
def sharpness(img):
    """Variance of a Laplacian filter on a 512-px grayscale copy: higher = sharper."""
    g = np.asarray(img.convert("L").resize((512, round(512 * img.height / img.width))), dtype=np.float32)
    lap = g[1:-1, :-2] + g[1:-1, 2:] + g[:-2, 1:-1] + g[2:, 1:-1] - 4 * g[1:-1, 1:-1]
    return float(lap.var())


def exposure(img):
    """Mean brightness (0–255) and share of clipped (very dark or very bright) pixels."""
    g = np.asarray(img.convert("L"), dtype=np.float32)
    return float(g.mean()), float(((g < 8) | (g > 247)).mean())


# ---------------------------------------------------------------- palettes
CITYSCAPES_PALETTE = np.array([
    (128, 64, 128), (244, 35, 232), (70, 70, 70), (102, 102, 156), (190, 153, 153), (153, 153, 153),
    (250, 170, 30), (220, 220, 0), (107, 142, 35), (152, 251, 152), (70, 130, 180), (220, 20, 60),
    (255, 0, 0), (0, 0, 142), (0, 0, 70), (0, 60, 100), (0, 80, 100), (0, 0, 230), (119, 11, 32)], np.uint8)
ADE_PALETTE = np.array([
    [120,120,120],[180,120,120],[6,230,230],[80,50,50],[4,200,3],[120,120,80],[140,140,140],[204,5,255],
    [230,230,230],[4,250,7],[224,5,255],[235,255,7],[150,5,61],[120,120,70],[8,255,51],[255,6,82],
    [143,255,140],[204,255,4],[255,51,7],[204,70,3],[0,102,200],[61,230,250],[255,6,51],[11,102,255],
    [255,7,71],[255,9,224],[9,7,230],[220,220,220],[255,9,92],[112,9,255],[8,255,214],[7,255,224],
    [255,184,6],[10,255,71],[255,41,10],[7,255,255],[224,255,8],[102,8,255],[255,61,6],[255,194,7],
    [255,122,8],[0,255,20],[255,8,41],[255,5,153],[6,51,255],[235,12,255],[160,150,20],[0,163,255],
    [140,140,140],[250,10,15],[20,255,0],[31,255,0],[255,31,0],[255,224,0],[153,255,0],[0,0,255],
    [255,71,0],[0,235,255],[0,173,255],[31,0,255],[11,200,200],[255,82,0],[0,255,245],[0,61,255],
    [0,255,112],[0,255,133],[255,0,0],[255,163,0],[255,102,0],[194,255,0],[0,143,255],[51,255,0],
    [0,82,255],[0,255,41],[0,255,173],[10,0,255],[173,255,0],[0,255,153],[255,92,0],[255,0,255],
    [255,0,245],[255,0,102],[255,173,0],[255,0,20],[255,184,184],[0,31,255],[0,255,61],[0,71,255],
    [255,0,204],[0,255,194],[0,255,82],[0,10,255],[0,112,255],[51,0,255],[0,194,255],[0,122,255],
    [0,255,163],[255,153,0],[0,255,10],[255,112,0],[143,255,0],[82,0,255],[163,255,0],[255,235,0],
    [8,184,170],[133,0,255],[0,255,92],[184,0,255],[255,0,31],[0,184,255],[0,214,255],[255,0,112],
    [92,255,0],[0,224,255],[112,224,255],[70,184,160],[163,0,255],[153,0,255],[71,255,0],[255,0,163],
    [255,204,0],[255,0,143],[0,255,235],[133,255,0],[255,0,235],[245,0,255],[255,0,122],[255,245,0],
    [10,190,212],[214,255,0],[0,204,255],[20,0,255],[255,255,0],[0,153,255],[0,41,255],[0,255,204],
    [41,0,255],[41,255,0],[173,0,255],[0,245,255],[71,0,255],[122,0,255],[0,255,184],[0,92,255],
    [184,255,0],[0,133,255],[255,214,0],[25,194,194],[102,255,0],[92,0,255]], np.uint8)


def colorize(mask, palette=ADE_PALETTE, size=None):
    im = Image.fromarray(palette[mask])
    return im.resize(size, Image.NEAREST) if size else im
