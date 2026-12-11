"""bgmedia.py — сахна фонына сурет/видео (архив стилі).

Жоспардағы сахнаға: "bg": "Бастапқы/foto.jpg"  немесе  "bg": {"src": "...mp4", "start": 3.0, "fx": 0.5, "fy": 0.4}
Фото: жартылай ақ-қара, қараңғы, баяу зум (Ken Burns), виньетка; сахналар арасы жұмсақ ауысады.
theme.bg_tint — түс реңкі (әдепкі қою қызыл), theme.bg_dark — қараңғылық (0..1, әдепкі 0.5).
"""
import os
import numpy as np
import cv2

_IMG = {}
_CAP = {}


def _spec(bg):
    return {"src": bg} if isinstance(bg, str) else dict(bg)


def _cover(img, W, H, fx=0.5, fy=0.5, scale=1.0):
    h, w = img.shape[:2]
    k = max(W / w, H / h) * scale
    nw, nh = int(w * k + 0.5), int(h * k + 0.5)
    r = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
    x0 = int(np.clip(fx * nw - W / 2, 0, nw - W))
    y0 = int(np.clip(fy * nh - H / 2, 0, nh - H))
    return r[y0:y0 + H, x0:x0 + W]


def _raw(spec, t_local):
    src = spec["src"]
    if src.lower().endswith((".mp4", ".mov", ".webm", ".mkv")):
        cap = _CAP.get(src)
        if cap is None:
            cap = _CAP[src] = cv2.VideoCapture(src)
        fps = cap.get(cv2.CAP_PROP_FPS) or 25
        n = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 1
        fi = int((spec.get("start", 0) + max(0, t_local)) * fps) % max(1, int(n))
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, fr = cap.read()
        return fr if ok else np.zeros((10, 10, 3), np.uint8)
    if src not in _IMG:
        im = cv2.imread(src, cv2.IMREAD_COLOR)
        if im is None:
            raise SystemExit("фон суреті ашылмады: " + src)
        _IMG[src] = im
    return _IMG[src]


class BgLayer:
    def __init__(self, plan, tl, W, H):
        self.W, self.H = W, H
        th = plan.get("theme", {})
        tint = th.get("bg_tint", "#6B0F14").lstrip("#")
        self.tint = np.array([int(tint[4:6], 16), int(tint[2:4], 16), int(tint[0:2], 16)], np.float32)
        self.dark = float(th.get("bg_dark", 0.5))
        self.items = []  # (s, e, spec)
        sc_tl = list(zip(plan["scenes"], tl["scenes"]))
        last = None
        for i, (sc, t) in enumerate(sc_tl):
            if sc.get("bg"):
                last = _spec(sc["bg"])
            e = sc_tl[i + 1][1]["s"] if i + 1 < len(sc_tl) else tl["dur"] + 1
            if last:
                self.items.append((t["s"], e, last, i))
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
        self.vig = np.clip(1.15 - d ** 2 * 0.75, 0.25, 1)[:, :, None]

    def active(self):
        return bool(self.items)

    def _one(self, spec, t, s, e, idx):
        dur = max(1.0, e - s)
        p = np.clip((t - s) / dur, 0, 1)
        z0, z1 = (1.0, 1.10) if idx % 2 == 0 else (1.10, 1.0)
        img = _cover(_raw(spec, t - s), self.W, self.H, spec.get("fx", 0.5), spec.get("fy", 0.45),
                     z0 + (z1 - z0) * p)
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)[:, :, None]
        col = img.astype(np.float32)
        mix = g * 0.75 + col * 0.25                      # жартылай ақ-қара
        mix = mix * (1 - 0.18) + self.tint * (g / 255.0) * 0.18 * 2.2   # реңк
        return mix

    def frame(self, t):
        cur = None
        for it in self.items:
            if it[0] - 0.4 <= t:
                cur = it
        if cur is None:
            return None
        s, e, spec, idx = cur
        out = self._one(spec, t, s, e, idx)
        k = self.items.index(cur)
        if k > 0 and t < s + 0.4 and self.items[k - 1][2] is not spec:
            ps, pe, pspec, pidx = self.items[k - 1]
            a = np.clip((t - (s - 0.4)) / 0.8, 0, 1)
            out = self._one(pspec, t, ps, pe, pidx) * (1 - a) + out * a
        out = out * (1 - self.dark) * self.vig
        return np.clip(out, 0, 255)
