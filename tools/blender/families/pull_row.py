"""Pull, hang, front-lever and row exercises (tools/blender/POSES.md, HAIKU-TASK.md).

Pull-up bar at z 2.30 (hands wrapped just below it); low row bar at z 1.00.
Pull-up hang: pelvis z 1.205. Lever body: horizontal, head toward +X, hands straight up to the bar.
"""
import math

from poses import base_pose, dense, pt, rep

BAR_Z = 2.30
WRIST_BAR = BAR_Z - 0.065
LOW_Z = 1.00
WRIST_ROW = LOW_Z - 0.065

HANG = (1.205, -0.04, -3.0, -6.0)   # pelvis z, pelvis x, p1, p2
TOP = (1.74, -0.10, 2.0, -6.0)


def _bar(z=BAR_Z):
    return dict(kind="bar", z=z, half=0.65, r=0.017)


def _hands(x=-0.045, grip=0.25, wz=WRIST_BAR, palm=(1, 0, 0), hand=(0, 0, 1), elbow=(0.35, 1.0, -0.2)):
    """Both hands on the bar as world targets (same fields in every key)."""
    return dict(wrist_l=[x, grip, wz], wrist_r=[x, -grip, wz],
                palm_l=list(palm), palm_r=list(palm), hand_l=list(hand), hand_r=list(hand),
                grip_l=0.95, grip_r=0.95,
                elbow_l=list(elbow), elbow_r=[elbow[0], -elbow[1], elbow[2]])


def _hang_legs(fwd=0.06):
    """Feet hang free, toes down, legs nearly straight (knee about 170): nothing touches the floor."""
    return dict(ankle_l_rel=[fwd, -0.01, -0.865], ankle_r_rel=[fwd, 0.01, -0.865],
                knee_l=[1, 0, 0], knee_r=[1, 0, 0], foot_l=[0.45, 0, -1], foot_r=[0.45, 0, -1])


def _pose(pz, px, p1, p2, *parts, **extra):
    fields = {}
    for part in parts:
        fields.update(part)
    fields.update(extra)
    return base_pose(pelvis=[px, 0.0, pz], p1=p1, p2=p2, **fields)


def _hang(pose, **extra):
    return _pose(pose[0], pose[1], pose[2], pose[3], _hands(), _hang_legs(), **extra)


# --- pull-ups, hangs ----------------------------------------------------------

def pullup_band_assisted():
    legs = _hang_legs()
    legs.update(ankle_r_rel=[.10,-.07,-.49],knee_r=[1,-.08,.4],foot_r=[.55,0,-1])
    # Two strands straddle the knee with a short cradle underneath it.
    ends = [pt('knee_r',(0,y,-.05)) for y in (-.055,.055)]
    loop = [dict(kind='rod',a=[0,-.16,BAR_Z],b=end,r=.012) for end in ends]
    loop.append(dict(kind='rod',a=ends[0],b=ends[1],r=.012))
    hang = _pose(*HANG, _hands(), legs)
    top = _pose(1.73,-.07,-7,-12,_hands(elbow=(-.3,.5,-1)),legs)
    return dict(seconds=3.6,keys=rep(hang,top,down_end=.39),cam_az=13,cam_el=7,props=[_bar()]+loop)


def pullup_chest_to_bar():
    legs = _hang_legs()
    hands = _hands(grip=.36,elbow=(-.3,.6,-1))
    hang = _pose(1.23,-.04,-3,-6,hands,legs)
    top = _pose(1.83,.056,-12,-26,hands,legs,hp=12)
    return dict(seconds=3.3,keys=rep(hang,top,down_end=.32),cam_az=19,cam_el=6,props=[_bar()])


def muscle_up_bar():
    # Pull on the near side of the bar, then lean across it only once the
    # chest is high enough. Keep hips and thighs behind the bar at support.
    def key(x,z,p,angle):
        a = math.radians(angle)
        hands = _hands(x=-.065*math.sin(a),wz=BAR_Z-.065*math.cos(a),
                       palm=(math.cos(a),0,-math.sin(a)),hand=(math.sin(a),0,math.cos(a)),
                       elbow=(-1,.45,-.25))
        return _pose(z,x,p,p,hands,_hang_legs(.015))
    hang=key(-.045,1.208,-4,12)
    pull=key(-.13,1.79,-12,30)
    high=key(-.215,2.002,7,70)
    turn=key(-.295,2.138,37,121)
    support=key(-.18,2.478,20,165)
    keys=[(0,hang),(.06,hang),(.25,pull),(.32,high),(.395,turn),(.55,support),
          (.62,support),(.745,turn),(.82,high),(.88,pull),(.995,hang)]
    return dict(seconds=4.5,keys=keys,interpolation='continuous',cam_az=17,cam_el=7,props=[_bar()])


def dead_hang():
    # Straight arms, active shoulders; a breath moves the body by about a centimetre.
    a = _pose(*HANG, _hands(), _hang_legs())
    b = _pose(1.205, -0.03, -5.0, -8.0, _hands(), _hang_legs())
    return dict(seconds=3.0, keys=rep(a, b), cam_az=35, cam_el=8, props=[_bar()])


def german_hang():
    # Supported regression: sink forward under a low rail, then unload by
    # standing back up. Both soles stay planted throughout the shoulder stretch.
    def key(pitch,height):
        a=math.radians(pitch)
        sx=-.35+math.sqrt(.568**2-(1.39-height-.47*math.cos(a))**2)
        return base_pose(pelvis=[sx-.47*math.sin(a),0,height],p1=pitch,p2=pitch,
                         **{name+'_'+side:value for side,sign in [('l',1),('r',-1)]
                            for name,value in dict(wrist=[-.35,.18*sign,1.39],hand=[0,0,1],
                                palm=[-1,0,0],grip=.95,elbow=[0,sign,0],ankle=[.03,.10*sign,.08],
                                knee=[1,0,0],foot=[1,0,0]).items()})
    deep=dict(pitch=39,height=.749)
    start=dict(pitch=18,height=.89)
    keys=dense(key,[(0,deep),(.38,deep),(.65,start),(.73,start),(.99,deep)],96)
    return dict(seconds=4,keys=keys,cam_az=24,cam_el=9,
                props=[dict(kind='bar',x=-.39,z=1.45,half=.65,r=.017)])


def _scapular_rep(arch):
    from poses import dense, both
    def key(d):
        # Hold the upper-arm span constant as the girdle depresses relative to the ribs.
        scap = .018-.045*d
        sx = -.045 + (.24*d if arch else 0)
        sz = WRIST_BAR-math.sqrt(.569**2-.07**2-(sx+.045)**2)
        a,b = (28*d,-12*d) if arch else (0,-3*d)
        p = [math.radians(v) for v in (a,b)]
        px = sx-.24*math.sin(p[0])-(.23+scap)*math.sin(p[1])
        pz = sz-.24*math.cos(p[0])-(.23+scap)*math.cos(p[1])
        legs = _hang_legs()
        if arch:
            dx = .06-.40*d
            legs.update(**both(ankle_rel=[dx,-.01,-math.sqrt(.867**2-dx**2)],foot=[-.25,0,-1]))
        return _pose(pz,px,a,b,_hands(),legs,**both(shoulder_offset=[0,0,scap]))
    phases = rep(dict(d=0),dict(d=1),hold_top=.06,down_end=.25,hold_bottom=.52)
    return dict(seconds=6,keys=dense(key,phases,144),cam_az=14 if arch else 40,cam_el=6,props=[_bar()])


def scapular_pull():
    return _scapular_rep(False)


def arch_hang():
    return _scapular_rep(True)


def pullup_negative():
    from poses import both
    # Step beside the bar: unload, descend clear of it, replace the right foot, step up.
    step = dict(kind='box',center=[.17,-.375,.2525],size=[.39,.26,.505])
    hands = _hands(wz=1.935,grip=.30,elbow=(-.25,.55,-1))
    def key(d,foot):
        legs = both(ankle=[.02,.09,.08],knee=[1,0,0],foot=[1,0,0])
        legs['ankle_r'] = foot
        legs['ankle_l'][2] = .08+.48*d
        return _pose(.914+.516*d,-.04-.04*d,-3-4*d,-6-5*d,hands,legs)
    on = [.055,-.35,.585]
    clear = [.055,-.26,.70]
    top = key(1,[.02,-.09,.56])
    bottom = key(0,[.02,-.09,.08])
    phases = [(0,top),(.06,top),(.65,bottom),(.69,bottom),(.76,key(0,[.07,-.12,.62])),
              (.81,key(0,on)),(.91,key(1,on)),(.95,key(1,clear))]
    return dict(seconds=6.4,keys=phases,cam_az=53,cam_el=7,props=[_bar(2.),step])


def flexed_arm_hang():
    # Chin over the bar, elbows bent and close to the body; a small breath.
    elbow = (0.0, 1.0, -0.6)
    a = _pose(1.69, -0.04, 0.0, -4.0, _hands(elbow=elbow), _hang_legs())
    b = _pose(1.71, -0.04, 0.0, -4.0, _hands(elbow=elbow), _hang_legs())
    return dict(seconds=3.0, keys=rep(a, b), cam_az=35, cam_el=8, props=[_bar()])


def chair_assisted_pullup():
    from poses import both
    # Explicit seat gives the ankle solver a support face at chair height.
    chair = [dict(kind='box',center=[.025,0,.43],size=[.44,.44,.04]),
             dict(kind='box',center=[-.175,0,.675],size=[.035,.44,.45])]
    chair.extend(dict(kind='box',center=[.025+dx,dy,.205],size=[.035,.035,.41])
                 for dx in (-.2,.2) for dy in (-.2,.2))
    hands = _hands(wz=1.86,grip=.30,elbow=(-.3,.55,-1))
    feet = both(ankle=[.015,.1,.524],knee=[1,0,0],foot=[1,0,0])
    bottom = _pose(.837,-.035,-3,-6,hands,feet)
    top = _pose(1.36,-.065,-7,-12,hands,feet)
    return dict(seconds=3.7,keys=rep(bottom,top,down_end=.38),cam_az=23,cam_el=8,props=[_bar(1.925),*chair])


def chinup_full():
    # Palms face the body (underhand grip); chin over the bar.
    hands = _hands(x=.045, grip=.19, palm=(-1,0,0), elbow=(.28,.23,-1))
    hang = _pose(1.197, .045, 0, 0, hands, _hang_legs())
    top = _pose(1.735, -.03, -9, -10, hands, _hang_legs())
    return dict(seconds=3.8, keys=rep(hang, top, down_end=.42), cam_az=28, cam_el=7, props=[_bar()])


# --- front levers -------------------------------------------------------------
# Body horizontal, face up (pitch -90, head toward -X, legs toward +X), arms straight up to the bar.

def _lever(legs, hp=0.0):
    # Open the shoulder angle progressively as leg mass moves away from the bar.
    length = legs['ankle_l_rel'][0]
    reach = .22 if length < .2 else (.29 if length < .6 else .37)
    height = WRIST_BAR-math.sqrt(.569**2-reach**2-.07**2)
    return base_pose(pelvis=[.425-reach,0,height],p1=-90,p2=-90,hp=hp,
                     **_hands(), **legs)


def _tuck_legs(x=0.10, z=0.42):
    # Knees pulled toward the chest (chest side is up): thighs fold up and toward the head, shins fold back.
    return dict(ankle_l_rel=[x, 0.02, z], ankle_r_rel=[x, -0.02, z],
                knee_l=[-1, 0, 1], knee_r=[-1, 0, 1], foot_l=[1, 0, 0.3], foot_r=[1, 0, 0.3])


def front_lever_tuck():
    a = _lever(_tuck_legs(z=0.42))
    b = _lever(_tuck_legs(z=0.40))
    return dict(seconds=3.0, keys=rep(a, b), cam_az=35, cam_el=20, props=[_bar()])


def front_lever_adv_tuck():
    # Hips more open than the tuck: thighs about 90 degrees from the body, shins horizontal.
    a = _lever(dict(ankle_l_rel=[0.43, 0.02, 0.44], ankle_r_rel=[0.43, -0.02, 0.44],
                    knee_l=[-1, 0, 1], knee_r=[-1, 0, 1], foot_l=[1, 0, 0], foot_r=[1, 0, 0]))
    b = _lever(dict(ankle_l_rel=[0.43, 0.02, 0.42], ankle_r_rel=[0.43, -0.02, 0.42],
                    knee_l=[-1, 0, 1], knee_r=[-1, 0, 1], foot_l=[1, 0, 0], foot_r=[1, 0, 0]))
    return dict(seconds=3.0, keys=rep(a, b), cam_az=35, cam_el=20, props=[_bar()])


def front_lever_straddle():
    # Legs straight and apart, body horizontal.
    a = _lever(dict(ankle_l_rel=[0.80, 0.33, 0.0], ankle_r_rel=[0.80, -0.33, 0.0],
                    knee_l=[-1, 0, 0], knee_r=[-1, 0, 0], foot_l=[1, 0.25, 0], foot_r=[1, -0.25, 0]))
    b = _lever(dict(ankle_l_rel=[0.80, 0.31, 0.0], ankle_r_rel=[0.80, -0.31, 0.0],
                    knee_l=[-1, 0, 0], knee_r=[-1, 0, 0], foot_l=[1, 0.25, 0], foot_r=[1, -0.25, 0]))
    return dict(seconds=3.0, keys=rep(a, b), cam_az=35, cam_el=20, props=[_bar()])


# --- rows (low bar at z 1.00, body under it, heels on the floor) --------------

def _ankles(ax, az, sy=0.0):
    return [ax, sy + 0.10, az], [ax, sy - 0.10, az]


def _ang(a):
    return math.radians(a), (math.cos(math.radians(a)), math.sin(math.radians(a)))


def _S_from_ankle(ankle, ang):
    """Shoulder (x, z) of a straight body: 1.365 m from the ankle along the body line at `ang` degrees."""
    _, (wx, wz) = _ang(ang)
    return ankle[0] - 1.365 * wx, ankle[1] - 1.365 * wz


def _S_from_knee(knee, ang):
    """Shoulder (x, z) when the body line ends at the knee (0.94 m from the shoulder)."""
    _, (wx, wz) = _ang(ang)
    return knee[0] - 0.94 * wx, knee[1] - 0.94 * wz


def _row_pose(S, ang, ankles, grip=0.18, wrists=None, sy=0.0, wz=WRIST_ROW):
    """Body from the shoulders S (x, z) along the line at `ang` (deg, negative = feet lower); pitch p = -90 - ang."""
    _, (wx, wz_) = _ang(ang)
    pelvis = [S[0] + 0.47 * wx, sy, S[1] + 0.47 * wz_]
    p = -90.0 - ang
    if wrists is None:
        wrists = [[-0.045, grip, wz], [-0.045, -grip, wz]]
    (al, ar) = ankles
    return base_pose(pelvis=pelvis, p1=p, p2=p, hp=0.0,
                     wrist_l=wrists[0], wrist_r=wrists[1],
                     palm_l=[1, 0, 0], palm_r=[1, 0, 0], hand_l=[0, 0, 1], hand_r=[0, 0, 1],
                     grip_l=0.95, grip_r=0.95,
                     elbow_l=[0.0, 1.0, -0.6], elbow_r=[0.0, -1.0, -0.6],
                     ankle_l=al, ankle_r=ar, knee_l=[0, 0, 1], knee_r=[0, 0, 1],
                     foot_l=[1, 0, 0], foot_r=[1, 0, 0])


def _heel_row(archer):
    # The low bar meets the rib cage, not the face. Solve the hang angle
    # from straight-arm reach and finish one chest radius below the bar.
    grip = .54 if archer else .27
    lateral = grip - .18
    ax, az = .88, .095
    length = .8698 + .50
    d = math.hypot(ax + .045, WRIST_ROW - az)
    hang = math.atan2(WRIST_ROW - az, ax + .045) - math.acos(
        (length ** 2 + d ** 2 + lateral ** 2 - .5698 ** 2) / (2 * length * d))
    top = math.atan2(LOW_Z - az, ax) - math.asin(.133 / math.hypot(ax, LOW_Z - az))
    ankles = ([ax, .09, az], [ax, -.09, az])

    def pose(q):
        a = hang + (top - hang) * q
        # Both heels stay fixed. Shorten the sagittal projection as the
        # pelvis shifts right until the assisting wrist is one arm away.
        shift = 0
        for _ in range(8 if archer else 1):
            radius = .50 + math.sqrt(.8698 ** 2 - shift ** 2)
            shoulder = (ax - radius * math.cos(a), az + radius * math.sin(a))
            if archer:
                planar = math.hypot(shoulder[0] + .045, WRIST_ROW - shoulder[1])
                shift = math.sqrt(.5698 ** 2 - planar ** 2) - lateral
        k = _row_pose(shoulder, -math.degrees(a), ankles, grip=grip, sy=-shift)
        # Dorsiflex about the heels rather than lying on pointed feet.
        k.update(foot_l=[.48, 0, .88], foot_r=[.48, 0, .88],
                 elbow_l=[-.3, 1, -.8], elbow_r=[-.3, -1, -.8])
        return k
    keys = dense(pose, rep(dict(q=0), dict(q=1), hold_top=.05, down_end=.40), 96)
    return dict(seconds=4, keys=keys, cam_az=-38 if archer else 20, cam_el=19, props=[_bar(LOW_Z)])


def inverted_row_wide():
    return _heel_row(False)


def _planted_row(mode):
    from motion_constraints import bisect_target
    from poses import dense, both
    bent = mode == 'bent'
    lift = .79 if mode == 'raised' else 0
    # Solve full extension from the same fixed support used for sternum contact.
    radius = .94 if bent else 1.368
    z = .51 if bent else .08+lift
    high = .91 if not lift else .88
    top = math.degrees(math.asin((z-high)/radius))
    x = radius*math.cos(math.radians(top)) - (.085 if not lift else .045)
    def shoulder(angle):
        _, (c,s) = _ang(angle)
        return x-radius*c,z-radius*s
    def span(angle):
        sx,sz = shoulder(angle)
        return math.hypot(sx+.045,sz-WRIST_ROW,.17)
    bottom = bisect_target(span,top,top+49,.569)
    def key(ang):
        k = _row_pose(shoulder(ang),ang,_ankles(x,.08+lift),grip=.35)
        k.update(**both(elbow=[.55,.45,-1]))
        if lift:  # heels on the box, toes up: a foot in line with the shin has no clear up side and rolls over
            k.update(**both(foot=[.25,0,1]))
        k['head_detail'] = 1
        return k
    phases = rep(dict(ang=bottom),dict(ang=top),down_end=.42)
    props = [_bar(LOW_Z)]
    if lift:
        props.append(dict(kind='box',center=[x+.125,0,lift/2],size=[.33,.60,lift]))
    return dict(seconds=3.6,keys=dense(key,phases,86),cam_az=16,cam_el=11,props=props)


def inverted_row_bent_knees():
    return _planted_row('bent')


def inverted_row_feet_elevated():
    return _planted_row('raised')


def archer_row():
    return _heel_row(True)


def towel_door_row():
    from motion_constraints import bisect_target
    from poses import dense, both
    anchor = [.60,0,1.10]
    props = [dict(kind='box',center=[.70,0,1.03],size=[.05,.72,2.06]),
             dict(kind='rod',a=[.675,0,1.10],b=anchor,r=.025)]
    for side in 'lr':
        props.append(dict(kind='rod',a=anchor,b=pt('wrist_'+side),r=.021))
    def span(a):
        t = math.radians(a)
        return math.hypot(.42-1.368*math.cos(t)-.14,.08+1.368*math.sin(t)-1.29,.03)
    low = bisect_target(span,40,69,.569)
    def key(a):
        t = math.radians(a)
        pelvis = [.42-.898*math.cos(t),0,.08+.898*math.sin(t)]
        return base_pose(pelvis=pelvis,p1=a-90,p2=a-90,
            **both(ankle=[.42,.10,.08],foot=[1,0,0],knee=[1,0,0],wrist=[.14,.21,1.29],
                   elbow=[-1,.35,-1],hand=[1,0,-.4],palm=[0,-1,0],grip=.95))
    keys = dense(key,rep(dict(a=low),dict(a=71),down_end=.42),96)
    return dict(seconds=4,keys=keys,cam_az=-17,cam_el=10,props=props)


def kettlebell_one_arm_row():
    # Left hand and left knee on a bench (shin lying along it); right (near) arm pulls the kettlebell to the hip.
    bench = dict(kind="box", center=[-.13, .12, .225], size=[.89, .25, .45])
    # The renderer puts the crossbar 2 cm below the weight origin, at 45% of hand length.
    kb = dict(kind="weight", type="kettlebell", joint="wrist_r", off=[.031, 0, .020])
    # Join both ends of the crossbar to the bell, all following the same vertical fist.
    cheeks = [dict(kind="rod", a=pt("wrist_r", (.031, y, -.0765)),
                   b=pt("wrist_r", (.031, y, -.162)), r=.014) for y in (-.06, .06)]

    def key(right_wrist):
        return base_pose(pelvis=[-0.05, 0.0, 0.92], p1=90.0, p2=90.0, hp=0.0,
                         ankle_l=[-0.46, 0.10, 0.50], ankle_r=[0.12, -0.12, 0.08],
                         knee_l=[1, 0, -1], knee_r=[1, 0, 0], foot_l=[-1, 0, 0], foot_r=[1, 0, 0],
                         wrist_l=[0.10, 0.12, 0.485], wrist_r=right_wrist,
                         palm_l=[0, 0, -1], palm_r=[1, 0, 0], hand_l=[1, 0, 0], hand_r=[0, 0, -1],
                         grip_l=0.1, grip_r=0.9, elbow_l=[0.0, 1.0, 0.0], elbow_r=[-1.0, -.20, .60])

    top = key([0.18, -0.32, 0.84])
    bottom = key([0.42, -0.27, 0.36])
    return dict(seconds=3.0, keys=rep(bottom, top, down_end=.4), cam_az=25, cam_el=10, props=[bench, kb, *cheeks])


def row_band():
    # Seated, legs straight; band anchored in front at hand height, pulled to the lower ribs.
    anchor = [1.10, 0.0, 0.58]
    legs = dict(ankle_l=[0.845, 0.10, 0.08], ankle_r=[0.845, -0.10, 0.08],
                knee_l=[0, 0, 1], knee_r=[0, 0, 1], foot_l=[1, 0, 0], foot_r=[1, 0, 0])

    def key(wl, wr, elbow):
        return base_pose(pelvis=[-0.02, 0.0, 0.11], p1=0.0, p2=0.0, hp=0.0,
                         wrist_l=wl, wrist_r=wr, palm_l=[0, -1, 0], palm_r=[0, 1, 0],
                         hand_l=[1, 0, 0], hand_r=[1, 0, 0], grip_l=1., grip_r=1.,
                         elbow_l=elbow, elbow_r=[elbow[0], -elbow[1], elbow[2]], **legs)

    extended = key([0.55, 0.18, 0.58], [0.55, -0.18, 0.58], [0.0, 1.0, 0.0])
    pulled = key([0.10, 0.20, 0.36], [0.10, -0.20, 0.36], [-1.0, 1.0, 0.0])
    props = [dict(kind='box', center=[1.13, 0, .38], size=[.06, .06, .76])]
    for side, sign in (('l', 1), ('r', -1)):
        grip = pt('wrist_' + side, (.076, -.03*sign, 0))
        props.append(dict(kind='rod', a=anchor, b=grip, r=.008))
        props.append(dict(kind='rod', a=pt('wrist_' + side, (.076, -.03*sign, -.057)),
                          b=pt('wrist_' + side, (.076, -.03*sign, .057)), r=.013))
    return dict(seconds=3.0, keys=rep(extended, pulled), cam_az=30, cam_el=10, props=props)


EXERCISES = {
    "pullup-band-assisted": pullup_band_assisted,
    "pullup-chest-to-bar": pullup_chest_to_bar,
    "muscle-up-bar": muscle_up_bar,
    "front-lever-tuck": front_lever_tuck,
    "front-lever-adv-tuck": front_lever_adv_tuck,
    "front-lever-straddle": front_lever_straddle,
    "dead-hang": dead_hang,
    "german-hang": german_hang,
    "scapular-pull": scapular_pull,
    "arch-hang": arch_hang,
    "pullup-negative": pullup_negative,
    "flexed-arm-hang": flexed_arm_hang,
    "chair-assisted-pullup": chair_assisted_pullup,
    "chinup-full": chinup_full,
    "row-band": row_band,
    "inverted-row-bent-knees": inverted_row_bent_knees,
    "inverted-row-wide": inverted_row_wide,
    "inverted-row-feet-elevated": inverted_row_feet_elevated,
    "archer-row": archer_row,
    "towel-door-row": towel_door_row,
    "kettlebell-one-arm-row": kettlebell_one_arm_row,
}