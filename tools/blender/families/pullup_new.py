"""Nineteen R8 pull-up, hang, transition and pullover poses."""
import math
from poses import base_pose, pt, rep, dense

BAR_Z = 2.30
HANG_Z = BAR_Z - 0.065


def _bar(z=BAR_Z):
    return dict(kind="bar", z=z, half=0.72, r=0.017)


def _hands(grip=0.24, x=-0.045, z=HANG_Z, wide=None, palms=(1,0,0), hand=(0,0,1), grips=(0.95,0.95),
           left=None, right=None, elbows=((0.25,1,-0.2),(0.25,-1,-0.2))):
    yl = grip if wide is None else wide
    yr = -grip if wide is None else -wide
    l = left or [x,yl,z]
    r = right or [x,yr,z]
    return dict(wrist_l=list(l),wrist_r=list(r),palm_l=list(palms),palm_r=list(palms),
                hand_l=list(hand),hand_r=list(hand),grip_l=grips[0],grip_r=grips[1],
                elbow_l=list(elbows[0]),elbow_r=list(elbows[1]))


def _legs(fwd=0.04, tuck=0.0, wide=0.01):
    # Free hanging legs; tuck shortens the knees and raises the ankles.
    z = -0.865 + tuck
    return dict(ankle_l_rel=[fwd,-wide,z],ankle_r_rel=[fwd,wide,z],
                knee_l=[1,0,0.25 if tuck else 0],knee_r=[1,0,-0.25 if tuck else 0],
                foot_l=[0.4,0,-1],foot_r=[0.4,0,-1])


def _pose(pz=1.205, px=-0.04, py=0, p1=-3, p2=-6, hands=None, legs=None, **kw):
    f={}
    f.update(hands or _hands())
    f.update(legs or _legs())
    f.update(kw)
    return base_pose(pelvis=[px,py,pz],p1=p1,p2=p2,hp=-4,**f)


def _hang(**kw): return _pose(**kw)


def _top(pz=1.62, px=-0.04, py=0, p1=-2, p2=-8, hands=None, legs=None, **kw):
    return _pose(pz,px,py,p1,p2,hands or _hands(),legs or _legs(),**kw)


def _rep(bottom, top, seconds=3.0, props=None, **kw):
    return dict(seconds=seconds,keys=rep(bottom,top),cam_az=35,cam_el=10,props=props or [_bar()],**kw)


def pullup_jumping():
    from families.pull_row import _hands as grip, _pose as pose, _bar as bar
    from poses import both, dense
    hands = grip(wz=1.865,grip=.30,elbow=(-.3,.55,-1))
    def key(d):
        z = .842+.526*d
        legs = both(ankle=[.01,.10,max(.08,z-.879)],knee=[1,0,0],foot=[1,0,0])
        return pose(z,-.04-.035*d,-3-4*d,-6-6*d,hands,legs)
    phases = [(0,0),(.08,0),(.24,1),(.31,1),(.97,0)]
    return dict(seconds=5,keys=dense(key,[(t,dict(d=d)) for t,d in phases],120),
                cam_az=26,cam_el=8,props=[bar(1.93)])


def _strict(z, x=-.115, pitch=-6, legs=None, towel=False):
    hands = _hands(elbows=((-1,.45,-1),(-1,-.45,-1)))
    if towel:
        hands.update(wrist_l=[-.065,.365,1.94], hand_l=[1,0,0],
                     palm_l=[0,1,0], grip_l=.92)
    return _pose(z,x,0,pitch,pitch,hands,legs)


def pullup_partial():
    # 40.4 cm shoulder-wrist distance gives a right angle at the elbow.
    return _rep(_strict(1.78), _strict(1.389))


def pullup_false_grip_hang():
    # Heel rests just above the rail, fingers folded down the far side.
    hands = _hands(x=-.037, z=BAR_Z+.036, palms=(0,0,-1), hand=(1,0,0))
    a = _hang(pz=1.305, px=-.025, p1=-4, p2=-6, hands=hands)
    b = _hang(pz=1.31, px=-.025, p1=-4, p2=-6, hands=hands)
    return dict(seconds=3, keys=rep(a,b), cam_az=19, cam_el=5, props=[_bar()])


def pullup_sternum():
    return _rep(_strict(1.214), _strict(1.935,.045,-25), 3.8)


def _turnover(negative):
    # Describe the shoulder path relative to the rail. Roll the wrist around
    # the same contact, rather than blending two grips through the wood.
    from poses import sample_continuous

    hang = (-.085, -.569, -3, 0, 4)
    hollow = (-.195, -.544, -8, 0, 21)
    arch = (.083, -.55, 10, 0, -16)
    pull = (-.30, -.24, -19, 12, 25)
    high = (-.19, .08, -24, 32, 23)
    over = (-.035, .25, 26, 62, 15)
    dip = (.085, .385, 28, 87, 7)
    lock = (-.066, .630, 7, 110, 0)
    if negative:
        phases = [(0, lock), (.06, lock), (.24, dip), (.34, over),
                  (.47, high), (.61, pull), (.79, hang), (.82, hang),
                  (.86, pull), (.90, high), (.92, over), (.95, dip), (1, lock)]
    else:
        phases = [(0, hang), (.10, arch), (.21, hollow), (.29, pull),
                  (.36, high), (.41, over), (.47, dip), (.58, lock),
                  (.66, lock), (.75, dip), (.81, over), (.86, high), (.92, pull), (1, hang)]
    seconds = 8 if negative else 5
    path = [(t, dict(v=list(v))) for t, v in phases]
    keys = []
    for i in range(seconds*24+1):
        t = i/(seconds*24)
        x, z, pitch, roll, lift = sample_continuous(path, t)['v']
        a, b, c = map(math.radians, (pitch, roll, lift))
        u, v = math.sin(b), math.cos(b)
        hands = _hands(x=-.045*v-.065*u, z=BAR_Z+.045*u-.065*v,
                       palms=(v,0,-u), hand=(u,0,v),
                       elbows=((-1,.47,-.65),(-1,-.47,-.65)))
        legs = _legs(.869*math.sin(c), .865-.869*math.cos(c))
        keys.append((t, _pose(BAR_Z+z-.47*math.cos(a), x-.47*math.sin(a),
                              0, pitch, pitch, hands, legs)))
    return dict(seconds=seconds, keys=keys, interpolation='continuous',
                props=[_bar()], cam_az=18, cam_el=7,
                bar_grip=dict(z=BAR_Z, r=.017, rotate_with_hand=True))


def muscle_up_negative():
    return _turnover(True)


def muscle_up_kipping():
    return _turnover(False)


def pullup_l_sit():
    from poses import both
    legs = both(ankle_rel=[.869,0,0], knee=[0,0,1], foot=[1,0,0])
    return _rep(_strict(1.214,legs=legs), _strict(1.797,-.085,legs=legs), 3.8)


def _wide(shift, height):
    hands = _hands(wide=.46, elbows=((-.45,.15,-1),(-.45,-.15,-1)))
    return _pose(height, -.145, shift, -3, -6, hands)


def pullup_archer():
    return dict(seconds=3.8, keys=rep(_wide(0,1.293), _wide(-.27,1.78)),
                cam_az=63, cam_el=7, props=[_bar()])


def pullup_typewriter():
    hang, center = _wide(0,1.293), _wide(0,1.78)
    right, left = _wide(-.27,1.78), _wide(.27,1.78)
    return dict(seconds=6, keys=[(0,hang),(.05,hang),(.25,center),(.38,right),
                                 (.42,right),(.65,left),(.69,left),(.80,center)],
                cam_az=70, cam_el=6, props=[_bar()])


def pullup_uneven():
    towel = dict(kind='rod', a=[0,.405,BAR_Z], b=[0,.405,1.81], r=.022)
    return _rep(_strict(1.214,towel=True), _strict(1.78,towel=True), 3.8, [_bar(),towel])


def _single(z, helper='free'):
    # Center the working hand over the suspended body, not outside the hip.
    hands = _hands(right=[-.045,-.045,HANG_Z], elbows=((-1,.5,-1),(-.6,-.25,-1)))
    if helper == 'free':
        del hands['wrist_l']
        hands.update(wrist_l_rel=[.055,.11,-.54], hand_l=[0,0,-1],
                     palm_l=[0,-1,0], grip_l=.12)
    elif helper == 'wrist':
        hands.update(wrist_l=[-.045,.046,HANG_Z-.048], hand_l=[0,-1,0],
                     palm_l=[0,0,1], grip_l=.72)
    elif helper == 'reach':
        hands.update(wrist_l=[-.16,.32,2.02], grip_l=.15)
    return _pose(z,-.11-.045*(z-1.23)/.55,0,-3,-6,hands)


def pullup_one_arm_flex_hang():
    return dict(seconds=3, keys=rep(_single(1.78),_single(1.771)),
                cam_az=54, cam_el=6, props=[_bar()])


def pullup_one_arm_assisted():
    clip = _rep(_single(1.226,'wrist'), _single(1.78,'wrist'), 3.8)
    clip['cam_az'] = 60
    return clip


def pullup_one_arm_negative():
    # Regrip at the bottom for a two-arm reset; no fast loop jump.
    top, low = _single(1.78,'both'), _single(1.226,'both')
    def ready(z):
        k = _single(z, 'reach')
        k['wrist_l'] = [-.125,.3,z+.28]
        k.update(hand_l=[.9,0,.1], palm_l=[0,-1,0])
        return k
    def free(z):
        k = ready(z)
        k['wrist_l'] = [-.11,.3,z-.07]
        k['hand_l'] = [0,0,-1]
        return k
    return dict(seconds=10, keys=[(0,top),(.05,ready(1.78)),(.1,free(1.78)),
                (.74,free(1.226)),(.79,ready(1.226)),(.84,low),(.98,top)],
                cam_az=55,cam_el=8,props=[_bar()])


def pullup_one_arm():
    clip = _rep(_single(1.226), _single(1.78), 4)
    clip['cam_az'] = 55
    return clip


def pullup_commando():
    # Face down the rail. Opposed palms; the head changes sides only below it.
    def key(x, z):
        hands = _hands(left=[-.045,.074,HANG_Z], right=[.045,-.074,HANG_Z],
                       elbows=((-1,-.35,-1),(1,-.35,-1)))
        hands['palm_r'] = [-1,0,0]
        legs = _legs(0)
        for s in 'lr':
            legs['foot_'+s] = [0,.5,-1]
            legs['knee_'+s] = [0,1,0]
        return _pose(z,x,-.15*(z-1.22)/.56,-2,-3,hands,legs,yaw=90)

    hang = key(0,1.22)
    return dict(seconds=5.8, keys=[(0,hang),(.12,key(.16,1.45)),(.22,key(.17,1.78)),
                (.27,key(.17,1.78)),(.38,key(.16,1.45)),(.5,hang),
                (.62,key(-.16,1.45)),(.72,key(-.17,1.78)),(.77,key(-.17,1.78)),
                (.88,key(-.16,1.45))], cam_az=-24,cam_el=8,props=[_bar()])


def _swing_pose(q):
    # Positive phase is hollow. Move the shoulders behind the rail as
    # the straight legs sweep forward; preserve the shoulder-wrist radius.
    a, b = math.radians(-10*q), math.radians(19*q)
    x = -.045-.15*q
    z = HANG_Z-math.sqrt(.568**2-(.15*q)**2)
    legs = _legs(.869*math.sin(b), .865-.869*math.cos(b))
    return _pose(z-.47*math.cos(a), x-.47*math.sin(a), 0, -10*q, -10*q,
                 _hands(grip=.18, elbows=((-1,.45,-1),(-1,-.45,-1))), legs)


def pullup_kip_swing():
    keys = [(i/72,_swing_pose(math.cos(math.tau*i/72))) for i in range(72)]
    return dict(seconds=3,keys=keys,cam_az=15,cam_el=6,props=[_bar()])


def pullup_kipping():
    hang, arch, hollow = map(_swing_pose, (0,-1,1))
    top = _pose(1.785,-.105,0,-7,-7,_hands(grip=.18, elbows=((-1,.45,-1),(-1,-.45,-1))))
    away = _pose(1.49,-.23,0,-10,-10,_hands(grip=.18, elbows=((-1,.45,-1),(-1,-.45,-1))))
    keys = [(0,hang),(.14,arch),(.28,_swing_pose(0)),(.41,hollow),
            (.56,top),(.61,top),(.74,away),(.87,hollow),(1,hang)]
    return dict(seconds=3.6,keys=keys,interpolation='continuous',cam_az=17,cam_el=6,props=[_bar()])


def pullup_pullover_jumping():
    from bar_pullover import pose
    from poses import both

    z = 1.4
    def standing(height):
        return base_pose(pelvis=[-.31,0,height], p1=0, p2=0,
                         **_hands(z=z-.065, elbows=((-1,.3,-1),(-1,-.3,-1))),
                         **both(ankle=[-.27,.09,.08], knee=[1,0,0], foot=[1,0,0]))

    def orbit(q):
        k = pose(q)
        k['pelvis'][2] -= BAR_Z-z
        for s in 'lr':
            k['wrist_'+s][2] -= BAR_Z-z
            a = math.radians(k['p1'])
            dx, _, dz = k.pop('ankle_'+s+'_rel')
            k['ankle_'+s] = [k['pelvis'][0]-.03*math.sin(a)+dx,
                             .09 if s=='l' else -.09,
                             k['pelvis'][2]-.03*math.cos(a)+dz]
        return k

    # Join the tangent hip roll after the jump, before inversion. Unwrap
    # the same path slowly on the way down, landing on the planted feet.
    def airborne(height, dx, dz, pitch):
        k = standing(height)
        k.update(p1=pitch, p2=pitch)
        for s in 'lr':
            k['ankle_'+s][0] = -.31+dx
            k['ankle_'+s][2] = height-.03+dz
        return k

    start, dip = standing(.977), standing(.80)
    kick = airborne(1.01, .48, -.62, -12)
    path = [(0,start), (.055,dip), (.095,start), (.13,kick)]
    for i in range(61):
        u = i/60
        path.append((.17+.30*u, orbit(.23+.77*u)))
    for i in range(61):
        u = i/60
        path.append((.54+.34*u, orbit(1-.77*u)))
    path.extend([(.915,kick), (.94,start), (.965,dip), (1,start)])
    return dict(seconds=7, keys=path, interpolation='continuous',
                cam_az=20, cam_el=8, props=[_bar(z)],
                bar_grip=dict(z=z, r=.017, rotate_with_hand=True))


def pullup_pullover():
    from bar_pullover import specification
    return specification()


EXERCISES={
    "pullup-jumping":pullup_jumping,
    "pullup-partial":pullup_partial,
    "pullup-false-grip-hang":pullup_false_grip_hang,
    "pullup-sternum":pullup_sternum,
    "muscle-up-negative":muscle_up_negative,
    "muscle-up-kipping":muscle_up_kipping,
    "pullup-l-sit":pullup_l_sit,
    "pullup-archer":pullup_archer,
    "pullup-typewriter":pullup_typewriter,
    "pullup-uneven":pullup_uneven,
    "pullup-one-arm-flex-hang":pullup_one_arm_flex_hang,
    "pullup-one-arm-assisted":pullup_one_arm_assisted,
    "pullup-one-arm-negative":pullup_one_arm_negative,
    "pullup-one-arm":pullup_one_arm,
    "pullup-commando":pullup_commando,
    "pullup-kip-swing":pullup_kip_swing,
    "pullup-kipping":pullup_kipping,
    "pullup-pullover-jumping":pullup_pullover_jumping,
    "pullup-pullover":pullup_pullover,
}