"""Supine, seated, rotational and side-supported core exercises."""
import math

from poses import base_pose, dense


def _lie(pz=.11, p1=-90, p2=-90, hp=0, **fields):
    f=dict(hand_l=[-1,0,0],hand_r=[-1,0,0]); f.update(fields)
    return base_pose(pelvis=[0, 0, pz], p1=p1, p2=p2, hp=hp, **f)


def _rep(a, b, end=.94):
    return [(0,a),(.12,a),(.50,b),(.62,b),(end,a),(.98,a)]


def _series(fn, t0, t1, n=18):
    return [(t0+(t1-t0)*i/n, fn(i/n)) for i in range(1,n+1)]


def _floor_arms():
    # Arms relaxed beside the ribs, clear of the head and body.
    return dict(wrist_l=[-.05,.20,.035],wrist_r=[-.05,-.20,.035],
                elbow_l=[0,1,0],elbow_r=[0,-1,0],hand_l=[1,0,0],hand_r=[1,0,0],
                palm_l=[0,0,-1],palm_r=[0,0,-1],grip_l=0,grip_r=0)


def _overhead_arms():
    return dict(wrist_l_rel=[-.55,.12,-.075],wrist_r_rel=[-.55,-.12,-.075],
                elbow_l=[-1,.2,0],elbow_r=[-1,-.2,0],
                palm_l=[0,0,-1],palm_r=[0,0,-1],grip_l=0,grip_r=0)


def _legs(rel_l, rel_r=None, knee_l=(0,1,0), knee_r=(0,1,0), feet=(1,0,0)):
    if rel_r is None: rel_r=rel_l
    return dict(ankle_l_rel=list(rel_l),ankle_r_rel=list(rel_r),
                knee_l=list(knee_l),knee_r=list(knee_r),foot_l=list(feet),foot_r=list(feet))


def _sagittal(thigh, bend):
    # Angles from horizontal; construct the shin instead of allowing IK
    # to shorten the leg or rotate a knee out to the side mid-repetition.
    a, b = math.radians(thigh), math.radians(thigh-bend)
    pole = (-math.sin((a+b)/2), 0, math.cos((a+b)/2))
    ankle = (.44*math.cos(a)+.43*math.cos(b), 0, .44*math.sin(a)+.43*math.sin(b))
    foot = (math.cos(b+.95), 0, math.sin(b+.95))
    return _legs(ankle, knee_l=pole, knee_r=pole, feet=foot)


def _controlled(pose, seconds=3.6, az=23):
    phases = [(0, dict(q=0)), (.06, dict(q=0)), (.43, dict(q=1)),
              (.55, dict(q=1)), (.98, dict(q=0))]
    return dict(seconds=seconds, keys=dense(pose, phases, 96), cam_az=az, cam_el=15, props=[])


def lying_knee_tuck():
    def pose(q):
        return _lie(**_floor_arms(), **_sagittal(3+117*q, 2+113*q))
    return _controlled(pose)


def lying_bent_knee_raise():
    return _controlled(lambda q: _lie(**_floor_arms(), **_sagittal(45+45*q, 90)))


def seated_knee_raise():
    def pose(q):
        arms = _floor_arms()
        arms.update(wrist_l=[-.13, .25, .035], wrist_r=[-.13, -.25, .035],
                    elbow_l=[-1, .2, 0], elbow_r=[-1, -.2, 0])
        return base_pose(pelvis=[0, 0, .12], p1=-15, p2=-12, hp=8,
                         **arms, **_sagittal(5+87*q, 2+111*q))
    return _controlled(pose, 3.4)


def frog_raise():
    return _controlled(lambda q: _lie(**_floor_arms(), **_sagittal(45+45*q, 90-89*q)))


def reverse_crunch():
    def pose(q):
        return _lie(.11+.085*q, -90-20*q, -90, 0,
                    **_floor_arms(), **_sagittal(90+24*q, 90))
    return _controlled(pose, 3.4)


def _vup(style):
    def pose(q):
        pitch = -90+55*q
        if style == 'tuck':
            legs = _sagittal(2+96*q, 2+102*q)
        else:
            spread = .49*q if style == 'straddle' else 0.
            radius = math.sqrt(.86995**2-spread**2)
            a = math.radians(1+53*q)
            x, z = radius*math.cos(a), radius*math.sin(a)
            legs = _legs((x, spread, z), (x, -spread, z), (-1, 0, 1), (-1, 0, 1),
                         feet=(math.cos(a+.5), 0, math.sin(a+.5)))
        # Hands sweep above the face then down outside the tucked knees
        # or between the straddled thighs, without folding at the elbows.
        finish = {'tuck': -8, 'straight': 23, 'straddle': 3}[style]
        angle = math.radians(186+(finish-186)*q)
        y = .055+({'tuck': .04, 'straight': -.10, 'straddle': -.16}[style])*q
        radius = math.sqrt(.5699**2-y*y)
        x, z = radius*math.cos(angle), radius*math.sin(angle)
        return _lie(.11+.02*q, pitch, pitch, 0, **legs,
                    wrist_l_rel=[x, y, z], wrist_r_rel=[x, -y, z],
                    elbow_l=[0, 1, 0], elbow_r=[0, -1, 0],
                    hand_l=[x, 0, z], hand_r=[x, 0, z], grip_l=0, grip_r=0)
    clip = _controlled(pose, 3.8)
    if style == 'straddle':
        clip.update(cam_az=50, cam_el=31)
    return clip


def v_up_tuck():
    return _vup('tuck')


def v_up_straddle():
    return _vup('straddle')


def _floor_wiper(bent, side):
    # The pelvis rolls under stationary shoulders. Keep shins parallel to X.
    angle = math.radians(52 * side)
    c, s = math.cos(angle), math.sin(angle)
    h = .44 if bent else .869
    k = _lie(.147, -97, -92, roll=52*side, thoracic_twist=-52*side,
             wrist_l=[-.48,.74,.035], wrist_r=[-.48,-.74,.035],
             elbow_l=[-1,0,0], elbow_r=[-1,0,0],
             hand_l=[0,1,0], hand_r=[0,-1,0])
    for name, sign in [('l',1), ('r',-1)]:
        dy = -.036*sign
        del k['ankle_'+name]
        k['ankle_'+name+'_rel'] = [.43 if bent else 0, h*s+dy*c, h*c-dy*s]
        k['knee_'+name] = [-1,s,c]
        k['foot_'+name] = [1,0,0] if bent else [0,s,c]
    return k


def _wiper(bent):
    keys = [(j/144, _floor_wiper(bent, math.sin(math.tau*j/144))) for j in range(144)]
    return dict(seconds=6, keys=keys, cam_az=58, cam_el=24, props=[])


def windshield_wiper_bent_knee(): return _wiper(True)
def windshield_wiper_floor(): return _wiper(False)


def curl_up_mcgill():
    def pose(lift, switch):
        return _lie(.11, -90, -90+6*lift, 0,
                    wrist_l=[-.14,.145,.035], wrist_r=[-.14,-.145,.035],
                    elbow_l=[0,1,0], elbow_r=[0,-1,0],
                    hand_l=[1,-1,0], hand_r=[1,1,0],
                    palm_l=[0,0,1], palm_r=[0,0,1],
                    ankle_l=[.44+.458*switch,.09,.08], ankle_r=[.898-.458*switch,-.09,.08],
                    knee_l=[0,0,1], knee_r=[0,0,1])
    keys = [(t/16, pose(l,s)) for t,l,s in [(0,0,0),(.7,1,0),(6,1,0),(6.7,0,0),
            (8,0,1),(8.7,1,1),(14,1,1),(14.7,0,1)]]
    return dict(seconds=16, keys=keys, cam_az=18, cam_el=13, props=[])


def _temples(k):
    from poses import solve
    j = solve(k,{})
    for side, sign in [('l',1), ('r',-1)]:
        axis = j['chest_left']
        k['wrist_'+side] = [x+.125*sign*y-.045*z for x,y,z in zip(j['head'],axis,j['chest_up'])]
        k['elbow_'+side] = [sign*x+.42*z for x,z in zip(axis,j['chest_up'])]
        k['hand_'+side] = j['chest_up']
        k['palm_'+side] = [-sign*x for x in axis]
    return k


def crunch():
    def pose(q):
        return _temples(_lie(.11,-90,-90+29*q,4*q,
                         ankle_l=[.46,.1,.08], ankle_r=[.46,-.1,.08],
                         knee_l=[0,0,1], knee_r=[0,0,1]))
    return _controlled(pose)


def bicycle_crunch():
    def pose(q):
        k = _lie(.115,-90,-78+16*abs(q),4,thoracic_twist=26*q)
        for side, sign in [('l',1), ('r',-1)]:
            a = math.radians(90 + 24*max(0,sign*q) - 76*max(0,-sign*q))
            b = a - math.radians(90 - 88*max(0,-sign*q))
            del k['ankle_'+side]
            k['ankle_'+side+'_rel'] = [.44*math.cos(a)+.43*math.cos(b),0,
                                        .44*math.sin(a)+.43*math.sin(b)]
            k['knee_'+side] = [-math.sin(b),0,math.cos(b)]
        return _temples(k)
    events = [(t,dict(q=q)) for t,q in [(0,0),(.05,0),(.23,-1),(.28,-1),(.46,0),
                                         (.55,0),(.73,1),(.78,1),(.96,0)]]
    return dict(seconds=5, keys=dense(pose,events,120), cam_az=41, cam_el=32, props=[])


def sit_up():
    def pose(q):
        return _lie(.11+.015*q,-90+82*q,-90+90*q+12*math.sin(math.pi*q),
                    ankle_l=[.46,.10,.08], ankle_r=[.46,-.10,.08],
                    knee_l=[0,0,1], knee_r=[0,0,1],
                    wrist_l_rel=[.46,.06,-.055], wrist_r_rel=[.46,-.06,-.055],
                    elbow_l=[0,1,1], elbow_r=[0,-1,1],hand_l=[1,0,0],hand_r=[1,0,0])
    return _controlled(pose,4)


def rower_situp():
    # Deliberately keep the glutes low: this is a seated rower tuck, not a
    # sit-up with the pelvis lifted into the air. The knees tuck as the trunk
    # rises and both arms reach toward the shins, then the body returns supine.
    def pose(q):
        ease = .5 - .5 * math.cos(math.pi * q)
        p1 = -90 + 60 * ease
        p2 = -90 + 78 * ease
        radius = math.sqrt(.105**2*math.sin(math.radians(p1))**2 + .11**2*math.cos(math.radians(p1))**2)
        pz = radius - .03*math.cos(math.radians(p1)) + .003
        ankle = (.62 * (1-ease) + .22 * ease, 0, .05 * (1-ease) + .36 * ease)
        wr_x = -.55 * (1-ease) + .55 * ease
        wr_y = .12 * (1-ease) + .10 * ease
        wr_z = -.075 * (1-ease)
        hand_angle = math.pi * ease
        arms = dict(
            wrist_l_rel=[wr_x, wr_y, wr_z], wrist_r_rel=[wr_x, -wr_y, wr_z],
            elbow_l=[-1,.2,0], elbow_r=[-1,-.2,0],
            hand_l=[-math.cos(hand_angle),0,math.sin(hand_angle)],
            hand_r=[-math.cos(hand_angle),0,math.sin(hand_angle)],
            palm_l=[0,1,0], palm_r=[0,-1,0], grip_l=0, grip_r=0,
        )
        px=.13*ease
        ax=px+.898*(1-ease)+.50*ease
        return base_pose(pelvis=[px,0,pz],p1=p1,p2=p2,hp=4*ease,
                         ankle_l=[ax,.10,.08+.12*ease],ankle_r=[ax,-.10,.08+.12*ease],
                         knee_l=[0,0,1],knee_r=[0,0,1],foot_l=[1,0,0],foot_r=[1,0,0],**arms)

    keys=[(0.0,pose(0)),(.12,pose(0))]
    keys += _series(pose,.12,.50,36)+[(.62,pose(1))]
    keys += _series(lambda s:pose(1-s),.62,.94,36)+[(.98,pose(0))]
    return dict(seconds=4.0,keys=keys,cam_az=32,cam_el=22,props=[])


def _side_base(pz, bottom_ankle, top_ankle, chair=None):
    k=base_pose(pelvis=[0,0,pz],p1=90,p2=90,roll=-90,hp=0,
                wrist_l=[.22,.24,.035],elbow_l=[-1,0,-.25],hand_l=[0,1,0],palm_l=[0,0,-1],grip_l=0,
                wrist_r_rel=[-.20,0,.40],elbow_r=[0,0,1],hand_r=[-1,0,0],palm_r=[0,0,1],grip_r=0,
                ankle_l=list(bottom_ankle),ankle_r=list(top_ankle),
                knee_l=[0,0,1],knee_r=[0,0,1],foot_l=[0,1,0],foot_r=[0,1,0])
    return k


def _side_support(knees, angle, breath=0):
    # The loaded elbow stays on the floor. The upper arm pivots slightly
    # over it as the hip dips between two stationary supports.
    a = math.radians(angle)
    c, t = math.cos(a), math.sin(a)
    if knees:
        hx, hz = .44*c, .05+.44*t
        elbow = hx+.50*c+.09*t
        ankles = ([0, .43, .05], [-.18*t, .43, .05+.18*c])
        pole = [-c, 0, -t]
    else:
        elbow = 1.30
        # Intersect the lower-leg chain with the upper-arm circle.
        lo, hi = .08, .52
        for _ in range(30):
            hz = (lo+hi)/2
            hx = math.sqrt(.8699**2-(hz-.08)**2)
            dx = hx+.50*c+.09*t-elbow
            if hz+.50*t-.09*c > .045+math.sqrt(.30**2-dx**2):
                hi = hz
            else:
                lo = hz
        # Only the bottom foot bears on the floor; let the free leg
        # follow the pelvis instead of buckling as the hip lowers.
        ankles = ([0, 0, .08], [-.18*t, 0, .08+.18*c])
        pole = [0, -1, 0]
    return base_pose(pelvis=[hx+.03*c-.09*t, 0, hz+.03*t+.09*c],
                     p1=90-angle, p2=90-angle, roll=-90, hp=breath,
                     wrist_l=[elbow, -.27, .045], elbow_l=[elbow-hx-.50*c-.09*t, 0, .045-hz-.50*t+.09*c],
                     hand_l=[0, -1, 0], palm_l=[0, 0, -1], grip_l=0,
                     wrist_r_rel=[-.45, -.06, -.45*t-.04], elbow_r=[0, 0, 1],
                     hand_r=[-1, 0, -t], grip_r=0,
                     ankle_l=ankles[0], ankle_r=ankles[1], knee_l=pole, knee_r=pole,
                     foot_l=[0, 1 if knees else -1, 0], foot_r=[0, 1 if knees else -1, 0])


def side_plank_knee():
    angle = math.degrees(math.atan2(.09, .94)+math.asin(.295/math.hypot(.94, .09)))
    a, b = (_side_support(True, angle, h) for h in (0, 2))
    return dict(seconds=3., keys=_rep(a, b), cam_az=20, cam_el=13, props=[])


def side_plank_hip_raise():
    return _controlled(lambda q: _side_support(False, 35-30*q), 3.5, 20)


def copenhagen_adduction():
    # The seat ends at x=.025. Keep both feet between its front posts;
    # the free foot fits under the lip, not up against the underside.
    chair = dict(kind="chair", x=-.195, seat=.45)
    radius, elbow = .868, 1.365

    def pose(q):
        # Solve trunk inclination with both supports fixed: the upper hip
        # travels on an ankle-centred circle and the shoulder pivots on the elbow.
        hz = .29 + .318*q
        hx = math.sqrt(radius**2 - (hz-.50)**2)
        lo, hi = -.1, .8
        for _ in range(32):
            angle = (lo+hi)/2
            c, s = math.cos(angle), math.sin(angle)
            dx = hx + .50*c + .27*s - elbow
            dz = hz + .50*s - .27*c - .04
            if dx*dx + dz*dz > .30**2:
                hi = angle
            else:
                lo = angle
        z = .065 + .29*q
        x = hx + .18*s - math.sqrt(radius**2 - (hz-.18*c-z)**2)
        pitch = 90-math.degrees(angle)
        return base_pose(pelvis=[hx+.03*c+.09*s, .10, hz+.03*s-.09*c],
                         p1=pitch, p2=pitch, roll=-90,
                         ankle_r=[0,.10,.50], ankle_l=[x,.10,z],
                         knee_r=[0,-.65,-1], knee_l=[0,-.65,1],
                         foot_l=[0,-1,0], foot_r=[0,-1,0],
                         wrist_l=[elbow,-.17,.04], elbow_l=[-dx,0,-dz],
                         hand_l=[0,-1,0], palm_l=[0,0,-1], grip_l=0,
                         wrist_r_rel=[-.45*c,-.055,-.45*s-.04],
                         elbow_r=[0,0,1], hand_r=[-c,0,-s], palm_r=[0,0,-1])

    keys = [(0,pose(0)), (.07,pose(0))]
    keys += _series(pose,.07,.44,72) + [(.54,pose(1))]
    keys += _series(lambda q: pose(1-q),.54,.98,84)
    return dict(seconds=4, keys=keys, cam_az=15, cam_el=12, props=[chair])



EXERCISES={
    "lying-knee-tuck":lying_knee_tuck,
    "lying-bent-knee-raise":lying_bent_knee_raise,
    "seated-knee-raise":seated_knee_raise,
    "frog-raise":frog_raise,
    "reverse-crunch":reverse_crunch,
    "v-up-tuck":v_up_tuck,
    "v-up-straddle":v_up_straddle,
    "windshield-wiper-bent-knee":windshield_wiper_bent_knee,
    "windshield-wiper-floor":windshield_wiper_floor,
    "curl-up-mcgill":curl_up_mcgill,
    "crunch":crunch,
    "bicycle-crunch":bicycle_crunch,
    "sit-up":sit_up,
    "rower-situp":rower_situp,
    "side-plank-knee":side_plank_knee,
    "side-plank-hip-raise":side_plank_hip_raise,
    "copenhagen-adduction":copenhagen_adduction,
}