"""Core exercises: planks, side planks, dead bug, hollow body, leg raises, L-sits, carry, pallof.

Lying face up (dead bug, hollow, leg raises, V-up): p1 = p2 = -90 (or -40 for the V). Face down (planks): p ~ +80.
Side-lying (side plank, Copenhagen): p1 = p2 = 90, roll = -90 (right side up, supported on the left forearm).
Structure follows families/squat_lowerlegs.py; the plank numbers follow families/push_shoulders.py (_line)."""
import math

from poses import base_pose, both, rep, pt

L_SH = 0.47  # pelvis centre to shoulder along the trunk (lumbar 0.24 + thorax 0.26 - 0.03)


def _c(deg):
    return math.cos(math.radians(deg))


def _s(deg):
    return math.sin(math.radians(deg))


# --- planks (face down, hands or forearms on the floor) ---------------------------------------
def _forearm_plank(bump):
    # Roll onto the toe cap, accounting for the offset of the rendered sole.
    az = .026 + .165 * .8 + .045 * .6
    a = math.asin((.344 - az) / 1.3698)
    sx = 1.3698 * math.cos(a)
    return base_pose(pelvis=[.8998 * math.cos(a), 0, az + .8998 * math.sin(a) + bump],
                     p1=90 - math.degrees(a), p2=90 - math.degrees(a), hp=0,
                     **both(ankle=[0, .09, az], knee=[0, 0, -1], foot=[.6, 0, -.8],
                            wrist=[sx + .270, .18, .036], elbow=[-1, 0, -1],
                            hand=[1, 0, 0], palm=[0, 0, -1]))


def plank():
    return dict(seconds=3, keys=[(0, _forearm_plank(0)), (.5, _forearm_plank(-.003))],
                cam_az=22, cam_el=10, props=[])


def _side_forearm_base(pz, top_ankle, bottom_ankle=(-0.867, 0.0, 0.08)):
    """Lying on the left side (roll -90), left forearm on the floor; right side up."""
    return base_pose(pelvis=[0.0, 0.0, pz], p1=90, p2=90, roll=-90, hp=0,
                     wrist_l=[0.22, 0.24, 0.035], elbow_l=[-1.0, 0.0, -0.5], hand_l=[0, 1, 0],
                     palm_l=[0, 0, -1], grip_l=0.0,
                     ankle_l=list(bottom_ankle), foot_l=[0, 1, 0], knee_l=[0, 0, 1],
                     wrist_r_rel=[-0.20, 0.0, 0.40], elbow_r=[0.0, 0.0, 1.0], hand_r=[-1, 0, 0],
                     palm_r=[0, 0, 1], grip_r=0.0,
                     ankle_r=list(top_ankle), foot_r=[0, 1, 0], knee_r=[0, 0, 1])


def side_plank_leg_raise():
    # Tilt the entire support line: the lower shoulder is over the elbow,
    # the outer edge of the lower foot bears the other end.
    a = 16
    z = .345+.18*_c(a)-.47*_s(a)
    sx = .47*_c(a)+.18*_s(a)
    def key(lift):
        b = a-lift
        return base_pose(pelvis=[0,0,z],p1=90-a,p2=90-a,roll=-90,
                         wrist_l=[sx,-.27,.04],elbow_l=[0,0,-1],
                         palm_l=[0,0,-1], hand_l=[0,-1,0], grip_l=0,
                         wrist_r_rel=[-.568*_s(a),0,.568*_c(a)],
                         hand_r=[-_s(a),0,_c(a)],palm_r=[0,-1,0],grip_r=0,
                         ankle_l_rel=[-.869*_c(a),0,-.869*_s(a)],
                         ankle_r_rel=[-.869*_c(b),0,-.869*_s(b)],
                         foot_l=[0,-1,0],foot_r=[0,-1,0],
                         knee_l=[0,-1,0],knee_r=[0,-1,0])
    keys = [(i/84,key(13-13*_c(360*i/84))) for i in range(84)]
    return dict(seconds=3.5,keys=keys,cam_az=18,cam_el=10,props=[])


def _copenhagen(short):
    # Lower shoulder .345 above floor, upper hip .615. The support ends
    # before the free leg; the short lever folds its shin behind the seat.
    x = -.47 if short else -.90
    seat = .565 if short else .55
    bench = dict(kind='box', center=[x, 0, seat/2], size=[.245, .36, seat])

    def hold(breath):
        return base_pose(pelvis=[0, 0, .525], p1=90, p2=90, roll=-90, hp=breath,
                         wrist_l=[.47, -.27, .04], elbow_l=[0, 0, -1],
                         hand_l=[0, -1, 0], palm_l=[0, 0, -1], grip_l=0,
                         wrist_r_rel=[-.46, -.035, -.05+breath*.005],
                         elbow_r=[0, 0, 1], hand_r=[-1, 0, 0], grip_r=0,
                         ankle_r=[x, .43 if short else 0, .615],
                         knee_r=[-1, 0, 0] if short else [0, -1, 0], foot_r=[0, -1, 0] if not short else [0, 1, 0],
                         ankle_l=[-.26, -.23, .20], knee_l=[0, -1, -.4], foot_l=[0, -.6, -.3])
    return dict(seconds=3., keys=rep(hold(0), hold(2)), cam_az=22, cam_el=14, props=[bench])


def copenhagen_side_plank_short():
    return _copenhagen(True)


def copenhagen_side_plank():
    return _copenhagen(False)


def _high_plank(bump=0.0, tap=False):
    # Straight arms under the shoulders (shoulder height ~0.60), feet a little wider than hip width.
    a, ax = 22.5, -1.245
    p0 = [ax + 0.898 * _c(a), 0.0, 0.08 + 0.898 * _s(a) + bump]
    sx = p0[0] + L_SH * _c(a)
    sz = p0[2] + L_SH * _s(a)
    right = [0.02, 0.12, 0.58] if tap else [sx, -0.18, 0.035]
    return base_pose(pelvis=p0[:2] + [p0[2] + bump] if False else [p0[0], 0.0, p0[2]], p1=90 - a, p2=90 - a, hp=-8,
                     wrist_l=[sx, 0.18, 0.035], wrist_r=right,
                     elbow_l=[-0.6, 0.7, 1.0], elbow_r=[-0.6, -0.7, 1.0],
                     hand_l=[1, 0, 0], hand_r=[1, 0, 0], palm_l=[0, 0, -1], palm_r=[0, 0, -1],
                     grip_l=0.0, grip_r=0.0, knee_l=[0, 0, -1], knee_r=[0, 0, -1],
                     ankle_l=[ax, 0.14, 0.08], ankle_r=[ax, -0.14, 0.08],
                     foot_l=[0.95, 0, -0.3], foot_r=[0.95, 0, -0.3])


# --- lying face up -----------------------------------------------------------------------------
def _lie(p1=-90, p2=-90, pz=0.11, hp=0, **over):
    k = dict(p1=p1, p2=p2, hp=hp, hand_l=[-1, 0, 0], hand_r=[-1, 0, 0])
    k.update(over)
    return base_pose(pelvis=[0.0, 0.0, pz], **k)


ARMS_UP = dict(wrist_l_rel=[0.0, 0.03, 0.56], wrist_r_rel=[0.0, -0.03, 0.56])
ARMS_BY_EARS = dict(wrist_l_rel=[-0.55, 0.12, -0.07], wrist_r_rel=[-0.55, -0.12, 0.0])


def dead_bug():
    from families.core_floor import alternating_bug
    return alternating_bug(True)


def _hollow(kind):
    rocking = kind == 'rock'
    def key(t):
        # Rotate shoulders and legs in opposition about the lower back.
        a = (7 if rocking else .65)*_c(360*t)
        leg = (11 if rocking else 5)-a
        fields = both(wrist_rel=[-.569*_c(8+a),0,.569*_s(8+a)],
                      hand=[-_c(8+a),0,_s(8+a)], palm=[0,-1,0],
                      grip=0, elbow=[0,.5,1], knee=[0,0,1],
                      ankle_rel=[.8698*_c(leg),0,.8698*_s(leg)],
                      foot=[_c(leg),0,_s(leg)])
        for side in ('lr' if kind == 'tuck' else 'l' if kind == 'one' else ''):
            fields['ankle_'+side+'_rel'] = [.43,0,.44]
            fields['foot_'+side] = [.7,0,.7]
        return _lie(p1=-90+a,p2=-74+a,pz=.108+max(0,-.24*_s(a)),hp=10,**fields)
    return dict(seconds=3 if not rocking else 2.6,keys=[(i/72,key(i/72)) for i in range(72)],
                cam_az=17,cam_el=9,props=[])


def hollow_hold():
    return _hollow('long')


def hollow_tuck():
    return _hollow('tuck')


def hollow_one_leg():
    return _hollow('one')


def hollow_rocks():
    return _hollow('rock')


def leg_raise_lying():
    from families.core_supine import _controlled, _floor_arms, _sagittal
    return _controlled(lambda q: _lie(**_floor_arms(), **_sagittal(2+88*q, 1)))


def v_up():
    from families.core_supine import _vup
    return _vup('straight')


# --- L-sits: hands on the floor beside the hips, arms straight ---


def _floor_sit(pitch, left, right):
    # Depress the shoulder girdle without moving the planted palms. A
    # small change in depression supplies breathing without elbow flexion.
    sx = .44*_s(pitch)
    wx = .055
    z = .035+math.sqrt(.569**2-(wx-sx)**2-.03**2)-.44*_c(pitch)
    def key(breath):
        fields = both(wrist=[wx,.21,.035], elbow=[-1,.2,0], hand=[1,0,0],
                      palm=[0,0,-1], grip=0, shoulder_offset=[0,0,-.03+breath],
                      knee=[0,0,1], foot=[1,0,0])
        for s, mode, sign in [('l',left,1), ('r',right,-1)]:
            if mode == 'heel':
                dz = z-.03*_c(pitch)-.065
                fields['ankle_'+s] = [math.sqrt(.8698**2-dz**2)-.03*_s(pitch),sign*.09,.065]
                fields['foot_'+s] = [.3,0,.954]
            elif mode == 'tuck':
                fields['ankle_'+s+'_rel'] = [.33,0,.035]
            elif mode == 'open':
                fields['ankle_'+s+'_rel'] = [.80,0,-.025]
                fields['foot_'+s] = [.9,0,.4]
            else:
                fields['ankle_'+s+'_rel'] = [.8699*_c(mode),0,.8699*_s(mode)]
                fields['foot_'+s] = [_c(mode),0,_s(mode)]
        return base_pose(pelvis=[0,0,z-breath],p1=pitch,p2=pitch,**fields)
    return dict(seconds=3,keys=rep(key(0),key(.004)),cam_az=18,cam_el=7,props=[])


def l_sit_foot_supported():
    return _floor_sit(7,'heel','heel')


def l_sit_one_foot():
    return _floor_sit(7,'heel',5)


def l_sit_tuck():
    return _floor_sit(6,'tuck','tuck')


def l_sit_floor():
    return _floor_sit(0,0,0)


def l_sit_advanced_tuck():
    # With floor support the lower leg must slope forward to clear the floor.
    return _floor_sit(3,'open','open')


def l_sit_one_leg():
    return _floor_sit(3,'tuck',2)


def v_sit_floor():
    return _floor_sit(-11,43,43)


# --- carry and pallof (standing, band at chest height on the right side) -----------------------
def suitcase_carry():
    kb = [dict(kind='weight', type='kettlebell', joint='wrist_r', off=[0,0,0])]
    def step(shift, left=0, right=0):
        return base_pose(pelvis=[.02,shift,.966],p1=0,p2=0,
                         wrist_r_rel=[0,-.13,-.554],hand_r=[0,0,-1],grip_r=.9,
                         ankle_l=[.10*left,.078,.08+.15*left],
                         ankle_r=[.10*right,-.078,.08+.15*right],
                         foot_l=[1,0,0],foot_r=[1,0,0])
    keys = [(0,step(.016)),(.11,step(-.048)),(.25,step(-.048,left=1)),
            (.39,step(-.048)),(.5,step(.016)),(.61,step(.105)),
            (.75,step(.105,right=1)),(.89,step(.105))]
    return dict(seconds=2.4,keys=keys,cam_az=39,cam_el=9,props=kb)


def _pallof_props():
    # Continue through the near fist to the far fist, even as the press changes the angle.
    right = pt('wrist_r', (.076, 0, -.027))
    left = pt('wrist_l', (.076, .04, -.027))
    return [dict(kind='box', center=[.44, -1.13, .77], size=[.055, .06, 1.54]),
            dict(kind='rod', a=[.44, -1.1, 1.223], b=right, r=.010),
            dict(kind='rod', a=right, b=left, r=.010)]


def _pallof(hx, bump=0.0, sway=0.0):
    # R7.2-T09 (F11): side-on to the anchor (it is on the figure's right, so the band pulls sideways), wide stance, both hands held together at
    # chest height on the midline. hx = how far in front of the chest the hands are: 0.20 = at the sternum, 0.53 = arms straight.
    # The band runs from the hands straight to the side, so the press (forward) is at a right angle to it.
    out = hx > 0.4
    return base_pose(pelvis=[0.0, 0.0, 0.955 + bump], hp=0,
                     wrist_l=[hx, 0.045 + sway, 1.25], wrist_r=[hx, -0.045 + sway, 1.25], hand_l=[1, 0, 0], hand_r=[1, 0, 0],
                     palm_l=[0, 0, -1], palm_r=[0, 0, -1], grip_l=1., grip_r=1.,
                     elbow_l=[0, 0.7, -1] if not out else [0, 0.2, -1], elbow_r=[0, -0.7, -1] if not out else [0, -0.2, -1],
                     ankle_l=[0.0, 0.20, 0.08], ankle_r=[0.0, -0.20, 0.08])


def pallof_hold():
    start, out = _pallof(.2), _pallof(.534)
    return dict(seconds=5,keys=[(0,start),(.16,out),(.5,_pallof(.534,-.003,-.006)),
                                (.83,out),(.99,start)],cam_az=54,cam_el=14,
                props=_pallof_props())


def pallof_press():
    # Start with the hands at the sternum, press straight forward (away from the chest, at a right angle to the band) until the arms are straight, pause, return.
    a = _pallof(0.20)
    b = _pallof(0.53)
    return dict(seconds=3.5, keys=rep(a, b, hold_top=0.12, down_end=0.46, hold_bottom=0.14), cam_az=58, cam_el=10, props=_pallof_props())


EXERCISES = {
    "plank": plank,
    "dead-bug": dead_bug,
    "hollow-tuck": hollow_tuck,
    "hollow-one-leg": hollow_one_leg,
    "hollow-rocks": hollow_rocks,
    "hollow-hold": hollow_hold,
    "l-sit-foot-supported": l_sit_foot_supported,
    "l-sit-one-foot": l_sit_one_foot,
    "l-sit-tuck": l_sit_tuck,
    "l-sit-advanced-tuck": l_sit_advanced_tuck,
    "l-sit-one-leg": l_sit_one_leg,
    "l-sit-floor": l_sit_floor,
    "v-sit-floor": v_sit_floor,
    "leg-raise-lying": leg_raise_lying,
    "v-up": v_up,
    "side-plank-leg-raise": side_plank_leg_raise,
    "copenhagen-side-plank-short": copenhagen_side_plank_short,
    "copenhagen-side-plank": copenhagen_side_plank,
    "kettlebell-suitcase-carry": suitcase_carry,
    "pallof-hold": pallof_hold,
    "pallof-press": pallof_press,
}