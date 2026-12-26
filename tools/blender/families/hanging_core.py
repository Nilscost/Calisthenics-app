"""Hanging leg raises and anchored dragon-flag progressions."""
import math
from poses import base_pose, dense, pt, solve, trunk_frame

BAR_Z = 2.30
WRIST_Z = BAR_Z - 0.065


def _bar():
    return dict(kind="bar", z=BAR_Z, half=0.72, r=0.017)


def _hands(y=0.24, z=WRIST_Z, x=-0.045, grips=(0.95, 0.95), palms=(1, 0, 0), hand=(0, 0, 1), elbows=None):
    if elbows is None:
        elbows=((0.25,1,-0.2),(0.25,-1,-0.2))
    return dict(wrist_l=[x,y,z], wrist_r=[x,-y,z], grip_l=grips[0], grip_r=grips[1],
                palm_l=list(palms),palm_r=list(palms),hand_l=list(hand),hand_r=list(hand),
                elbow_l=list(elbows[0]),elbow_r=list(elbows[1]))


def _legs(ankles, knees=((1,0,0),(1,0,0)), feet=((0,0,-1),(0,0,-1))):
    return dict(ankle_l=list(ankles[0]),ankle_r=list(ankles[1]),
                knee_l=list(knees[0]),knee_r=list(knees[1]),
                foot_l=list(feet[0]),foot_r=list(feet[1]))


def _hang_pose(pz=1.205, px=-0.04, p1=-3, p2=-6, ankles=None, knees=((1,0,0),(1,0,0)),
               feet=((0,0,1),(0,0,1)), hands=None, **kw):
    if ankles is None:
        ankles=([0.02,0.10,0.31],[0.02,-0.10,0.31])
    f={}
    f.update(hands or _hands())
    f.update(_legs(ankles,knees,feet))
    f.update(kw)
    return base_pose(pelvis=[px,0,pz],p1=p1,p2=p2,hp=-4,**f)


def _keys_rep(bottom, top, seconds=3.8):
    return dict(seconds=seconds,keys=[(0,bottom),(.14,bottom),(.48,top),(.60,top),(.88,bottom),(.98,bottom)],
                cam_az=35,cam_el=14)


def _dip_bars():
    return [dict(kind="rod",a=[-.52,.25,1.0],b=[.50,.25,1.0],r=.022),
            dict(kind="rod",a=[-.52,-.25,1.0],b=[.50,-.25,1.0],r=.022)]


def _support_pose(pz=1.08, ankles=None, hands=None):
    if ankles is None:
        ankles=([.02,.10,.20],[.02,-.10,.20])
    if hands is None:
        hands=_hands(y=.25,z=1.0,x=0.0,elbows=((0,1,0),(0,-1,0)))
    f={};f.update(hands);f.update(_legs(ankles,((1,0,0),(1,0,0))) )
    return base_pose(pelvis=[-.04,0,pz],p1=-2,p2=-4,hp=-4,**f)


def knee_raise_supported():
    # Fix the shoulders above the rails and curl the pelvis beneath them.
    def pose(q):
        a, b = math.radians(20*q), math.radians(-6*q)
        px = -.24*math.sin(a)-.23*math.sin(b)
        pz = 1.622-.24*math.cos(a)-.23*math.cos(b)
        thigh, shin = math.radians(119*q), math.radians(-14*q)
        x = px-.03*math.sin(a)+.44*math.sin(thigh)+.43*math.sin(shin)
        z = pz-.03*math.cos(a)-.44*math.cos(thigh)-.43*math.cos(shin)
        return base_pose(pelvis=[px, 0, pz], p1=20*q, p2=-6*q, hp=4,
                         **_hands(z=1.057, hand=(0, 0, -1), palms=(0, 1, 0),
                                  elbows=((-1, .25, 0), (-1, -.25, 0))),
                         **_legs(([x, .09, z], [x, -.09, z]), feet=((.6, 0, -1),)*2))
    bars = _dip_bars()
    for y in (-.25, .25):
        for x in (-.49, .47):
            bars.append(dict(kind='rod', a=[x, y, 0], b=[x, y, 1], r=.022))
    phases = [(0, dict(q=0)), (.08, dict(q=0)), (.43, dict(q=1)),
              (.55, dict(q=1)), (.97, dict(q=0))]
    return dict(seconds=3.8, keys=dense(pose, phases, 96), cam_az=22, cam_el=10, props=bars)


def _hanging_arc(tuck):
    # Work down from the fixed grip, keeping arm length constant even as
    # the rib cage leans back slightly to counterbalance the rising knees.
    def pose(q):
        a, b = math.radians(14*q), math.radians(9*q)
        sx = -.045-.11*q
        sz = WRIST_Z-math.sqrt(.5699**2-.06**2-(.11*q)**2)
        px = sx-.24*math.sin(a)-.23*math.sin(b)
        pz = sz-.24*math.cos(a)-.23*math.cos(b)
        thigh = math.radians((121 if tuck else 108)*q)
        shin = thigh-math.radians((126 if tuck else 17)*q+1)
        x = px-.03*math.sin(a)+.44*math.sin(thigh)+.43*math.sin(shin)
        z = pz-.03*math.cos(a)-.44*math.cos(thigh)-.43*math.cos(shin)
        pole = (math.cos((thigh+shin)/2), 0, math.sin((thigh+shin)/2))
        foot = (math.sin(shin+.45), 0, -math.cos(shin+.45))
        return _hang_pose(pz, px, 14*q, 9*q, ([x, .09, z], [x, -.09, z]),
                          (pole, pole), (foot, foot))
    phases = [(0, dict(q=0)), (.07, dict(q=0)), (.44, dict(q=1)),
              (.55, dict(q=1)), (.98, dict(q=0))]
    return dict(seconds=4., keys=dense(pose, phases, 96), cam_az=22, cam_el=9, props=[_bar()])


def hanging_knee_raise():
    return _hanging_arc(True)


def hanging_knee_raise_twisting():
    def raise_to(q, side):
        y = side*.22*q
        legs = ([.02+.16*q, .09+y, .31+.70*q], [.02+.16*q, -.09+y, .31+.70*q])
        pole = (1, side*.65*q, .6*q)
        return _hang_pose(1.205+.05*q, -.04, -3-11*q, -6-5*q, legs, (pole, pole),
                          feet=((.38, 0, -1),)*2, yaw=side*16*q)
    keys = []
    for i in range(144):
        t = i/144
        keys.append((t, raise_to(math.sin(2*math.pi*t)**2, -1 if t < .5 else 1)))
    return dict(seconds=6., keys=keys, cam_az=66, cam_el=11, props=[_bar()])


def hanging_leg_raise_bent():
    return _hanging_arc(False)


def _straight_hang(lift, sweep=0, curl=0):
    # Pivot both legs about their actual hips. The tangent stays perpendicular
    # to the leg through horizontal, even when the feet travel sideways.
    angle, side = math.radians(lift), math.radians(sweep)
    forward = (math.cos(side), math.sin(side))
    leg = [math.sin(angle)*v for v in forward] + [-math.cos(angle)]
    pole = [math.cos(angle)*v for v in forward] + [math.sin(angle)]
    foot = [v + .25*n for v, n in zip(leg, pole)]

    # Set the shoulders back under load. The pelvis follows the sweep while
    # the chest turns the other way; solve each scapula height from the grip.
    setback = .12*math.sin(angle)
    sx = -.045 - setback
    sz = WRIST_Z - math.sqrt(.5699**2 - .06**2 - setback**2)
    up, left = trunk_frame(curl, roll=.5*sweep)
    _, chest_left = trunk_frame(0, roll=-.3*sweep)
    pelvis = [sx - .24*up[0], 0, sz + .012 - .23 - .24*up[2]]
    pose = base_pose(pelvis=pelvis, p1=curl, p2=0, roll=.5*sweep,
                     thoracic_twist=-.8*sweep, **_hands())
    for s, sign in (('l', 1), ('r', -1)):
        dx = setback - sign*.18*chest_left[0]
        dy = .24 - .18*chest_left[1]
        height = WRIST_Z - math.sqrt(.5699**2 - dx**2 - dy**2)
        pose['shoulder_offset_'+s] = [0, 0, height - sz - .012]
        pose['ankle_'+s] = [pelvis[i] - .03*up[i] + sign*.09*left[i] + .8699*leg[i]
                            for i in range(3)]
        pose['knee_'+s] = pole
        pose['foot_'+s] = foot
    return pose


def hanging_leg_raise():
    def pose(q):
        return _straight_hang(105*q, curl=-10*q**3)

    # Two seconds up, half a second still, then a three-second negative.
    phases = [(0, dict(q=0)), (.25/6, dict(q=0)), (2.25/6, dict(q=1)),
              (2.75/6, dict(q=1)), (5.75/6, dict(q=0))]
    return dict(seconds=6, keys=dense(pose, phases, 144), cam_az=18, cam_el=5, props=[_bar()])


def toes_to_bar():
    hang=_hang_pose()
    # The feet approach the center of the bar while the pelvis stays back,
    # preserving a long, nearly straight leg line at contact.
    top=_hang_pose(1.45,-.57,50,55,([-.074,.022,2.126],[-.074,-.022,2.126]),
                   ((1,0,0),(1,0,0)),feet=((.4,0,1),(.4,0,1)))
    keys=[(0,hang),(.10,hang),(.22,_hang_pose(1.27,-.16,15,18,([.12,.10,.88],[.12,-.10,.88]),
                   ((1,0,-.3),(1,0,-.3)))),(.35,_hang_pose(1.39,-.40,35,40,([.02,.10,1.55],[.02,-.10,1.55]),
                   ((1,0,0),(1,0,0)),feet=((.4,0,1),(.4,0,1)))),(.48,top),(.58,top),(.92,hang),(.99,hang)]
    # Keep the knee poles on a stable lateral plane. The old forward pole
    # became singular as the ankles passed the hips and flipped the knees
    # across the body during the controlled lower.
    for _, pose in keys:
        pose["knee_l"]=[0,1,0]
        pose["knee_r"]=[0,-1,0]
    from strict_toes import with_straight_legs
    return with_straight_legs(dict(seconds=4.6,keys=keys,cam_az=35,cam_el=15,props=[_bar()]))


def heel_hook():
    hang=_hang_pose()
    # Raise the hips enough to pass the feet over the bar, then cross the
    # ankles while both feet are still above the bar plane.
    raised=_hang_pose(1.55,.20,-40,-44,([.01,.08,2.348],[.01,-.08,2.348]),
                  ((-1,0,.35),(-1,0,.35)),feet=((.5,0,.8),(.5,0,.8)),
                  hands=_hands(y=.24,z=WRIST_Z,x=-.045,elbows=((1,1,0),(1,-1,0))))
    up=_hang_pose(1.55,.20,-40,-44,([.01,-.08,2.348],[.01,.08,2.348]),
                  ((-1,0,.35),(-1,0,.35)),feet=((.5,0,.8),(.5,0,.8)),
                  hands=_hands(y=.24,z=WRIST_Z,x=-.045,elbows=((1,1,0),(1,-1,0))))
    # A bent-knee tuck keeps the leg away from its fully straight branch point
    # while the feet travel from the hang up and over the bar.
    tuck=_hang_pose(1.40,.08,-22,-26,([.34,.09,1.25],[.34,-.09,1.25]),
                  ((.4,0,1),(.4,0,1)),feet=((.5,0,.8),(.5,0,.8)),
                  hands=_hands(y=.24,z=WRIST_Z,x=-.045,elbows=((1,1,0),(1,-1,0))))
    # The feet lift clear above the bar before dropping onto it (and leave it
    # the same way), so they never pass through the bar on the way in or out.
    clear=_hang_pose(1.62,.20,-40,-44,([.12,.08,2.46],[.12,-.08,2.46]),
                  ((-1,0,.35),(-1,0,.35)),feet=((.5,0,.8),(.5,0,.8)),
                  hands=_hands(y=.24,z=WRIST_Z,x=-.045,elbows=((1,1,0),(1,-1,0))))
    # While the ankles trade sides they ride a hair higher on the bar.
    mid=_hang_pose(1.55,.20,-40,-44,([.012,.0,2.352],[.012,.0,2.352]),
                  ((-1,0,.35),(-1,0,.35)),feet=((.5,0,.8),(.5,0,.8)),
                  hands=_hands(y=.24,z=WRIST_Z,x=-.045,elbows=((1,1,0),(1,-1,0))))
    mid["knee_l"]=[-.3,1,.3]
    mid["knee_r"]=[-.3,-1,.3]
    keys=[(0,hang),(.10,hang),(.24,tuck),(.34,clear),(.40,raised),(.47,raised),(.505,mid),(.54,up),(.61,up),
          (.645,mid),(.68,raised),(.71,clear),(.83,tuck),(.94,hang),(.99,hang)]
    for _, pose in keys:
        if pose is mid:
            continue
        # Knees bend towards the chest: in front of the body in the tuck, on the
        # head side once the legs point up to the bar.
        pole=[1,0,0] if pose is hang else [.5,.6,1] if pose is tuck else [-.3,1,.3]
        pose["knee_l"]=pole
        pose["knee_r"]=[pole[0],-pole[1],pole[2]]
    return dict(seconds=5.8,keys=keys,
                cam_az=35,cam_el=14,props=[_bar()])


def hanging_windshield_wiper_half():
    # One continuous crossing between the two extremes; settle at the L
    # before starting the sweep and again before lowering.
    phases = [(t/8.5, dict(lift=lift, sweep=sweep)) for t, lift, sweep in (
        (0, 0, 0), (.25, 0, 0), (2, 90, 0), (2.25, 90, 0),
        (3.25, 90, -34), (5.25, 90, 34), (6.25, 90, 0),
        (6.5, 90, 0), (8.25, 0, 0))]
    return dict(seconds=8.5, keys=dense(_straight_hang, phases, 204),
                cam_az=69, cam_el=19, props=[_bar()])


def _wiper_full_pose(elevation, side_angle):
    """Full-range wiper pose with active trunk counter-roll under fixed hands."""
    pz, px, reach = 1.21, -.04, .869
    trunk_roll = -0.30 * side_angle
    e, b = math.radians(elevation), math.radians(side_angle)
    dx = reach * math.cos(e) * math.cos(b)
    dy = reach * math.cos(e) * math.sin(b)
    dz = reach * math.sin(e)
    up, left = trunk_frame(-8, 0, trunk_roll)
    origin = [px, 0, pz]
    ankles = []
    for sign in (1, -1):
        hip = [origin[i] + sign*.09*left[i] - .03*up[i] for i in range(3)]
        ankles.append([hip[i] + (dx, dy, dz)[i] for i in range(3)])
    pose = _hang_pose(pz, px, -8, -12, ankles, ((1,0,0),(1,0,0)),
                      feet=((0,0,1),(0,0,1)), roll=trunk_roll)
    # Small active shoulder protraction lets the arms stay within reach of the
    # fixed bar grip as the chest and pelvis counter-roll beneath it.
    reach_offset = abs(trunk_roll) * .0026
    pose['shoulder_offset_l'] = [reach_offset, 0, 0]
    pose['shoulder_offset_r'] = [reach_offset, 0, 0]
    # Point each toe mostly along its solved shin, with a small forward bias.
    # This keeps the render heel-frame normal away from its collinear fallback
    # throughout the hang, raise, lateral sweeps, and lower.
    joints = solve(pose, {})
    for side in ('l', 'r'):
        shin = [joints['ankle_'+side][i]-joints['knee_'+side][i] for i in range(3)]
        shin_len = math.sqrt(sum(x*x for x in shin))
        shin = [x/shin_len for x in shin]
        # Cross with the global lateral axis to get a stable sagittal-plane
        # toe offset, independent of whether the shin points up or down.
        offset = [-shin[2], 0., shin[0]]
        offset_len = math.sqrt(sum(x*x for x in offset))
        offset = [x/offset_len for x in offset]
        pointed = [shin[i] + .28*offset[i] for i in range(3)]
        pointed_len = math.sqrt(sum(x*x for x in pointed))
        pose['foot_'+side] = [x/pointed_len for x in pointed]
    return pose


def _wiper_full_keys():
    """Complete raise, bilateral sweep, centered return and lower cycle."""
    top_elevation, side_limit = 65, 50
    keys = [(0, _wiper_full_pose(-90, 0)), (.12, _wiper_full_pose(-90, 0))]

    def path(t0, t1, e0, b0, e1, b1):
        span = max(abs(e1-e0), abs(b1-b0))
        steps = max(1, int(math.ceil(span/3.0)))
        for i in range(1, steps+1):
            q = i/steps
            e = e0+(e1-e0)*q
            b = b0+(b1-b0)*q
            if abs(b) > 0:
                e = top_elevation-13*abs(b)/side_limit
            t = t0+(t1-t0)*q
            keys.append((t, _wiper_full_pose(e, b)))

    path(.12, .30, -90, 0, top_elevation, 0)
    keys.append((.30, _wiper_full_pose(top_elevation, 0)))
    path(.30, .43, top_elevation, 0, top_elevation, -side_limit)
    path(.43, .56, top_elevation, -side_limit, top_elevation, 0)
    path(.56, .69, top_elevation, 0, top_elevation, side_limit)
    path(.69, .82, top_elevation, side_limit, top_elevation, 0)
    path(.82, .98, top_elevation, 0, -90, 0)
    return dict(seconds=6.5, keys=keys, cam_az=35, cam_el=16, props=[_bar()])


def hanging_windshield_wiper():
    return _wiper_full_keys()


def _bench():
    return dict(kind="box",center=[-.075,0,.275],size=[.95,.65,.55])


def _dragon_pose(angle, leg_lengths=(.869,.869), chest_z=.55):
    a=math.radians(angle)
    up=[math.sin(a),0,math.cos(a)]
    # Chest/upper back stays at one fixed point on the bench while the pelvis arcs.
    chest=[-.45,0,chest_z]
    pelvis=[chest[0]-.50*up[0],0,chest[2]-.50*up[2]]
    ankles=[]
    for s,reach in enumerate(leg_lengths):
        y=.09 if s==0 else -.09
        ankles.append([pelvis[0]-(.03+reach)*up[0],y,pelvis[2]-(.03+reach)*up[2]])
    wrists=dict(wrist_l=[-.86,.25,.56],wrist_r=[-.86,-.25,.56],
                grip_l=.9,grip_r=.9,palm_l=[0,0,-1],palm_r=[0,0,-1],
                hand_l=[-1,0,0],hand_r=[-1,0,0],elbow_l=[-1,1,-.2],elbow_r=[-1,-1,-.2])
    return base_pose(pelvis=pelvis,p1=angle,p2=angle,hp=270-angle,
                     ankle_l=ankles[0],ankle_r=ankles[1],
                     knee_l=[0,0,-1],knee_r=[0,0,-1],foot_l=[-up[0],0,-up[2]],foot_r=[-up[0],0,-up[2]],
                     **wrists)


def _negative_bench_lift(pose):
    """Approximate the torso's lowest surface over the bench footprint.

    Mirrors the renderer's torso section dimensions so the negative stays on,
    rather than sinking through, the bench during the shoulder-supported arc.
    This source-only envelope is a screening guide; native mesh checks remain
    authoritative.
    """
    sections=((-0.10,.12,.095),(0,.155,.10),(.09,.145,.095),(.20,.135,.09),
              (.29,.15,.10),(.39,.175,.112),(.45,.185,.12),(.48,.185,.11),
              (.51,.16,.095),(.57,.055,.055))
    frame=solve(pose,{})
    def unit(v):
        length=math.sqrt(sum(x*x for x in v))
        return [x/length for x in v]
    def cross(a,b):
        return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
    p,s=frame['pelvis'],frame['spine']
    u1,u2=unit(frame['pelvis_up']),unit(frame['chest_up'])
    l1,l2=unit(frame['pelvis_left']),unit(frame['chest_left'])
    lowest=math.inf
    for length,width,depth in sections:
        if length<=.24:
            center=[p[i]+u1[i]*length for i in range(3)];up,left=u1,l1
        else:
            center=[s[i]+u2[i]*(length-.24) for i in range(3)];up,left=u2,l2
        forward=unit(cross(left,up))
        for j in range(32):
            theta=2*math.pi*j/32
            point=[center[k]+left[k]*width*math.cos(theta)+forward[k]*depth*math.sin(theta)
                   for k in range(3)]
            if -.55<=point[0]<=.4 and -.325<=point[1]<=.325:
                lowest=min(lowest,point[2])
    if not math.isfinite(lowest):
        return 0.
    # Leave a small positive margin for the torso's smoothed surface rather
    # than merely lifting the sampled ring vertices to the bench plane.
    return max(0.,.560-lowest)


def _flag_keys(lengths=(.866,.866), bottom_angle=260, seconds=4.0, negative=False):
    def pose(angle, legs):
        p=_dragon_pose(angle,legs)
        if negative:
            # Knees fold toward the belly (the body-front direction, always
            # perpendicular to the hip-to-ankle axis, so never singular) and
            # stay together: a clean tuck rather than a splayed diamond.
            belly=[math.cos(math.radians(angle)),0,-math.sin(math.radians(angle))]
            p["knee_l"]=list(belly)
            p["knee_r"]=list(belly)
            lift=_negative_bench_lift(p)
            p["pelvis"][2]+=lift
            p["ankle_l"][2]+=lift
            p["ankle_r"][2]+=lift
        return p
    top=pose(180,lengths)
    keys=[(0,top),(.12,top)]
    # Sample the shoulder-anchored body arc densely; wrist and chest contacts stay fixed.
    n=22
    for i in range(1,n+1):
        angle=180+(bottom_angle-180)*i/n
        keys.append((.12+.60*i/n,pose(angle,lengths)))
    if negative:
        tucked=(.43,.43)
        keys.extend([(.75,pose(bottom_angle,tucked)),(.81,pose(245,tucked)),
                     (.87,pose(220,tucked)),(.90,pose(207,tucked)),
                     (.93,pose(195,(.54,.54))),(.96,pose(185,(.68,.68))),
                     (.98,pose(180,(.81,.81))),(.99,top)])
    else:
        for i in range(1,n+1):
            angle=bottom_angle-(bottom_angle-180)*i/n
            keys.append((.72+.25*i/n,pose(angle,lengths)))
    return dict(seconds=seconds,keys=keys,cam_az=35,cam_el=15,props=[_bench()])


def _flag_support():
    # A fixed head-end handle, with uprights outside the elbow path.
    return [_bench(), dict(kind='rod', a=[-.92, -.39, .52], b=[-.92, .39, .52], r=.018)] + [
        dict(kind='rod', a=[-.92, y, .02], b=[-.92, y, .52], r=.035) for y in (-.39, .39)]


def _supported_flag(lengths, bottom=258, seconds=4.6):
    def pose(angle):
        p = _dragon_pose(angle, lengths)
        a = math.radians(angle)
        for side in 'lr':
            p['knee_'+side] = [math.cos(a), 0, -math.sin(a)]
        lift = _negative_bench_lift(p)
        for name in ('pelvis', 'ankle_l', 'ankle_r'):
            p[name][2] += lift
        return p
    keys = dense(pose, [(0, dict(angle=180)), (.06, dict(angle=180)),
                        (.52, dict(angle=bottom)), (.58, dict(angle=bottom))], 108)
    return dict(seconds=seconds, keys=keys, cam_az=24, cam_el=12, props=_flag_support())


def dragon_flag_candlestick():
    return _supported_flag((.869, .869), 182, 3.)


def dragon_flag_tuck():
    return _supported_flag((.43, .43))


def dragon_flag_adv_tuck():
    return _supported_flag((.615, .615))


def dragon_flag_one_leg():
    return _supported_flag((.43, .869), 260)


def dragon_flag_negative():
    spec = _flag_keys((.869,.869), bottom_angle=260, seconds=8.333, negative=True)
    spec['props'] = _flag_support()
    return spec


def dragon_flag():
    return _supported_flag((.869, .869), 260, 5.)


EXERCISES={
    "knee-raise-supported":knee_raise_supported,
    "hanging-knee-raise":hanging_knee_raise,
    "hanging-knee-raise-twisting":hanging_knee_raise_twisting,
    "hanging-leg-raise-bent":hanging_leg_raise_bent,
    "hanging-leg-raise":hanging_leg_raise,
    "toes-to-bar":toes_to_bar,
    "heel-hook":heel_hook,
    "hanging-windshield-wiper-half":hanging_windshield_wiper_half,
    "hanging-windshield-wiper":hanging_windshield_wiper,
    "dragon-flag-candlestick":dragon_flag_candlestick,
    "dragon-flag-tuck":dragon_flag_tuck,
    "dragon-flag-adv-tuck":dragon_flag_adv_tuck,
    "dragon-flag-one-leg":dragon_flag_one_leg,
    "dragon-flag-negative":dragon_flag_negative,
    "dragon-flag":dragon_flag,
}