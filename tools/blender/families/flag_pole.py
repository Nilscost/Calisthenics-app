"""Human flag progressions: clutch (torso clamp) and press (straight-arm push/pull)."""
import math

from poses import base_pose, solve


POLE = dict(kind="rod", a=[0, 0, 0], b=[0, 0, 2.5], r=0.025)


def _straight_press(p):
    """Pole grip and shoulder location keep both arms within reach as body rotates."""
    r = math.radians(p)
    u = [math.sin(r), 0.0, math.cos(r)]
    v = [math.cos(r), 0.0, -math.sin(r)]
    rx, rz = 0.36 * math.cos(r), 1.0 - 0.36 * math.sin(r)
    rr = math.hypot(rx, rz)
    h = math.sqrt(0.568 ** 2 - rr ** 2 / 4)
    cx = -rz / rr * h
    cz = 1.8 + rx / rr * h
    pelvis = [cx - 0.47 * u[0], 0.0, cz - 0.47 * u[2]]
    # Top (right) hand pulls; lower (left) hand pushes. Tiny X offset places palms at pole surface.
    common = dict(pelvis=pelvis, p1=p, p2=p, roll=-90,
                  wrist_r=[0.0, 0.0, 2.3], wrist_l=[0.0, 0.0, 1.3],
                  hand_r=[-1, 0, 0], hand_l=[-1, 0, 0],
                  palm_r=[-1, 0, 0], palm_l=[-1, 0, 0], grip_r=0.92, grip_l=0.92,
                  elbow_r=[0, -1, 0], elbow_l=[0, 1, 0],
                  ankle_r_rel=[-0.8695*u[0], 0.0, -0.8695*u[2]],
                  ankle_l_rel=[-0.8695*u[0], 0.0, -0.8695*u[2]],
                  foot_r=[-u[0], 0, -u[2]], foot_l=[-u[0], 0, -u[2]],
                  knee_r=[math.cos(r), 0, -math.sin(r)],
                  knee_l=[math.cos(r), 0, -math.sin(r)])
    return base_pose(**common)


def _legs(u, legs, clutch=False):
    # After the -90 roll, anatomical forward is -Y, not the pole plane.
    fields = {}
    for side in 'rl':
        fold = legs == 'tuck' or (legs == 'split' and side == 'r')
        if fold or legs == 'bent':
            hip = (105 if legs == 'tuck' else (74 if clutch else 25)) if fold else 0
            flex = 130 if fold and (clutch or legs == 'tuck') else 90
            def segment(angle):
                a = math.radians(angle)
                return [-math.cos(a)*u[0], -math.sin(a), -math.cos(a)*u[2]]
            thigh, shin = segment(hip), segment(hip-flex)
            rel = [.44*a+.43*b for a,b in zip(thigh,shin)]
            toe = segment(hip-flex+35)
        else:
            rel = [-.8698*x for x in u]
            thigh, toe = [0,-1,0], rel
        fields['ankle_'+side+'_rel'] = rel
        fields['knee_'+side] = thigh
        fields['foot_'+side] = toe
    return fields


def _press_pose(p, legs="straight"):
    grip_x = -.082
    r = math.radians(p)
    u = [math.sin(r), 0.0, math.cos(r)]
    rx, rz = .36*math.cos(r), 1-.36*math.sin(r)
    rr = math.hypot(rx, rz)
    offset = .18*math.cos(r) ** 2
    h = math.sqrt(.568**2 - rr**2/4 - offset**2)
    # Translate the entire arm triangle so even the vertical forearm clears the rod.
    cx, cz = grip_x-rz/rr*h, 1.8+rx/rr*h
    return base_pose(pelvis=[cx-.47*u[0],offset,cz-.47*u[2]], p1=p,p2=p,roll=-90,head_retract=.072*math.cos(r)**2,
                     wrist_r=[grip_x,0,2.3],wrist_l=[grip_x,0,1.3],
                     hand_r=[1,-.35,0],hand_l=[1,.35,0],
                     palm_r=[.35,1,0],palm_l=[.35,-1,0],grip_r=.95,grip_l=.95,
                     elbow_r=[0,-1,0],elbow_l=[0,-1,0],**_legs(u,legs))


def _clutch_pose(p, legs="straight"):
    q = math.radians(p)
    u = [math.sin(q),0,math.cos(q)]
    v = [math.cos(q),0,-math.sin(q)]
    # Wrap behind the rod. Aim the other elbow at the near edge of the waist,
    # then choose the hand height from the remaining forearm reach.
    anchor = [-.015,-.135,1.50]
    pelvis = [a+.18*b-.47*c for a,b,c in zip(anchor,v,u)]
    pole = [-.153*b-.248*c for b,c in zip(v,u)]
    pole[1] = .071
    ex,ey,ez = [a+.36*b+c for a,b,c in zip(anchor,v,pole)]
    wx, wy = .055*math.cos(q)-.06*math.sin(q), -.045
    wz = ez-math.sqrt(.27**2-(ex-wx)**2-(ey-wy)**2)
    return base_pose(pelvis=pelvis,p1=p,p2=p,roll=-90,
                     wrist_r=[.065,.025,1.32],wrist_l=[wx,wy,wz],
                     hand_r=[-1,0,-.3],hand_l=[-wx,-wy,0],
                     palm_r=[0,-1,0],palm_l=[wy,-wx,0],grip_r=.8,grip_l=.93,
                     elbow_r=[-1,1,0],elbow_l=pole,**_legs(u,legs,True))


def _hold(a, b=None, props=None, seconds=3.0, cam=24):
    b = b or a
    # A subtle breath keeps holds alive without changing contact targets.
    if b is a:
        b = dict(a)
        b["hp"] = a.get("hp", 0.0) + 0.3
    return dict(seconds=seconds, keys=[(0.0, a), (0.5, b)], cam_az=cam, cam_el=12 if cam==26 else 18, props=props or [POLE])


def flag_clutch_hang():
    return _hold(_clutch_pose(-6, "bent"), cam=48)


def flag_clutch_diagonal_split():
    return _hold(_clutch_pose(45, "split"), cam=-40)


def flag_clutch_diagonal_tuck():
    return _hold(_clutch_pose(45, "tuck"), cam=-48)


def flag_clutch_diagonal():
    return _hold(_clutch_pose(45))


def flag_clutch_horizontal_tuck():
    return _hold(_clutch_pose(90, "tuck"), cam=37)


def flag_clutch_horizontal_split():
    return _hold(_clutch_pose(90, "split"), cam=37)


def flag_clutch_bent_leg():
    return _hold(_clutch_pose(90, "bent"), cam=48)


def flag_clutch():
    return _hold(_clutch_pose(90))


def flag_support_press():
    # One hand remains on the overhead bar; the other presses a wall beside the body.
    bar = dict(kind="bar", z=2.3, half=0.65, r=0.017, x=0)
    wall = dict(kind="box", center=[0, 0.80, 1.2], size=[1.0, 0.05, 2.4])
    k = base_pose(pelvis=[-0.045, 0, 1.197], p1=0, p2=0, roll=0,
                  wrist_r=[-0.045, -0.18, 2.235], wrist_l=[-0.045, 0.748, 1.667],
                  hand_r=[0, 0, 1], hand_l=[0, 0, 1],
                  palm_r=[1, 0, 0], palm_l=[0, 1, 0], grip_r=0.9, grip_l=0.15,
                  elbow_r=[0, -1, 0], elbow_l=[0, 0, 1],
                  ankle_r_rel=[0, 0, -0.869], ankle_l_rel=[0, 0, -0.869],
                  foot_r=[1, 0, 0], foot_l=[1, 0, 0])
    return _hold(k, props=[bar, wall], cam=66)


def flag_press_hang():
    return _hold(_press_pose(0))


def flag_kick_press():
    def kick_pose(p):
        # Keep the vertical press's out-of-plane shoulder offset, but seat
        # the wrists on the near side of the pole for the kick grip.
        k = _press_pose(p)
        for name in ('pelvis', 'wrist_l', 'wrist_r'):
            k[name][0] += .053
            k[name][2] -= .38
        for side in 'lr':
            k['elbow_'+side] = [0, 1, 0]
            k['foot_'+side] = [0, -1, 0]  # anatomical forward with roll -90
        joints = solve(k, {})
        for side in 'lr':
            del k['ankle_'+side+'_rel']
            k['ankle_'+side] = joints['ankle_'+side]
        return k

    # Slow angular progression near vertical where the fixed-grip triangle
    # moves fastest. Reverse immediately at the top, with no hold.
    keys = []
    for i in range(59):
        u = min(i, 58-i) / 29
        p = 180 * (u - .4 * math.sin(math.tau*u) / math.tau)
        keys.append((i/77, kick_pose(p)))
    landing = kick_pose(0)
    landing['pelvis'][0] += .061
    landing['pelvis'][2] -= .014
    keys.extend([(59/77, landing), (70/77, kick_pose(0))])
    return dict(seconds=3.2, keys=keys, interpolation="continuous", cam_az=46, cam_el=12, props=[POLE])


def flag_vertical_chamber_press():
    return _hold(_press_pose(180, "tuck"), cam=37)


def flag_vertical_press():
    return _hold(_press_pose(180))


def flag_split_press():
    return _hold(_press_pose(90, "split"), cam=37)


def flag_bent_leg_press():
    return _hold(_press_pose(90, "bent"), cam=48)


def flag_press():
    return _hold(_straight_press(90),cam=26)


EXERCISES = {
    "flag-clutch-hang": flag_clutch_hang,
    "flag-clutch-diagonal-split": flag_clutch_diagonal_split,
    "flag-clutch-diagonal-tuck": flag_clutch_diagonal_tuck,
    "flag-clutch-diagonal": flag_clutch_diagonal,
    "flag-clutch-horizontal-tuck": flag_clutch_horizontal_tuck,
    "flag-clutch-horizontal-split": flag_clutch_horizontal_split,
    "flag-clutch-bent-leg": flag_clutch_bent_leg,
    "flag-clutch": flag_clutch,
    "flag-support-press": flag_support_press,
    "flag-press-hang": flag_press_hang,
    "flag-kick-press": flag_kick_press,
    "flag-vertical-chamber-press": flag_vertical_chamber_press,
    "flag-vertical-press": flag_vertical_press,
    "flag-split-press": flag_split_press,
    "flag-bent-leg-press": flag_bent_leg_press,
    "flag-press": flag_press,
}
