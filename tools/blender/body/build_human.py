"""Build tools/blender/body/human.npz from the MakeHuman base mesh (CC0 assets; sandbox only, needs the downloads).

    python3 build_human.py SRC_DIR OUT.npz

Keeps only the skin, blends a neutral athletic adult, removes facial and sexual detail by smoothing, and reduces the
rig weights to the bones human_body.py poses. Units: metres; axes: x forward, y left, z up.
"""
import gzip
import json
import sys

import numpy as np

SRC, OUT = sys.argv[1], sys.argv[2]
SCALE = 0.1075

# ---- mesh
V, faces, joints, cur = [], [], {}, None
helpers = {}
for line in open(f'{SRC}/base.obj'):
    p = line.split()
    if not p:
        continue
    if p[0] == 'v':
        V.append([float(x) for x in p[1:4]])
    elif p[0] in 'go':
        cur = p[1]
    elif p[0] == 'f':
        q = [int(x.split('/')[0]) - 1 for x in p[1:]]
        if cur == 'body':
            faces.append(q)
        elif cur.startswith('joint-'):
            joints.setdefault(cur[6:], set()).update(q)
V = np.array(V)
for name, amount in (('caucasian-male-young', .92), ('caucasian-female-young', .08), ('universal-male-young-maxmuscle-averageweight', .42)):
    for line in gzip.open(f'{SRC}/{name}.target.gz', 'rt'):
        if line[0] in '#\n':
            continue
        i, *d = line.split()
        V[int(i)] += amount * np.array([float(x) for x in d])
V = V[:, [2, 0, 1]] * SCALE
J = {k: V[sorted(v)].mean(0) for k, v in joints.items()}
F = np.array([f if len(f) == 4 else f + [f[-1]] for f in faces])
used = np.unique(F)
n = len(used)
assert used.max() == n - 1
V = V[:n]

# ---- close the open eye sockets with a fan over each boundary loop
edges = {}
for f in F:
    q = list(dict.fromkeys(f.tolist()))
    for a, b in zip(q, q[1:] + q[:1]):
        edges[(a, b)] = edges.get((a, b), 0) + 1
border = {b: a for (a, b) in edges if (b, a) not in edges}
new_faces, extra = [], []
while border:
    start = next(iter(border))
    loop, x = [], start
    while x in border:
        loop.append(x)
        x = border.pop(x)
    c = n + len(extra)
    extra.append(V[loop].mean(0))
    for a, b in zip(loop, loop[1:] + loop[:1]):
        new_faces.append([a, b, c, c])
    print('closed a hole of', len(loop), 'edges at', V[loop].mean(0).round(3))
if extra:
    V = np.vstack([V, extra])
    F = np.vstack([F, new_faces])
N = len(V)

# ---- weights
W = json.load(open(f'{SRC}/weights.default.json'))['weights']
BONES = ['pelvis', 'chest', 'head']
for s in 'lr':
    BONES += [f'{b}_{s}' for b in ('clav', 'arm1', 'arm2', 'fore1', 'fore2', 'hand', 'thigh1', 'thigh2', 'shin1', 'shin2', 'foot', 'toes')]
    BONES += [f'f{i}{k}_{s}' for i in range(1, 6) for k in (1, 2, 3)]
B = {b: i for i, b in enumerate(BONES)}


def target(name):
    base, _, side = name.partition('.')
    s = side.lower()
    if base in ('root', 'pelvis', 'spine05'):
        return {'pelvis': 1}
    if base == 'spine04':
        return {'pelvis': .85, 'chest': .15}
    if base == 'spine03':
        return {'pelvis': .55, 'chest': .45}
    if base == 'spine02':
        return {'pelvis': .15, 'chest': .85}
    if base in ('spine01', 'breast'):
        return {'chest': 1}
    if base == 'neck01':
        return {'chest': .75, 'head': .25}
    if base == 'neck02':
        return {'chest': .45, 'head': .55}
    if base == 'neck03':
        return {'chest': .15, 'head': .85}
    table = {'clavicle': 'clav', 'shoulder01': 'clav', 'upperarm01': 'arm1', 'upperarm02': 'arm2', 'lowerarm01': 'fore1', 'lowerarm02': 'fore2',
             'wrist': 'hand', 'upperleg01': 'thigh1', 'upperleg02': 'thigh2', 'lowerleg01': 'shin1', 'lowerleg02': 'shin2', 'foot': 'foot'}
    if base in table:
        return {f'{table[base]}_{s}': 1}
    if base.startswith('metacarpal'):
        return {f'hand_{s}': 1}
    if base.startswith('toe'):
        return {f'toes_{s}': 1}
    if base.startswith('finger'):
        i, k = base[6:].split('-')
        return {f'f{i}{k}_{s}': 1}
    return {'head': 1}   # face bones


M = np.zeros((N, len(BONES)))
for name, pairs in W.items():
    t = target(name)
    for i, w in pairs:
        if i < n:
            for b, k in t.items():
                M[i, B[b]] += w * k
M[n:, B['head']] = 1
print('vertices without weight', int((M.sum(1) < 1e-6).sum()))
M /= M.sum(1, keepdims=True)

# ---- plain head: cut under the jaw, loft a smooth egg onto the neck (no face, no ears)
hv = V[M[:, B['head']] > .9]
top_z = hv[:, 2].max()
hx = (np.percentile(hv[:, 0], 1) + np.percentile(hv[:, 0], 97)) / 2
nx = J['neck'][0]
cut = J['neck'][2] + .030 - .30 * (V[:, 0] - nx)
gone = (V[:, 2] > cut) & (M[:, B['head']] > .2)
F = F[~gone[F].any(1)]
seen = {}
for f in F:
    q = list(dict.fromkeys(f.tolist()))
    for a, b in zip(q, q[1:] + q[:1]):
        seen[(a, b)] = 1
border = {b: a for (a, b) in seen if (b, a) not in seen}
loops = []
while border:
    x = next(iter(border))
    loop = []
    while x in border:
        loop.append(x)
        x = border.pop(x)
    loops.append(loop)
loop = max(loops, key=len)
print('neck loop', len(loop), 'other loops', [len(q) for q in loops if q is not loop])
assert len(loops) == 1
LV = V[loop]
E = np.array([hx + .004, 0, top_z - .122])
R = np.array([.098, .079, .122])
c0 = LV.mean(0)
phi = np.unwrap(np.arctan2(LV[:, 1] - c0[1], LV[:, 0] - c0[0]))
sign = 1 if phi[-1] > phi[0] else -1
even = phi[0] + sign * 2 * np.pi * np.arange(len(loop)) / len(loop)
even += (phi - even).mean()
RINGS, rows, weights = 18, [loop], []
base = len(V)
newV, newM, newF = [], [], []
for k in range(1, RINGS):
    t = k / RINGS
    psi = np.radians(34 + (180 - 34) * t)
    mix = np.clip(t / .20, 0, 1)
    mix = mix * mix * (3 - 2 * mix)
    ang = phi + (even - phi) * np.clip(t / .5, 0, 1)
    egg = 1 - .20 * max(0, np.cos(psi)) ** 2
    ring = E + np.stack([R[0] * np.sin(psi) * np.cos(ang) * min(egg, 1), R[1] * np.sin(psi) * np.sin(ang) * min(egg, 1), np.full(len(loop), -R[2] * np.cos(psi))], 1)
    pts = LV * (1 - mix) + ring * mix if mix < 1 else ring
    rows.append(list(range(base + len(newV), base + len(newV) + len(loop))))
    newV.extend(pts)
    w = M[loop] * (1 - mix)
    w[:, B['head']] += mix
    newM.extend(w)
pole = base + len(newV)
newV.append(E + [0, 0, R[2]])
pw = np.zeros(len(BONES)); pw[B['head']] = 1
newM.append(pw)
for a, b in zip(rows, rows[1:]):
    for i in range(len(loop)):
        j = (i + 1) % len(loop)
        newF.append([a[i], a[j], b[j], b[i]])
for i in range(len(loop)):
    newF.append([rows[-1][i], rows[-1][(i + 1) % len(loop)], pole, pole])
V, M, F = np.vstack([V, newV]), np.vstack([M, newM]), np.vstack([F, newF])
keep = np.unique(F)
back = np.full(len(V), -1)
back[keep] = np.arange(len(keep))
V, M, F = V[keep], M[keep], back[F]
N = len(V)

# ---- neighbours, smoothing
nb = [set() for _ in range(N)]
for f in F:
    q = list(dict.fromkeys(f.tolist()))
    for a, b in zip(q, q[1:] + q[:1]):
        nb[a].add(b)
        nb[b].add(a)
K = max(map(len, nb))
NB = np.array([sorted(s) + [i] * (K - len(s)) for i, s in enumerate(nb)])
CNT = np.array([len(s) for s in nb])


def smooth(P, amount, times):
    for _ in range(times):
        mean = (P[NB].sum(1) - (K - CNT)[:, None] * P) / CNT[:, None]
        P = P + amount[:, None] * (mean - P)
    return P


def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


neck, head = J['neck'], J['head']
x, y, z = V.T
collar = ramp(z, J['neck'][2] - .03, J['neck'][2] + .01) * (1 - ramp(z, J['neck'][2] + .10, J['neck'][2] + .15))
chest_front = ramp(x, .02, .06) * ramp(z, J['spine-2'][2] + .06, J['spine-2'][2] + .12) * (1 - ramp(z, J['neck'][2] - .10, J['neck'][2] - .05)) * (np.abs(y) < .16)
hip = J['l-upper-leg'][2]
groin = ramp(-np.abs(y), -.075, -.045) * ramp(z, hip - .13, hip - .08) * (1 - ramp(z, hip + .01, hip + .07))
V = smooth(V, .6 * collar, 12)
V = smooth(V, .6 * chest_front, 26)
V = smooth(V, .6 * groin, 14)
# relax a disc around each nipple completely: only its rim stays, the skin inside follows
for sg in (-1, 1):
    zone = (V[:, 1] * sg > .04) & (V[:, 1] * sg < .15) & (V[:, 2] > J['spine-2'][2] + .05) & (V[:, 2] < J['neck'][2] - .10) & (M[:, B['chest']] > .5)
    tip = np.nonzero(zone)[0][np.argmax(V[zone, 0])]
    print('chest point', V[tip].round(3))
    disc = 1 - ramp(np.linalg.norm(V - V[tip], axis=1), .030, .055)
    V = smooth(V, .7 * disc, 500)

# hips: one full, round seat. A taut sheet across both cheeks fills the cleft and keeps their volume (like tight shorts)
hx0 = J['l-upper-leg'][0]
band = ramp(V[:, 2], hip - .17, hip - .11) * (1 - ramp(V[:, 2], hip + .08, hip + .16))
trunk = M[:, B['pelvis']] + M[:, B['thigh1_l']] + M[:, B['thigh1_r']]
behind = 1 - ramp(V[:, 0], hx0 - .045, hx0 - .010)
rear = np.nonzero((V[:, 0] < hx0) & (trunk > .5) & (np.abs(V[:, 1]) < .17) & (np.abs(V[:, 2] - hip) < .26))[0]
ys = np.linspace(-.15, .15, 61)
zs = np.linspace(hip - .20, hip + .20, 81)
outer = np.zeros((len(zs), len(ys)))                             # rear surface of the skin, seen from behind
for i, zz in enumerate(zs):
    for j, yy in enumerate(ys):
        d2 = ((V[rear, 1] - yy) ** 2 + (V[rear, 2] - zz) ** 2) / .010 ** 2
        w = np.exp(-.5 * d2) * np.exp(-(V[rear, 0] - V[rear, 0].min()) / .02) + 1e-30
        outer[i, j] = (w * V[rear, 0]).sum() / w.sum()
outer = (outer + outer[:, ::-1]) / 2
sheet = outer.copy()
for i in range(len(zs)):                                         # convex hull of every horizontal slice
    for j in range(len(ys)):
        for l in range(0, j):
            t = (ys[j] - ys[l]) / (ys[l + 1:] - ys[l])
            ok = np.arange(l + 1, len(ys)) >= j
            sheet[i, j] = min(sheet[i, j], (outer[i, l] + (outer[i, l + 1:] - outer[i, l]) * t)[ok].min())
kern = np.exp(-.5 * (np.arange(-8, 9) / 3.2) ** 2)
kern /= kern.sum()
for axis in (0, 1):
    pad = np.pad(sheet, [(8, 8) if q == axis else (0, 0) for q in (0, 1)], mode='edge')
    sheet = np.apply_along_axis(lambda r: np.convolve(r, kern, 'valid'), axis, pad)
zz_, yy_ = np.meshgrid(zs - hip, ys, indexing='ij')
sheet -= .028 * np.exp(-.5 * ((zz_ + .015) / np.where(zz_ < -.015, .095, .062)) ** 2) * np.sqrt(np.clip(1 - (yy_ / .165) ** 2, 0, 1))      # full, round seat; the small of the back stays in
print('seat depth behind the hip joint', round(float(hx0 - sheet.min()), 3))
fi, fj = (V[:, 2] - zs[0]) / (zs[1] - zs[0]), (V[:, 1] - ys[0]) / (ys[1] - ys[0])
i0, j0 = np.clip(fi.astype(int), 0, len(zs) - 2), np.clip(fj.astype(int), 0, len(ys) - 2)
ti, tj = np.clip(fi - i0, 0, 1), np.clip(fj - j0, 0, 1)
on = (sheet[i0, j0] * (1 - ti) + sheet[i0 + 1, j0] * ti) * (1 - tj) + (sheet[i0, j0 + 1] * (1 - ti) + sheet[i0 + 1, j0 + 1] * ti) * tj
seat = behind * trunk * ramp(V[:, 2], hip - .19, hip - .07) * (1 - ramp(V[:, 2], hip + .10, hip + .17)) * (1 - ramp(np.abs(V[:, 1]), .11, .15))
V[:, 0] += seat * (on - V[:, 0])
V = smooth(V, .5 * behind * band * trunk, 10)
front = ramp(V[:, 0], hx0 - .01, hx0 + .03)
V = smooth(V, .7 * front * band * trunk * (1 - ramp(np.abs(V[:, 1]), .065, .11)), 260)
# the skin between the legs belongs to the pelvis and hands over to the thighs gradually, so a deep squat cannot pull it out
core = trunk * band * (1 - ramp(np.abs(V[:, 1]), .012, .050))
legs = M[:, B['thigh1_l']] + M[:, B['thigh1_r']]
for t in ('thigh1_l', 'thigh1_r'):
    M[:, B[t]] *= 1 - core
M[:, B['pelvis']] += legs * core
M = smooth(M, .6 * trunk * band, 14)
V[:, 2] += .012 * core * (1 - ramp(V[:, 2], hip - .10, hip - .02))
V = smooth(V, .5 * trunk * band * (1 - ramp(np.abs(V[:, 1]), .05, .10)), 12)

# seat and thighs are one form: the back of each thigh runs straight up into the seat, and the upper thighs meet
legs = M[:, B['thigh1_l']] + M[:, B['thigh1_r']] + M[:, B['thigh2_l']] + M[:, B['thigh2_r']] + M[:, B['pelvis']]
wide = np.abs(V[:, 1])
zs = np.linspace(hip - .34, hip + .10, 89)
ys = np.linspace(.0, .16, 33)
rear = np.nonzero((V[:, 0] < hx0) & (legs > .5) & (V[:, 2] > hip - .38) & (V[:, 2] < hip + .14))[0]
line = np.zeros((len(zs), len(ys)))
for i, zz in enumerate(zs):
    for j, yy in enumerate(ys):
        d2 = ((wide[rear] - yy) ** 2 + (V[rear, 2] - zz) ** 2) / .012 ** 2
        w = np.exp(-.5 * d2) * np.exp(-(V[rear, 0] - V[rear, 0].min()) / .02) + 1e-30
        line[i, j] = (w * V[rear, 0]).sum() / w.sum()
taut = line.copy()
for j in range(len(ys)):                                         # vertical slices: bridge the fold under the seat
    for a in range(len(zs)):
        for b in range(a + 2, len(zs)):
            t = (zs[a:b + 1] - zs[a]) / (zs[b] - zs[a])
            taut[a:b + 1, j] = np.minimum(taut[a:b + 1, j], line[a, j] + (line[b, j] - line[a, j]) * t)
for axis in (0, 1):
    pad = np.pad(taut, [(8, 8) if q == axis else (0, 0) for q in (0, 1)], mode='edge')
    taut = np.apply_along_axis(lambda r: np.convolve(r, kern, 'valid'), axis, pad)
fi, fj = (V[:, 2] - zs[0]) / (zs[1] - zs[0]), (wide - ys[0]) / (ys[1] - ys[0])
i0, j0 = np.clip(fi.astype(int), 0, len(zs) - 2), np.clip(fj.astype(int), 0, len(ys) - 2)
ti, tj = np.clip(fi - i0, 0, 1), np.clip(fj - j0, 0, 1)
on = (taut[i0, j0] * (1 - ti) + taut[i0 + 1, j0] * ti) * (1 - tj) + (taut[i0, j0 + 1] * (1 - ti) + taut[i0 + 1, j0 + 1] * ti) * tj
fill = np.clip(legs, 0, 1) * (1 - ramp(V[:, 0], hx0 - .050, hx0 - .005)) * ramp(V[:, 2], hip - .33, hip - .24) * (1 - ramp(V[:, 2], hip - .02, hip + .05)) * (1 - ramp(wide, .12, .16))
V[:, 0] += fill * np.minimum(on - V[:, 0], 0)
# the crotch comes down to where the thighs meet, like the crotch of a pair of shorts
web = np.clip(legs, 0, 1) * (1 - ramp(wide, .025, .065)) * (1 - ramp(V[:, 2], hip - .05, hip + .02)) * np.clip((V[:, 2] - hip + .36) / .27, 0, 1)      # eased far down the thigh: skin is squeezed, never folded
V[:, 2] -= .075 * web
wide = np.abs(V[:, 1])
levels = np.linspace(hip - .44, hip - .05, 79)
side = np.sign(V[:, 1])
loose = np.array([wide[(np.abs(V[:, 2] - q) < .014) & (legs > .5) & ((web < .05) | (V[:, 2] < hip - .19))].min() for q in levels])
gap = np.where(levels > hip - .19, np.minimum(loose, .034), loose)      # up to the crotch the thighs decide, not the web between them
gap = np.convolve(np.pad(gap, 4, mode='edge'), np.ones(9) / 9, 'valid')
inner = np.interp(V[:, 2], levels, gap)
print('gap between the thighs, bottom to top', (gap[::8] * 2).round(3))
close = (1 - .75 * np.clip(web * 2, 0, 1) * ramp(V[:, 2], hip - .19, hip - .15)) * np.clip(legs, 0, 1) * ramp(V[:, 2], hip - .42, hip - .15) * (1 - ramp(wide - inner, .0, .13))
close *= 1 - ramp(V[:, 2], hip - .11, hip - .04)                 # thighs only: belly, crotch and back stay as they are
under = (np.abs(V[:, 1]) < .02) & (legs > .5) & (V[:, 2] < hip - .05)
print('crotch from', V[under].min(0).round(3), 'to', V[under].max(0).round(3), 'hip', round(float(hip), 3), round(float(hx0), 3))
V[:, 1] -= side * close * np.maximum(inner + .040, 0)            # the inner sides touch (and overlap a little, unseen)
soft = np.clip(legs, 0, 1) * ramp(V[:, 2], hip - .42, hip - .34) * (1 - ramp(V[:, 2], hip, hip + .06)) * (1 - ramp(V[:, 0], hx0 - .02, hx0 + .03))
V = smooth(V, .5 * soft, 12)
inside = np.clip(legs, 0, 1) * ramp(V[:, 2], hip - .42, hip - .34) * (1 - ramp(V[:, 2], hip - .16, hip - .10)) * (1 - ramp(np.abs(V[:, 1]), .05, .10))
V = smooth(V, .5 * inside, 15)
# front: belly runs over into the thighs as one plain surface, like shorts (no dent, no bulge)
fr = np.nonzero((V[:, 0] > hx0) & (legs > .5) & (wide < .16) & (V[:, 2] > hip - .30) & (V[:, 2] < hip + .16))[0]
zs = np.linspace(hip - .24, hip + .12, 73)
ys = np.linspace(0, .14, 29)
face = np.zeros((len(zs), len(ys)))
for i, zz in enumerate(zs):
    for j, yy in enumerate(ys):
        d2 = ((np.abs(V[fr, 1]) - yy) ** 2 + (V[fr, 2] - zz) ** 2) / .012 ** 2
        w = np.exp(-.5 * d2) * np.exp((V[fr, 0] - V[fr, 0].max()) / .02) + 1e-30
        face[i, j] = (w * V[fr, 0]).sum() / w.sum()
taut = face.copy()
for j in range(len(ys)):
    for a in range(len(zs)):
        for b in range(a + 2, len(zs)):
            t = (zs[a:b + 1] - zs[a]) / (zs[b] - zs[a])
            taut[a:b + 1, j] = np.maximum(taut[a:b + 1, j], face[a, j] + (face[b, j] - face[a, j]) * t)
pad = np.pad(taut, [(8, 8), (0, 0)], mode='edge')
taut = np.apply_along_axis(lambda r: np.convolve(r, kern, 'valid'), 0, pad)
pad = np.pad(taut, [(0, 0), (8, 8)], mode='symmetric')
taut = np.apply_along_axis(lambda r: np.convolve(r, kern, 'valid'), 1, pad)
now = np.abs(V[:, 1])
fi, fj = (V[:, 2] - zs[0]) / (zs[1] - zs[0]), now / (ys[1] - ys[0])
i0, j0 = np.clip(fi.astype(int), 0, len(zs) - 2), np.clip(fj.astype(int), 0, len(ys) - 2)
ti, tj = np.clip(fi - i0, 0, 1), np.clip(fj - j0, 0, 1)
on = (taut[i0, j0] * (1 - ti) + taut[i0 + 1, j0] * ti) * (1 - tj) + (taut[i0, j0 + 1] * (1 - ti) + taut[i0 + 1, j0 + 1] * ti) * tj
crotch = V[(now < .012) & (legs > .5), 2].min()
cover = np.clip(legs, 0, 1) * np.maximum(ramp(V[:, 0], hx0 + .005, hx0 + .035), ramp(V[:, 0], hx0 - .02, hx0 + .01) * (1 - ramp(now, .03, .06))) * ramp(V[:, 2], hip - .20, hip - .12) * (1 - ramp(V[:, 2], hip + .04, hip + .10)) * (1 - ramp(now, .09, .13))
V[:, 0] += cover * np.maximum(on - .004 - V[:, 0], 0)
print('crotch height under the hip joint', round(float(hip - crotch), 3))
V = smooth(V, .6 * cover, 25)
sacrum = trunk * (1 - ramp(V[:, 0], hx0 - .05, hx0 - .02)) * ramp(V[:, 2], hip + .0, hip + .05) * (1 - ramp(V[:, 2], hip + .17, hip + .24)) * (1 - ramp(np.abs(V[:, 1]), .03, .07))
V = smooth(V, .7 * sacrum, 120)                                  # no notch where the seat meets the back

top = np.argsort(-M, 1)[:, :6]
tw = np.take_along_axis(M, top, 1)
tw /= tw.sum(1, keepdims=True)
keys = sorted(J)
np.savez_compressed(OUT, verts=V.astype('f4'), faces=F.astype('i4'), bones=np.array(BONES), wi=top.astype('u1'), ww=tw.astype('f4'),
                    joint_names=np.array(keys), joints=np.array([J[k] for k in keys]).astype('f4'), nb=NB.astype('i4'), cnt=CNT.astype('i4'))
print('verts', N, 'faces', len(F), 'height', round(float(np.ptp(V[:, 2])), 3))
