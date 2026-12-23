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


def _floor_wiper(bent=True, side=0):
    pz=.11
    arms=dict(wrist_l=[-.48,.68,.035],wrist_r=[-.48,-.68,.035],
              elbow_l=[-1,1,-.2],elbow_r=[-1,-1,-.2],hand_l=[1,0,0],hand_r=[1,0,0],
              palm_l=[0,0,-1],palm_r=[0,0,-1],grip_l=0,grip_r=0)
    if bent:
        length=.61
        angle=math.radians(side*50)
    else:
        length=.868
        angle=math.radians(side*45)
    dy=length*math.sin(angle); dz=length*math.cos(angle)
    rel=(0,dy,dz)
    if bent: knees=(0,1,0)
    else: knees=(0,1,0)
    return _lie(pz,**arms,**_legs(rel,knee_l=knees,knee_r=knees))


def _wiper(bent):
    keys=[(0,_floor_wiper(bent,0)),(.12,_floor_wiper(bent,0))]
    keys+=_series(lambda s:_floor_wiper(bent,-s*1),.12,.35,12)
    keys+=_series(lambda s:_floor_wiper(bent,-1+2*s),.35,.62,14)
    keys+=_series(lambda s:_floor_wiper(bent,1-2*s),.62,.89,14)
    keys += [(.98,_floor_wiper(bent,0))]
    return dict(seconds=4.0,keys=keys,cam_az=32,cam_el=22,props=[])


def windshield_wiper_bent_knee(): return _wiper(True)
def windshield_wiper_floor(): return _wiper(False)


def curl_up_mcgill():
    arms=dict(wrist_l=[.05,.08,.035],wrist_r=[.05,-.08,.035],
              elbow_l=[0,1,0],elbow_r=[0,-1,0],hand_l=[1,0,0],hand_r=[1,0,0],
              palm_l=[0,0,1],palm_r=[0,0,1],grip_l=0,grip_r=0)
    def pose(lift, left_bent=True):
        bent=(.02,0,.61); straight=(.868,0,.02)
        legs=(bent,straight) if left_bent else (straight,bent)
        return _lie(.11,-90,-90+5*lift,0,**arms,
                    **_legs(*legs,knee_l=(0,1,0),knee_r=(0,1,0)))
    a=pose(0,True); b=pose(1,True); c=pose(0,False); d=pose(1,False)
    return dict(seconds=4.0,keys=[(0,a),(.12,a),(.22,b),(.38,b),(.48,a),(.52,c),(.62,c),(.72,d),(.88,d),(.96,c),(.98,a)],cam_az=32,cam_el=18,props=[])


def crunch():
    arms=dict(wrist_l_rel=[-.20,.28,.00],wrist_r_rel=[-.20,-.28,.00],
              elbow_l=[-1,1,0],elbow_r=[-1,-1,0],hand_l=[-1,0,0],hand_r=[-1,0,0],
              palm_l=[0,0,1],palm_r=[0,0,1],grip_l=0,grip_r=0)
    legs=_legs((.02,0,.61),knee_l=(0,1,0),knee_r=(0,1,0))
    a=_lie(**arms,**legs); b=_lie(.13,-90,-68,**arms,**legs)
    return dict(seconds=3.2,keys=_rep(a,b),cam_az=32,cam_el=18,props=[])


def bicycle_crunch():
    arms=dict(wrist_l_rel=[-.12,.20,.03],wrist_r_rel=[-.12,-.20,.03],
              elbow_l=[-1,1,0],elbow_r=[-1,-1,0],hand_l=[-1,0,0],hand_r=[-1,0,0],
              palm_l=[0,0,1],palm_r=[0,0,1],grip_l=0,grip_r=0)
    def pose(right=True, center=False):
        yaw=0 if center else (-22 if right else 22)
        legs=(_legs((.13,0,.58),(.85,0,.02),knee_l=(0,1,0),knee_r=(0,1,0)) if right else
              _legs((.85,0,.02),(.13,0,.58),knee_l=(0,1,0),knee_r=(0,1,0)))
        return _lie(.12,-90,-76 if not center else -90,0,**arms,**legs,yaw=yaw)
    keys=[(0,pose(True)),(.15,pose(True)),(.32,pose(True,True)),(.42,pose(False)),(.57,pose(False,True)),(.70,pose(True)),(.85,pose(True,True)),(.98,pose(True))]
    return dict(seconds=4.0,keys=keys,cam_az=32,cam_el=20,props=[])


def _situp_pose(phase, rower=False):
    p1=-90+70*phase
    p2=-90+87*phase
    pz=.11+.37*phase
    arms=(_overhead_arms() if phase<.5 else
          dict(wrist_l_rel=[.45,.12,-.05],wrist_r_rel=[.45,-.12,-.05],elbow_l=[-1,.2,0],elbow_r=[-1,-.2,0],palm_l=[0,0,-1],palm_r=[0,0,-1],grip_l=0,grip_r=0))
    if rower:
        legs=_legs((.30,0,.30) if phase else (.62,0,.05),knee_l=(0,1,0),knee_r=(0,1,0))
        if phase:
            arms=dict(wrist_l_rel=[.50,.12,.00],wrist_r_rel=[.50,-.12,.00],elbow_l=[-1,.2,0],elbow_r=[-1,-.2,0],palm_l=[0,0,-1],palm_r=[0,0,-1],grip_l=0,grip_r=0)
    else:
        legs=_legs((.62,0,.02),knee_l=(0,1,0),knee_r=(0,1,0))
    arms.update(hand_l=[-1,0,0],hand_r=[-1,0,0])
    ankles={} if rower else dict(ankle_l=[.75,.10,.08],ankle_r=[.75,-.10,.08])
    return base_pose(pelvis=[.13*phase,0,pz],p1=p1,p2=p2,hp=0,**arms,**legs,**ankles)


def _situp(rower=False):
    keys=[(0,_situp_pose(0,rower)),(.12,_situp_pose(0,rower))]
    keys+=_series(lambda s:_situp_pose(s,rower),.12,.50,18)
    keys += [(.62,_situp_pose(1,rower))]
    keys += _series(lambda s:_situp_pose(1-s,rower),.62,.94,18)+[(.98,_situp_pose(0,rower))]
    return dict(seconds=4.0,keys=keys,cam_az=32,cam_el=18,props=[])


def sit_up(): return _situp(False)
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
    chair=dict(kind="chair",x=-.90,seat=.45)
    # Fixed top-ankle support; the lower ankle swings on a constant-radius arc
    # from the floor to meet it, keeping the adducting leg straight in flight.
    hip=[-.03,0,.36]
    radius=.8695
    def pose(s):
        z=.08+.42*s
        dy=.10
        dx=math.sqrt(radius**2-(z-hip[2])**2-dy**2)
        ankle_l=[hip[0]-dx,dy,z]
        return _side_base(.45,ankle_l,(-.89,-.10,.50))
    keys=[(0,pose(0)),(.12,pose(0))]
    keys += _series(pose,.12,.50,72)+[(.62,pose(1))]
    keys += _series(lambda s:pose(1-s),.62,.94,72)+[(.98,pose(0))]
    return dict(seconds=3.8,keys=keys,cam_az=32,cam_el=18,props=[chair])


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
