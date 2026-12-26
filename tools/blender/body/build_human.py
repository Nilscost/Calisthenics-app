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
face = M[:, B['head']] * ramp(x, head[0] + .01, head[0] + .06) * ramp(z, head[2] - .045, head[2] - .01)
ears = M[:, B['head']] * ramp(np.abs(y), .062, .074)
chest_front = ramp(x, .02, .06) * ramp(z, J['spine-2'][2] + .06, J['spine-2'][2] + .12) * (1 - ramp(z, J['neck'][2] - .10, J['neck'][2] - .05)) * (np.abs(y) < .16)
hip = J['l-upper-leg'][2]
groin = ramp(-np.abs(y), -.075, -.045) * ramp(z, hip - .13, hip - .08) * (1 - ramp(z, hip + .01, hip + .07))
V = smooth(V, .6 * face, 14)
V = smooth(V, .5 * ears, 6)
V = smooth(V, .6 * chest_front, 26)
V = smooth(V, .6 * groin, 14)
# relax a disc around each nipple completely: only its rim stays, the skin inside follows
for sg in (-1, 1):
    zone = (V[:, 1] * sg > .04) & (V[:, 1] * sg < .15) & (V[:, 2] > J['spine-2'][2] + .05) & (V[:, 2] < J['neck'][2] - .10) & (M[:, B['chest']] > .5)
    tip = np.nonzero(zone)[0][np.argmax(V[zone, 0])]
    print('chest point', V[tip].round(3))
    disc = 1 - ramp(np.linalg.norm(V - V[tip], axis=1), .030, .055)
    V = smooth(V, .7 * disc, 500)

top = np.argsort(-M, 1)[:, :6]
tw = np.take_along_axis(M, top, 1)
tw /= tw.sum(1, keepdims=True)
keys = sorted(J)
np.savez_compressed(OUT, verts=V.astype('f4'), faces=F.astype('i4'), bones=np.array(BONES), wi=top.astype('u1'), ww=tw.astype('f4'),
                    joint_names=np.array(keys), joints=np.array([J[k] for k in keys]).astype('f4'), nb=NB.astype('i4'), cnt=CNT.astype('i4'))
print('verts', N, 'faces', len(F), 'height', round(float(np.ptp(V[:, 2])), 3))
