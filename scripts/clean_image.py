"""Remove the visible Gemini star from images. Writes new PNG files, never touches the source."""
import argparse
from pathlib import Path

import cv2 as cv
import numpy as np

ASSETS = Path(__file__).resolve().parents[1] / "assets"
MASK = np.load(ASSETS / "alpha-image.npy")


def resized(r):
    interp = cv.INTER_AREA if 2 * r < MASK.shape[0] else cv.INTER_CUBIC
    return np.clip(cv.resize(MASK, (2 * r, 2 * r), interpolation=interp), 0, .95)


def highpass(x, sigma):
    return x - cv.GaussianBlur(x, (0, 0), sigma)


def standard_spot(w, h):
    """Flow places the star 1/6 of the short side from both edges, 1/15 of it wide."""
    short = min(w, h)
    return round(w - short / 6), round(h - short / 6), round(short / 15 * 90 / 102)


def check_standard(img):
    h, w = img.shape[:2]
    cx, cy, r = standard_spot(w, h)
    pad = max(2, r // 20)
    box = img[cy - r - pad:cy + r + pad, cx - r - pad:cx + r + pad]
    gray = highpass(cv.cvtColor(box, cv.COLOR_BGR2GRAY).astype("f"), r / 4)
    t = highpass(resized(r).astype("f"), r / 4)
    _, peak, _, (mx, my) = cv.minMaxLoc(cv.matchTemplate(gray, t, cv.TM_CCOEFF_NORMED))
    return float(peak), cx + mx - pad, cy + my - pad, r


def locate(img):
    """Find the star: standard Flow spot first, then the bottom-right corner. Returns (score, cx, cy, r)."""
    spot = check_standard(img)
    if spot[0] >= .45:
        return spot
    h, w = img.shape[:2]
    x0, y0 = int(w * .70), int(h * .72)
    gray = cv.cvtColor(img[y0:, x0:], cv.COLOR_BGR2GRAY).astype("f")
    side = max(w, h)
    sigma = max(8., side * .009)
    hp = highpass(gray, sigma)
    lo, hi = max(10, int(side * .010)), max(24, int(side * .065))
    best = (-1., 0, 0, 0)

    def scan(radii):
        nonlocal best
        for r in radii:
            if r < 8 or 2 * r >= min(hp.shape):
                continue
            t = highpass(resized(r).astype("f"), sigma)
            _, peak, _, (mx, my) = cv.minMaxLoc(cv.matchTemplate(hp, t, cv.TM_CCOEFF_NORMED))
            if peak > best[0]:
                best = (float(peak), x0 + mx + r, y0 + my + r, r)

    scan(range(lo, hi + 1, 3))
    scan(range(best[3] - 3, best[3] + 4))
    # Away from the standard spot, ask for stronger evidence.
    return best if best[0] >= .6 else (min(best[0], .44), *best[1:])


def unblend(patch, alpha):
    m = alpha[:, :, None]
    return (patch.astype("f") - 255 * m) / (1 - m)


def mend_rim(patch, alpha):
    """Rebuild the thin star outline, where resampling makes the blend inexact, and match local grain."""
    grad = np.hypot(cv.Sobel(alpha, cv.CV_32F, 1, 0), cv.Sobel(alpha, cv.CV_32F, 0, 1))
    rim = cv.dilate((grad > .12 * grad.max()).astype("uint8"), np.ones((3, 3), "uint8"))
    fixed = cv.inpaint(patch, rim, 3, cv.INPAINT_TELEA).astype("f")
    flat = (alpha < .012) & (rim == 0)
    luma = cv.cvtColor(patch, cv.COLOR_BGR2GRAY).astype("f")
    # Median based, so folds and edges do not count as grain.
    sigma = 1.48 * float(np.median(np.abs(highpass(luma, 1.5)[flat])))
    grain = np.random.default_rng(0).normal(0, sigma, luma.shape).astype("f")
    soft = cv.GaussianBlur(rim.astype("f"), (0, 0), .8)[:, :, None]
    return patch * (1 - soft) + (fixed + grain[:, :, None]) * soft


def clean(img, spot=None, min_score=.45):
    """Return (cleaned image, info). The image is unchanged when no star is confirmed."""
    score, cx, cy, r = spot or locate(img)
    h, w = img.shape[:2]
    info = {"found": False, "score": round(score, 3), "center": (cx, cy), "width": round(r * 102 / 90)}
    if score < min_score or min(cx, cy, w - cx, h - cy) < r:
        return img, info
    # The star is a fixed shape, so only its opacity and size need a fine fit.
    best = None
    for rr in (r - 1, r, r + 1):
        if min(cx, cy, w - cx, h - cy) < rr:
            continue
        a = resized(rr)
        pat = highpass(a.astype("f"), rr / 4)
        patch = img[cy - rr:cy + rr, cx - rr:cx + rr]
        for s in np.arange(.85, 1.16, .01):
            res = highpass(unblend(patch, np.clip(a * s, 0, .95)).mean(2), rr / 4)
            left = abs(float((res * pat).sum()) / float(np.sqrt((pat ** 2).sum())))
            edge = float(np.abs(res).mean())
            cost = left / rr + edge
            if best is None or cost < best[0]:
                best = (cost, rr, s)
    _, rr, s = best
    out = img.copy()
    area = np.s_[cy - rr:cy + rr, cx - rr:cx + rr]
    alpha = resized(rr)
    restored = np.clip(np.rint(unblend(img[area], np.clip(alpha * s, 0, .95))), 0, 255).astype("uint8")
    out[area] = np.clip(np.rint(mend_rim(restored, alpha)), 0, 255)
    t = highpass(resized(rr).astype("f"), rr / 4)
    after = highpass(cv.cvtColor(out[area], cv.COLOR_BGR2GRAY).astype("f"), rr / 4)
    left = float(cv.matchTemplate(after, t, cv.TM_CCOEFF_NORMED)[0, 0])
    if abs(left) >= score:
        return img, info
    info.update(found=True, opacity=round(float(s), 2), score_after=round(left, 3))
    return out, info


def read(path):
    img = cv.imdecode(np.fromfile(str(path), np.uint8), cv.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"Cannot read image: {path}")
    return img


def write(path, img):
    cv.imencode(path.suffix, img)[1].tofile(str(path))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sources", type=Path, nargs="+")
    p.add_argument("--out", type=Path, help="Output folder (default: next to each source)")
    p.add_argument("--center", type=int, nargs=2, metavar=("X", "Y"), help="Star centre, when detection fails")
    p.add_argument("--width", type=int, help="Star width in pixels, used with --center")
    a = p.parse_args()
    if bool(a.center) != bool(a.width):
        p.error("--center and --width go together")
    failed = 0
    for src in a.sources:
        folder = a.out or src.parent
        folder.mkdir(parents=True, exist_ok=True)
        dst, qa = folder / f"{src.stem}-clean.png", folder / f"{src.stem}-clean.qa.jpg"
        if dst.exists():
            print(f"SKIP {src.name}: {dst.name} already exists")
            failed += 1
            continue
        img = read(src)
        spot = (1., *a.center, round(a.width * 90 / 102)) if a.center else None
        out, info = clean(img, spot)
        if not info["found"]:
            print(f"NOT FOUND {src.name}: {info}")
            failed += 1
            continue
        write(dst, out)
        cx, cy = info["center"]
        q = info["width"] * 2
        box = np.s_[max(0, cy - q):cy + q, max(0, cx - q):cx + q]
        write(qa, np.hstack([img[box], out[box]]))
        print(f"OK {dst} {info}")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
