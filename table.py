"""The table past the photographs' edges → photos/table.avif. photobook.py runs it.

The photographs of the closed book show half the table bare each. Patches of it are laid
outward from the photograph's edge, each cut into the last where the two match best
(image quilting, Efros and Freeman 2001). The wood is all photographed; the light is the
edge's own, carried outward and falling off. The middle is left clear for the photograph.
"""
import numpy as np
from PIL import Image
from scipy.fft import irfft2, rfft2
from scipy.ndimage import distance_transform_edt, find_objects, gaussian_filter, label

W = 1400                                # px to the photograph's width
X, Y = .5, .4                           # how far past it at the sides, and above and below: .table in photobook.css
PATCH, LAP = 210, 52
MARK = 17                               # px: a scratch or chip longer than this is remembered by whoever looks
BANDS = ((0, 4, 2), (4, 17, 8), (17, None, 22))     # detail between two blurs, and the width its seams blend over
# the photograph's edges fade over these parts of it, clear of the paper, and wider at the corner a hand comes in from
LEFT, RIGHT, TOP, FOOT, CORNER = .022, .045, .07, .07, (.13, .17)
FLAT = (27, 17, 13)                     # --table in photobook.css, past the image's own edge


def blur(a, s):
    return np.stack([gaussian_filter(a[..., c], s, mode="nearest") for c in range(a.shape[2])], -1)


def seam(err):
    """The cheapest way down through an overlap, as a column for each row."""
    cost = err.copy()
    for y in range(1, len(cost)):
        up = np.pad(cost[y - 1], 1, constant_values=np.inf)
        cost[y] += np.minimum(up[1:-1], np.minimum(up[:-2], up[2:]))
    path = [int(cost[-1].argmin())]
    for row in cost[-2::-1]:
        a = max(0, path[-1] - 1)
        path.append(a + int(row[a:path[-1] + 2].argmin()))
    return np.array(path[::-1])


class Wood:
    """The bare table, less its light, to take patches from, as it lies and turned half round.
    A patch taken often costs more, the more so for what stands out in it, and one with a
    long scratch or a big chip is laid once."""

    def __init__(self, pieces, rng):
        self.marks = [self.mark(p) for p in pieces]
        self.marks += [m[::-1, ::-1] for m in self.marks]
        self.stir = 2 * np.mean([(p ** 2).sum(2).mean() for p in pieces])       # how far two patches differ anyhow
        self.loud = [self.speck(p) for p in pieces]
        self.loud += [m[::-1, ::-1] for m in self.loud]
        pieces = pieces + [p[::-1, ::-1] for p in pieces]
        self.pieces, self.rng = pieces, rng
        self.used = [np.zeros(p.shape[:2]) for p in pieces]
        self.fft = [[rfft2(p[..., c]) for c in range(3)] for p in pieces]
        self.square = [rfft2((p ** 2).sum(2)) for p in pieces]

    @staticmethod
    def speck(p):
        g = gaussian_filter(p.mean(2), 1)
        g = gaussian_filter(np.maximum(g / g.std() - 1.5, 0), 5)
        return g / g.mean()

    @staticmethod
    def mark(p):
        g = gaussian_filter(p.mean(2), 1.2)
        parts, _ = label(g > 2.6 * g.std(), np.ones((3, 3)))
        long = [i + 1 for i, s in enumerate(find_objects(parts)) if max(s[0].stop - s[0].start, s[1].stop - s[1].start) > MARK]
        return gaussian_filter(np.isin(parts, long).astype(float), 3) > .08

    def match(self, want, known):
        costs = []
        mean = lambda a: (lambda t: (t[PATCH:, PATCH:] - t[:-PATCH, PATCH:] - t[PATCH:, :-PATCH] + t[:-PATCH, :-PATCH]) / PATCH ** 2)(np.pad(a, ((1, 0), (1, 0))).cumsum(0).cumsum(1))
        for p, f, sq, used, marks, loud in zip(self.pieces, self.fft, self.square, self.used, self.marks, self.loud):
            size = p.shape[:2]
            err = irfft2(sq * np.conj(rfft2(known.astype(float), size)), size) + (want[known] ** 2).sum()
            err -= 2 * sum(irfft2(f[c] * np.conj(rfft2(want[..., c] * known, size)), size) for c in range(3))
            err = np.maximum(err[:size[0] - PATCH + 1, :size[1] - PATCH + 1], 0) / known.sum()
            n, again = mean(used), mean(used * marks)
            costs.append(err * (1 + n) + self.stir * mean(used * loud) + 4e4 * again)
        least = min(c.min() for c in costs)
        near = [(i, y, x) for i, c in enumerate(costs) for y, x in np.argwhere(c <= least * 1.04)[:200]]
        i, y, x = near[self.rng.integers(len(near))]
        h, w = self.used[i].shape
        self.used[i][y:y + PATCH, x:x + PATCH] += 1
        self.used[(i + len(self.used) // 2) % len(self.used)][h - y - PATCH:h - y, w - x - PATCH:w - x] += 1
        return self.pieces[i][y:y + PATCH, x:x + PATCH]


def lay(canvas, known, wood, y, x):
    old, has = canvas[y:y + PATCH, x:x + PATCH], known[y:y + PATCH, x:x + PATCH]
    if has.all():
        return
    new = wood.match(old, has)
    err, keep = ((old - new) ** 2).sum(2), np.ones((PATCH, PATCH))
    # turned four ways, so that each side with table on it is the left one
    for k in range(4):
        e, h = np.rot90(err, k)[:, :LAP], np.rot90(has, k)[:, :LAP]
        if h.mean() > .6:
            side = np.rot90(keep, k)
            side *= np.arange(PATCH)[None, :] >= seam(e)[:, None]
    base, out, inside = np.where(has[..., None], old, new), 0, distance_transform_edt(has)
    for lo, hi, w in BANDS:
        a = np.where(has, 1 - (1 - gaussian_filter(keep, w, mode="nearest")) * np.clip(inside / (2.2 * w), 0, 1), 1)[..., None]
        band = lambda p: (blur(p, lo) if lo else p) - (blur(p, hi) if hi else 0)
        out = out + band(base) * (1 - a) + band(new) * a
    canvas[y:y + PATCH, x:x + PATCH], known[y:y + PATCH, x:x + PATCH] = out, True


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def make(files, bare, dest):
    """files: the photographs by id. bare: which of them show the table, and from where to where across."""
    def load(f):
        im = Image.open(f)
        im.draft("RGB", (2 * W, W))
        return np.asarray(im.convert("RGB").resize((W, round(W / 1.5)), Image.LANCZOS), np.float32)
    photos = {i: load(files[i]) for i, _, _ in bare}
    H = round(W / 1.5)
    u, v = (np.arange(W) + .5)[None] / W, (np.arange(H) + .5)[:, None] / H
    plate, known = np.zeros((H, W, 3), np.float32), np.zeros((H, W), bool)
    rim = np.broadcast_to((u < LEFT) | (u > 1 - RIGHT) | (v < TOP) | (v > 1 - FOOT), (H, W))
    for i, a, b in bare:
        m = np.broadcast_to((u >= a) & (u <= b), (H, W)) & ~known
        plate[m], known[m] = photos[i][m], True
    gap = rim & ~known
    plate[gap], known[gap] = photos[bare[0][0]][gap], True

    def level(a, m, s):                 # a blur that ignores what m leaves out
        return blur(np.where(m[..., None], a, 0), s) / np.maximum(gaussian_filter(m.astype(np.float32), s, mode="nearest"), 1e-4)[..., None]
    # the closed book's photographs differ a little from the rest, so the edge takes the light all of them share
    shared = blur(np.median([load(f) for f in list(files.values())[::4]], 0), 5)
    near = np.clip(1 - distance_transform_edt(~rim) / (.04 * W), 0, 1)
    plate += level(shared - blur(plate, 5), rim, 17) * (near * known)[..., None]
    light = level(plate, known, .075 * W)
    wood = np.where(known[..., None], plate - light, 0)

    x0, y0 = round(X * W), round(Y * H)
    h, w = H + 2 * y0, W + 2 * x0
    canvas, done = np.zeros((h, w, 3), np.float32), np.zeros((h, w), bool)
    canvas[y0:y0 + H, x0:x0 + W], done[y0:y0 + H, x0:x0 + W] = wood, known
    pieces = [wood[:, round(a * W):round(b * W)] for _, a, b in bare]
    source = Wood(pieces, np.random.default_rng(7))
    step = PATCH - LAP

    def places(a, b, n):                # before the photograph, along it, and after it
        return [max(0, q) for q in range(a + LAP - PATCH, -step, -step)], list(range(a + LAP - PATCH, b - LAP, step)), [min(n - PATCH, q) for q in range(b - LAP, n - PATCH + step, step)]
    (l, m, r), (t, c, f) = places(x0, x0 + W, w), places(y0, y0 + H, h)
    spots = {(y, x) for x in l + r for y in t + c + f} | {(y, x) for y in t + f for x in m}
    away = lambda p: max((x0 - p[1] - PATCH) / W, (p[1] - x0 - W) / W, (y0 - p[0] - PATCH) / W, (p[0] - y0 - H) / W)
    for y, x in sorted(spots, key=lambda p: (away(p), p)):
        lay(canvas, done, source, y, x)

    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    past = np.hypot(np.maximum(np.maximum(x0 - xx, xx - x0 - W + 1), 0), np.maximum(np.maximum(y0 - yy, yy - y0 - H + 1), 0)) / W
    glow = light[np.clip(yy - y0, 0, H - 1).astype(int), np.clip(xx - x0, 0, W - 1).astype(int)]
    ramp = lambda d: np.clip(past / d, 0, 1)[..., None]
    glow = glow * (1 - ramp(.12)) + blur(glow, .06 * W) * ramp(.12)
    glow = glow * (1 - ramp(.5)) + light[rim].mean(0) * ramp(.5)
    out = (glow + canvas) * (1 - .36 * ramp(.5) ** 1.25)
    end = smooth(np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) / (.09 * W))[..., None]
    out = np.array(FLAT) * (1 - end) + out * end

    u, v = (xx - x0 + .5) / W, (yy - y0 + .5) / H
    hand = 1 - np.hypot(np.maximum(u, 0) / CORNER[0], np.maximum(1 - v, 0) / CORNER[1])
    clear = (1 - smooth(1 - u / LEFT)) * (1 - smooth(1 - (1 - u) / RIGHT)) * (1 - smooth(1 - v / TOP)) * (1 - smooth(1 - (1 - v) / FOOT)) * (1 - smooth(hand / .8))
    alpha = np.where(past > 0, 1, 1 - clear)[..., None]
    out = np.where(alpha > .002, out, light[rim].mean(0))
    im = np.concatenate([np.clip(out, 0, 255), alpha * 255], -1).round().astype(np.uint8)
    part = dest.with_suffix(".part")
    Image.fromarray(im).save(part, format="AVIF", quality=90, speed=4)
    part.replace(dest)
