"""What each hand holds in a frame: bars, rods, rings and, in the clips listed here, a part of the own body.

Pure Python + numpy. `held(data, frame)` returns {'l': [grip, ...], 'r': [...]}; a grip is a dict with
  key     stable name, so a hold can fade in and out over time
  at      function(point) -> (nearest point on the centre line, unit axis there)
  r       radius of the thing held
  limb    (joint a, joint b) for body holds, else None
"""
import numpy as np

# hand side -> limbs it may hold ('same'/'other' leg or arm). Other clips only pass or rest near the body.
BODY = {
    'stretch-quad-standing': ('shin',), 'stretch-quad-couch': ('shin',),
    'squat-shrimp': ('shin',), 'squat-shrimp-intermediate': ('shin',), 'squat-shrimp-advanced': ('shin',),
    'squat-shrimp-two-hand': ('shin',), 'squat-shrimp-deficit': ('shin',),
    'stretch-knee-to-chest': ('shin',), 'stretch-figure-four': ('thigh',),
    'pilates-rolling-like-a-ball': ('shin',), 'pilates-double-leg-stretch': ('shin',),
    'pilates-scissors': ('shin', 'thigh'), 'pilates-open-leg-rocker': ('shin',), 'pilates-seal': ('shin',),
    'rolling-squat': ('shin',), 'jump-tuck-catch': ('shin',),
    'pullup-one-arm-assisted': ('fore',), 'stretch-overhead-arm-pull': ('fore',), 'stretch-sleeper': ('fore',),
}
RADIUS = {'shin': (.054, .036), 'thigh': (.078, .058), 'fore': (.044, .029)}
JOINTS = {'shin': ('knee', 'ankle'), 'thigh': ('hip', 'knee'), 'fore': ('elbow', 'wrist')}


def _line(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    length = np.linalg.norm(b - a)
    d = (b - a) / max(length, 1e-9)

    def at(p):
        return a + d * min(length, max(0., float(np.dot(p - a, d)))), d
    return at


def held(data, frame):
    out = {'l': [], 'r': []}
    g = {k: np.asarray(v, float) for k, v in frame.items() if isinstance(v, (list, tuple)) and len(v) == 3}
    for i, p in enumerate(data['props']):
        if p['kind'] == 'bar':
            line = _line([p.get('x', 0), -p['half'], p['z']], [p.get('x', 0), p['half'], p['z']])
            for s in 'lr':
                out[s].append(dict(key=f'bar{i}', at=line, r=p['r'], limb=None))
        elif p['kind'] == 'rod' and p['r'] >= .012 and not isinstance(p['a'], dict) and not isinstance(p['b'], dict):
            for s in 'lr':
                out[s].append(dict(key=f'rod{i}', at=_line(p['a'], p['b']), r=p['r'], limb=None))
        elif p['kind'] == 'ring':
            from ring_geometry import ring_frame
            centre, normal, _, _ = (np.asarray(v, float) for v in ring_frame(frame, p))

            def at(q, centre=centre, normal=normal, radius=p['radius']):
                v = q - centre
                v = v - normal * np.dot(v, normal)
                v = v / max(np.linalg.norm(v), 1e-9)
                return centre + v * radius, np.cross(normal, v)
            out[p['joint'][-1]].append(dict(key=f'ring{i}', at=at, r=p['tube'], limb=None))
    if data['id'] == 'kettlebell-one-arm-row':
        # Mirror Props._place_weight: only the horizontal crossbar is grasped.
        kb = next(p for p in data['props'] if p['kind'] == 'weight')
        c = .55 * g['wrist_r'] + .45 * g['hand_r'] + kb['off'] - [0, 0, .02]
        out['r'].append(dict(key='kb', at=_line(c - [0, .06, 0], c + [0, .06, 0]), r=.014, limb=None))
    if data['id'] in ('warmup-shoulder-band', 'warmup-shoulder-towel', 'pallof-press', 'pallof-hold', 'row-band'):
        # Only transverse handles (both ends moving), never the tension strands.
        for i, p in enumerate(data['props']):
            if p['kind'] != 'rod' or not isinstance(p['a'], dict):
                continue
            a, b = (g[v['joint']] + v['off'] for v in (p['a'], p['b']))
            for side in {v['joint'][-1] for v in (p['a'], p['b'])}:
                out[side].append(dict(key=f'handle{i}', at=_line(a, b), r=p['r'], limb=None))
    if data['id'] in ('external-rotation-band', 'external-rotation-band-90', 'face-pull', 'band-pull-apart'):
        # A flexible end folds across the palm even when tension is along the forearm.
        for side in 'lr':
            c = g.get('grip_offset_' + side)
            if c is not None:
                axis = np.cross(g['hand_' + side] - g['wrist_' + side], g['palmn_' + side])
                half = .045 * axis / np.linalg.norm(axis)
                out[side].append(dict(key='band', at=_line(c - half, c + half), r=.008, limb=None))
    for limb in BODY.get(data['id'], ()):
        for s in 'lr':
            for t in 'lr':
                if limb == 'fore' and t == s:
                    continue
                a, b = (f'{j}_{t}' for j in JOINTS[limb])
                out[s].append(dict(key=f'{limb}_{t}', at=_line(g[a], g[b]), r=RADIUS[limb], limb=(a, b)))
    return out
