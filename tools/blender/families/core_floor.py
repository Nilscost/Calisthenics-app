"""Floor-based core exercises for R8."""

import math

from poses import base_pose, both, rep, dense, pt

L_SH = 0.47


def _c(a):
    return math.cos(math.radians(a))


def _s(a):
    return math.sin(math.radians(a))


def _forearm_pose(shift):
    # Pivot over stationary elbows and slide the feet with the body.
    z = .045+math.sqrt(.30**2-shift**2)
    a = math.asin((z-.24)/1.3699)
    x = shift-1.3699*math.cos(a)
    pitch = 90-math.degrees(a)
    return base_pose(pelvis=[shift-.47*math.cos(a), 0, z-.47*math.sin(a)],
                     p1=pitch, p2=pitch, hp=0,
                     **both(wrist=[.27, .18, .045], elbow=[-shift, 0, .045-z],
                            hand=[1, 0, 0], palm=[0, 0, -1], grip=0,
                            ankle=[x, .09, .24], knee=[0, 0, -1], foot=[0, 0, -1]))


def _reach_pose(kneeling, right=0., left=0., arms=True, legs=True, breath=0.):
    # A slight incline keeps wrists and knees stacked despite the rig's
    # longer arms. Rotate extended arms rather than blending wrist targets.
    hip_z = .49 if kneeling else .22+.8698*(.6048-.22)/1.3698
    a = math.asin((.6048-hip_z)/.50)
    hip_x = -.15
    px = hip_x+.03*math.cos(a)
    pz = hip_z+.03*math.sin(a)
    sx = hip_x+.50*math.cos(a)
    pitch = 90-math.degrees(a)
    k = base_pose(pelvis=[px, 0, pz], p1=pitch, p2=pitch, hp=breath)
    for side, sign, arm, leg in (('r', -1, right, left), ('l', 1, left, right)):
        q = arm if arms else 0.
        u = leg if legs else 0.
        angle = math.pi*q/2
        del k['wrist_'+side+'_rel']
        k['wrist_'+side] = [sx+.5698*math.sin(angle), sign*.18, .6048-.5698*math.cos(angle)]
        k['elbow_'+side] = [-1, sign*.35, -.2]
        k['hand_'+side] = [1, 0, 0]
        k['palm_'+side] = [0, -sign*math.sin(angle), -math.cos(angle)]
        k['grip_'+side] = 0.
        k['knee_'+side] = [0, 0, -1]
        if kneeling:
            # Sweep the heel back near the ground before lifting to hip height.
            t = math.pi*(1-u)/2
            z = .08+(hip_z-.08)*u**2
            dz = z-hip_z+.44*math.sin(t)
            x = hip_x-.44*math.cos(t)-math.sqrt(.4299**2-dz**2)
            k['foot_'+side] = [-1, 0, -.35*u]
        else:
            x = hip_x-.8698*math.cos(a*(1-u))
            z = hip_z-.8698*math.sin(a*(1-u))
            k['foot_'+side] = [-u, 0, -1+.65*u]
        k['ankle_'+side] = [x, sign*.09, z]
    return k


def _alternate(kneeling, pause, arms=True, legs=True):
    half = 2.+pause
    phases = []
    for start, side in ((0, 'right'), (half, 'left')):
        for t, q in ((0, 0), (.1, 0), (1, 1), (1+pause, 1), (1.9+pause, 0)):
            values = dict(right=0, left=0)
            values[side] = q
            phases.append(((start+t)/(2*half), values))
    def pose(right, left):
        return _reach_pose(kneeling, right, left, arms, legs)
    return dict(seconds=2*half, keys=dense(pose, phases, round(48*half)), cam_az=24, cam_el=16, props=[])


def plank_contralateral():
    return dict(seconds=3., keys=rep(_reach_pose(False, 1), _reach_pose(False, 1, breath=2)),
                cam_az=26, cam_el=16, props=[])


def plank_arm_leg_reach():
    return _alternate(False, 1.)


def body_saw():
    phases = [(0, dict(shift=.02)), (.48, dict(shift=-.145)),
              (.56, dict(shift=-.145)), (.97, dict(shift=.02))]
    pads = [dict(kind='rod', a=pt('toe_'+s, (-.08, y, -.025)),
                 b=pt('toe_'+s, (.08, y, -.025)), r=.015)
            for s in 'lr' for y in (-.05, -.025, 0, .025, .05)]
    return dict(seconds=4., keys=dense(_forearm_pose, phases, 96), cam_az=24, cam_el=13, props=pads)


def _sit_pose(pitch, ankle_l, ankle_r, bump=0.0, wrist_y=0.18):
    # Hands press directly into the floor at each hip; straight torso sits just off floor.
    pz=0.60 - L_SH*_c(pitch) + bump
    sx=L_SH*_s(pitch)
    k=dict(pelvis=[0,0,pz],p1=pitch,p2=pitch,hp=0,
           wrist_l=[sx,wrist_y,0.035],wrist_r=[sx,-wrist_y,0.035],
           elbow_l=[-1,0.2,0],elbow_r=[-1,-0.2,0],hand_l=[1,0,0],hand_r=[1,0,0],
           palm_l=[0,0,-1],palm_r=[0,0,-1],grip_l=0,grip_r=0)
    for side,ankle in (("l",ankle_l),("r",ankle_r)):
        kind,v,pole=ankle
        k["ankle_"+side+("_rel" if kind=="rel" else "")]=list(v)
        k["knee_"+side]=list(pole)
        k["foot_"+side]=[1,0,0]
    return base_pose(**k)


def _straight_legs(y_l=0.0,y_r=0.0,z=0.0):
    return (("rel",[0.84,y_l,z],[0,0,1]),("rel",[0.84,y_r,z],[0,0,1]))


def l_sit_compression_lift():
    def seated(heel_z):
        # Seated pike: hips stay close to the floor while hands press beside knees.
        pz=0.13
        hip_z=pz-0.03*math.cos(math.radians(35))
        relz=heel_z-hip_z
        return base_pose(pelvis=[0,0,pz],p1=35,p2=35,hp=0,
                         wrist_l=[0.46,0.18,0.035],wrist_r=[0.46,-0.18,0.035],
                         elbow_l=[-1,0.2,0],elbow_r=[-1,-0.2,0],
                         hand_l=[1,0,0],hand_r=[1,0,0],palm_l=[0,0,-1],palm_r=[0,0,-1],
                         ankle_l_rel=[math.sqrt(max(0.0,0.869**2-relz**2-.035**2)),-.035,relz],
                         ankle_r_rel=[math.sqrt(max(0.0,0.869**2-relz**2-.035**2)), .035,relz],
                         knee_l=[0,0,1],knee_r=[0,0,1],foot_l=[1,0,0],foot_r=[1,0,0])
    down=seated(0.065)
    up=seated(0.25)
    return dict(seconds=3.5,keys=rep(down,up,hold_top=0.12,down_end=0.50,hold_bottom=0.10),cam_az=30,cam_el=18,props=[])


def l_sit_straddle():
    def press(q):
        dz = -.015+.075*q
        x = math.sqrt(.869**2-.735**2-dz**2)
        return _sit_pose(22, ('rel',[x,.735,dz],[0,0,1]),
                         ('rel',[x,-.735,dz],[0,0,1]), bump=-.057+.060*q,
                         wrist_y=.155)
    return dict(seconds=3.8,keys=rep(press(0),press(1),down_end=.32,hold_bottom=.45),
                cam_az=60,cam_el=16,props=[])


def _wheel_prop(handle=True):
    # The renderer has no animated plate. Ten joint-attached rim rods make a
    # segmented wheel whose centre and handle follow the working hands.
    ring=[]
    n=10
    for i in range(n):
        a=2*math.pi*i/n
        b=2*math.pi*(i+1)/n
        pa=(0.09*math.cos(a),0.18, -0.03+0.09*math.sin(a))
        pb=(0.09*math.cos(b),0.18, -0.03+0.09*math.sin(b))
        ring.append(dict(kind="rod",a=pt("wrist_r",pa),b=pt("wrist_r",pb),r=0.012))
    if handle:
        ring.append(dict(kind="rod",a=pt("wrist_l"),b=pt("wrist_r"),r=0.017))
    return ring


def _reach_wrist(pelvis,pitch,side,pitch2=None):
    # Place the hands close to full arm reach while keeping them on the wheel.
    p1=math.radians(pitch)
    p2=math.radians(pitch if pitch2 is None else pitch2)
    shoulder_x=pelvis[0]+0.24*math.sin(p1)+0.23*math.sin(p2)
    shoulder_z=pelvis[2]+0.24*math.cos(p1)+0.23*math.cos(p2)
    dz=shoulder_z-0.12
    dx=math.sqrt(max(0.0,0.566**2-dz**2-0.01**2))
    return [shoulder_x+dx,side*0.17,0.12]


def _kneeling_rollout(s):
    # Knees and feet stay anchored while the hip traces the full controlled arc.
    q=math.radians(80-72*s)
    p=75+7*s
    pr=math.radians(p)
    hip=[0.44*math.cos(q),0,0.05+0.44*math.sin(q)]
    pelvis=[hip[0]+0.03*math.sin(pr),0,hip[2]+0.03*math.cos(pr)]
    wl=_reach_wrist(pelvis,p,1)
    wr=_reach_wrist(pelvis,p,-1)
    return base_pose(pelvis=pelvis,p1=p,p2=p,hp=-8,
                     ankle_l=[-0.429,0.09,0.08],ankle_r=[-0.429,-0.09,0.08],
                     knee_l=[1,0,-1],knee_r=[1,0,-1],foot_l=[-1,0,0],foot_r=[-1,0,0],
                     wrist_l=wl,wrist_r=wr,
                     elbow_l=[0,0.5,-1],elbow_r=[0,-0.5,-1],hand_l=[1,0,0],hand_r=[1,0,0],
                     palm_l=[0,0,-1],palm_r=[0,0,-1],grip_l=0.8,grip_r=0.8)


def _rollout(style):
    # Drive both the standing and kneeling arcs from fixed toes. Angles
    # below are ankle->knee, knee->hip and hip->shoulder above horizontal.
    kneel = math.degrees(math.asin((.056-.22)/.43))
    pike = (43, 43, -17)
    long = (-2, -2, -2)
    sit = (kneel, 87, 26)
    low = (kneel, 6, 6)
    if style == 'negative':
        phases = [(0, pike), (.04, pike), (.46, long), (.56, low),
                  (.79, sit), (.83, sit), (.99, pike)]
    else:
        start = sit if style == 'knees' else pike
        end = low if style == 'knees' else (19, 19, -9) if style == 'wall' else long
        phases = [(0, start), (.07, start), (.49, end), (.59, end), (.98, start)]

    def pose(shin, thigh, back):
        x = -.8+.43*_c(shin)+.44*_c(thigh)
        z = .22+.43*_s(shin)+.44*_s(thigh)
        if style == 'negative' and thigh > 43:
            # Fold at the hip as the knees leave the mat on the reset.
            back -= 4*_s(180*(thigh-43)/44)
        sx, sz = x+.50*_c(back), z+.50*_s(back)
        # Keep the axis of the grip just below the wrists.
        wx = sx+math.sqrt(max(0, .5699**2-(sz-.15)**2))
        return base_pose(pelvis=[x+.03*_c(back), 0, z+.03*_s(back)],
                         p1=90-back, p2=90-back, hp=0,
                         **both(ankle=[-.8, .09, .22], foot=[0, 0, -1], knee=[0, 0, -1],
                                wrist=[wx, .18, .15], elbow=[0, 1, 0],
                                hand=[.92, 0, -1], palm=[-1, 0, -.92], grip=.87))

    keys = dense(pose, [(t, dict(shin=a, thigh=b, back=c)) for t, (a, b, c) in phases], 144)
    props = []
    # Twelve joint-attached segments put the bottom of the rim at z=0.
    def rim(i):
        return pt('wrist_r', (.09*_c(30*i), .18, -.048+.09*_s(30*i)))
    for i in range(12):
        props.append(dict(kind='rod', a=rim(i), b=rim(i+1), r=.012))
    props.append(dict(kind='rod', a=pt('wrist_r', (0, -.05, -.048)),
                      b=pt('wrist_l', (0, .05, -.048)), r=.017))
    if style == 'wall':
        stop = pose(*end)['wrist_r'][0]+.127
        props.append(dict(kind='box', center=[stop, 0, .55], size=[.05, .8, 1.1]))
    if style in ('knees', 'negative'):
        props.append(dict(kind='box', center=[-.4, 0, .003], size=[.55, .65, .006]))
    return dict(seconds=6. if style == 'negative' else 4., keys=keys,
                cam_az=21, cam_el=13, props=props)


def rollout_knees():
    return _rollout('knees')


def rollout_ramp():
    return _rollout('wall')


def rollout_negative():
    return _rollout('negative')


def rollout_standing():
    return _rollout('standing')


def rollout_one_arm():
    def pose(s):
        # Reserve the lateral part of thigh reach for wide, fixed knees.
        q = 80-40*s
        p = 75+4*s
        r = math.sqrt(.44**2-.13**2)
        pelvis = [r*_c(q)+.03*_s(p),0,.05+r*_s(q)+.03*_c(p)]
        wrist = _reach_wrist(pelvis,p,-1)
        return base_pose(pelvis=pelvis,p1=p,p2=p,hp=-5,
            ankle_l=[-.429,.22,.08], ankle_r=[-.429,-.22,.08],
            knee_l=[-r*_c(q),.13,-r*_s(q)], knee_r=[-r*_c(q),-.13,-r*_s(q)],
            foot_l=[-1,0,0], foot_r=[-1,0,0], wrist_r=wrist,
            wrist_l=[pelvis[0]+.06,.07,pelvis[2]+.16],
            elbow_l=[-.5,1,1], elbow_r=[0,-.5,-1],
            hand_l=[0,-1,0], hand_r=[1,0,0], palm_l=[0,0,1], palm_r=[0,0,-1],
            grip_l=0, grip_r=.85)
    timing = [(0,{'s':0}),(.5,{'s':1}),(.60,{'s':1}),(.98,{'s':0})]
    def rod(a,b,r):
        return dict(kind='rod',a=pt('wrist_r',a),b=pt('wrist_r',b),r=r)
    axle = rod((0,-.07,-.02),(0,.24,-.02),.017)
    spokes = [rod((-.09,.18,-.02),(.09,.18,-.02),.009),
              rod((0,.18,-.11),(0,.18,.07),.009)]
    rim = _wheel_prop(handle=False)
    return dict(seconds=4,keys=dense(pose,timing,steps=48),cam_az=-24,cam_el=24,
                props=rim+[axle]+spokes)


# --- dead-bug positions, all supine with pelvis and lower back at floor level --------------


def _supine(pelvis_z=0.11, head=0, **over):
    return base_pose(pelvis=[0,0,pelvis_z],p1=-90,p2=-90,hp=head,
                     hand_l=[-1,0,0],hand_r=[-1,0,0],**over)


def _tabletop():
    return dict(ankle_l_rel=[0.43,0,0.44],ankle_r_rel=[0.43,0,0.44],
                knee_l=[0.3,0,1],knee_r=[0.3,0,1],
                wrist_l_rel=[0,0.03,0.56],wrist_r_rel=[0,-0.03,0.56])


def dead_bug_brace():
    def brace(z):
        k = _supine(pelvis_z=z, ankle_l=[.38,.10,.08], ankle_r=[.38,-.10,.08],
                    knee_l=[.3,0,1], knee_r=[.3,0,1],
                    wrist_l=[.08,.30,.035], wrist_r=[.08,-.30,.035],
                    elbow_l=[0,1,-.4], elbow_r=[0,-1,-.4],
                    palm_l=[0,0,-1], palm_r=[0,0,-1])
        k['hand_l'] = k['hand_r'] = [1,0,0]
        return k
    return dict(seconds=3,keys=rep(brace(.11),brace(.105)),cam_az=28,cam_el=18,props=[])


def dead_bug_90_90():
    a=_supine(**_tabletop())
    b=_supine(pelvis_z=0.105,**_tabletop())
    return dict(seconds=3.0,keys=rep(a,b),cam_az=30,cam_el=18,props=[])


def bent_leg_raise_army():
    def key(extension):
        # Hands support the lumbar curve; the head is lifted slightly throughout.
        if extension < 0.5:
            ankle=[0.43,0,0.44]
        else:
            q=(extension-0.5)*2
            ankle=[0.43+0.437*q,0,0.44-0.46*q]
        return _supine(pelvis_z=0.11,head=18,
                       wrist_l=[-0.02,0.10,0.04],wrist_r=[-0.02,-0.10,0.04],
                       elbow_l=[-1,0.3,1],elbow_r=[-1,-0.3,1],
                       ankle_l_rel=ankle,ankle_r_rel=ankle,
                       knee_l=[0.3,0,1],knee_r=[0.3,0,1])
    start = key(0)
    for side in ('l','r'):
        start['ankle_'+side+'_rel'] = [.38,0,-.03]
        start['foot_'+side] = [1,0,0]
    keys=[(0,start),(.18,key(0)),(.26,key(0)),(.56,key(1)),(.64,key(1)),
          (.84,key(0)),(.98,start)]
    return dict(seconds=4.0,keys=keys,cam_az=30,cam_el=20,props=[])


def alternating_bug(with_arms):
    # Each half-loop returns fully to tabletop before the other diagonal moves.
    def pose(left, right):
        fields = {}
        for side, leg, opposite in (('l', left, right), ('r', right, left)):
            a = 88 * leg
            fields['ankle_' + side + '_rel'] = [.44 * _s(a) + .43 * _c(2 * leg), 0,
                                                .44 * _c(a) - .43 * _s(2 * leg)]
            fields['knee_' + side] = [0, 0, 1]
            fields['foot_' + side] = [.18, 0, 1]
            b = 94 * opposite if with_arms else 0
            fields['wrist_' + side + '_rel'] = [-.5698 * _s(b), 0, .5698 * _c(b)]
            fields['hand_' + side] = [-_s(b), 0, _c(b)]
            fields['elbow_' + side] = [-1, .3 if side == 'l' else -.3, -.1]
        return base_pose(pelvis=[0, 0, .11], p1=-90, p2=-90, **fields)
    table = dict(left=0, right=0)
    phases = [(0, table), (.23, dict(left=1, right=0)), (.27, dict(left=1, right=0)), (.5, table),
              (.73, dict(left=0, right=1)), (.77, dict(left=0, right=1))]
    return dict(seconds=6, keys=dense(pose, phases, 144), cam_az=27, cam_el=18, props=[])


def dead_bug_single_leg():
    return alternating_bug(False)



# --- quadruped / bird-dog family ------------------------------------------------------------
def _quadruped(arm=None,leg=None,breath=0.0):
    px=-0.10
    shoulder_x=px+L_SH*_s(88)
    shoulder_z=0.47+L_SH*_c(88)
    hip_x=px-0.03*_s(88)
    hip_z=0.47-0.03*_c(88)
    wrists=dict(wrist_l=[shoulder_x,0.18,0.035],wrist_r=[shoulder_x,-0.18,0.035])
    ankles=dict(ankle_l=[px-0.58,0.09,0.08],ankle_r=[px-0.58,-0.09,0.08])
    if arm=="r":
        wrists["wrist_r"]=[shoulder_x+0.565,-0.18,shoulder_z]
    if arm=="l":
        wrists["wrist_l"]=[shoulder_x+0.565,0.18,shoulder_z]
    if leg=="l":
        ankles["ankle_l"]=[hip_x-0.868,0.12,hip_z]
    if leg=="r":
        ankles["ankle_r"]=[hip_x-0.868,-0.12,hip_z]
    return base_pose(pelvis=[px,0,0.47+breath],p1=88,p2=88,hp=-5,
                     **wrists,**ankles,
                     elbow_l=[0,0.4,-1],elbow_r=[0,-0.4,-1],
                     hand_l=[1,0,0],hand_r=[1,0,0],palm_l=[0,0,-1],palm_r=[0,0,-1],grip_l=0,grip_r=0,
                     knee_l=[1,0,-3],knee_r=[1,0,-3],foot_l=[-1,0,0],foot_r=[-1,0,0])


def bird_dog_quadruped():
    return dict(seconds=3., keys=rep(_reach_pose(True), _reach_pose(True, breath=2)),
                cam_az=24, cam_el=16, props=[])


def bird_dog_arm_raise():
    return _alternate(True, .5, legs=False)


def bird_dog_leg_raise():
    return _alternate(True, .5, arms=False)


def bird_dog():
    return _alternate(True, 2.)


def quadraplex():
    def reach(q):
        k = base_pose(pelvis=[0,0,.496],p1=78,p2=78,hp=-4,
            ankle_r=[-.458,-.09,.08], ankle_l=[-.458-.44*q,.09,.08+.41*q],
            knee_r=[1,0,-1], knee_l=[1,0,-1], foot_r=[-1,0,0], foot_l=[-1,0,0],
            wrist_l=[.46,.18,.035], wrist_r=[.46+.568*_s(90*q),-.18,.594-.559*_c(90*q)],
            elbow_l=[-1,.2,0], elbow_r=[-_c(90*q),-.2,-_s(90*q)],
            hand_l=[1,0,0], hand_r=[1,0,0], palm_l=[0,0,-1], palm_r=[0,0,-1])
        return k
    timing = [(0,{'q':0}),(.32,{'q':1}),(.68,{'q':1}),(.98,{'q':0})]
    return dict(seconds=4,keys=dense(reach,timing,steps=64),
                cam_az=25,cam_el=16,props=[])


def swimmer():
    def pose(r, l):
        k = base_pose(pelvis=[0,0,.11], p1=90, p2=90, hp=-8)
        for side,sign,arm,leg in [('r',-1,r,l), ('l',1,l,r)]:
            dz = -.07+.15*arm
            rise = -.045+.14*leg
            k['wrist_'+side] = [.47+math.sqrt(.569**2-dz**2),sign*.18,.11+dz]
            k['elbow_'+side] = [0,sign,0]
            k['hand_'+side] = [1,0,0]
            k['palm_'+side] = [0,0,-1]
            k['ankle_'+side] = [-.03-math.sqrt(.869**2-rise**2),sign*.09,.11+rise]
            k['knee_'+side] = [0,0,-1]
            k['foot_'+side] = [-1,0,0]
        return k
    rest = pose(0,0)
    keys = [(0,rest),(.2,pose(1,0)),(.3,pose(1,0)),(.5,rest),
            (.7,pose(0,1)),(.8,pose(0,1))]
    return dict(seconds=4,keys=keys,cam_az=32,cam_el=17,props=[])


def _walkout(kneeling):
    """Hands walk forward in small alternate steps to a long plank and back; the knees or toes stay put."""
    near, far, steps = (0., .34, 4) if kneeling else (0., .42, 5)
    step = (far-near)/steps

    def pose(right, left, lift_r=0., lift_l=0.):
        reach = (right+left)/2
        # Straight line from the anchor (knee or toe) to the shoulders; it sinks as the hands move away.
        base = [0, .05] if kneeling else [0, .22]
        length = .94 if kneeling else 1.3698
        lo, hi = 0., 60.
        start = math.degrees(math.asin((.6048-base[1])/length))
        sx0 = length*_c(start)
        for _ in range(30):                                     # highest shoulder the slightly bent arm still reaches
            a = (lo+hi)/2
            sx, sz = length*_c(a), base[1]+length*_s(a)
            if math.hypot(sx0+max(right, left)-sx, sz-.035) > .5698:
                hi = a
            else:
                lo = a
        a = min(lo, start)
        sx, sz = length*_c(a), base[1]+length*_s(a)
        hip = [sx-.50*_c(a), sz-.50*_s(a)]
        k = base_pose(pelvis=[hip[0]+.03*_c(a), 0, hip[1]+.03*_s(a)], p1=90-a, p2=90-a, hp=0)
        for side, sign, x, lift in (('r', -1, right, lift_r), ('l', 1, left, lift_l)):
            del k['wrist_'+side+'_rel']
            k['wrist_'+side] = [sx0+x, sign*.18, .035+lift]
            k['elbow_'+side] = [-1, sign*.35, -.2]
            k['hand_'+side] = [1, 0, 0]
            k['palm_'+side] = [0, 0, -1]
            k['grip_'+side] = 0.
            if kneeling:
                k['ankle_'+side] = [-.429, sign*.09, .08]
                k['knee_'+side] = [1, 0, -1]
                k['foot_'+side] = [-1, 0, 0]
            else:
                k['ankle_'+side] = [0, sign*.09, .22]
                k['knee_'+side] = [0, 0, -1]
                k['foot_'+side] = [0, 0, -1]
        return k

    moves, r, l = [], near, near                                # (right, left) after each hand step
    for i in range(steps):
        r = near+step*(i+1) if i % 2 == 0 or i == steps-1 else r
        l = near+step*(i+1) if i % 2 == 1 or i == steps-1 else l
        moves.append((r, l))
    out = [(near, near)]
    for a, b in moves:                                          # one hand at a time
        if a != out[-1][0]:
            out.append((a, out[-1][1]))
        if b != out[-1][1]:
            out.append((out[-1][0], b))
    path = out+out[-2::-1]
    hold, turn, one = .35, .9, .42
    seconds = hold+turn+one*(len(path)-1)
    keys, t = [(0, pose(near, near))], hold
    for i in range(1, len(path)):
        if i == len(out):
            keys.append((t/seconds, pose(*path[i-1])))
            t += turn
        a, b = path[i-1], path[i]
        for j in range(9):
            u = j/8
            q = u*u*(3-2*u)
            up = .035*math.sin(math.pi*u)
            keys.append(((t+one*u)/seconds, pose(a[0]+(b[0]-a[0])*q, a[1]+(b[1]-a[1])*q,
                                                 up if a[0] != b[0] else 0., up if a[1] != b[1] else 0.)))
        t += one
    keys = [k for i, k in enumerate(keys) if i == 0 or k[0]-keys[i-1][0] > 1e-6]
    props = [dict(kind='box', center=[-.2, 0, .003], size=[.62, .65, .006])] if kneeling else []
    return dict(seconds=round(seconds, 2), keys=[k for k in keys if k[0] < .9999], cam_az=24, cam_el=14, props=props)


def plank_walkout_knees():
    return _walkout(True)


def plank_walkout():
    return _walkout(False)


EXERCISES = {
    "plank-walkout-knees": plank_walkout_knees,
    "plank-walkout": plank_walkout,
    "plank-contralateral": plank_contralateral,
    "plank-arm-leg-reach": plank_arm_leg_reach,
    "body-saw": body_saw,
    "l-sit-compression-lift": l_sit_compression_lift,
    "l-sit-straddle": l_sit_straddle,
    "rollout-knees": rollout_knees,
    "rollout-ramp": rollout_ramp,
    "rollout-negative": rollout_negative,
    "rollout-standing": rollout_standing,
    "rollout-one-arm": rollout_one_arm,
    "dead-bug-brace": dead_bug_brace,
    "dead-bug-90-90": dead_bug_90_90,
    "bent-leg-raise-army": bent_leg_raise_army,
    "dead-bug-single-leg": dead_bug_single_leg,
    "bird-dog-quadruped": bird_dog_quadruped,
    "bird-dog-arm-raise": bird_dog_arm_raise,
    "bird-dog-leg-raise": bird_dog_leg_raise,
    "bird-dog": bird_dog,
    "quadraplex": quadraplex,
    "swimmer": swimmer,
}