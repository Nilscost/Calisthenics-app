"""Plyometric jumps and landings for the R8 pose set."""

import math

from poses import base_pose, both, solve


def _vertical(mode):
    # Take off and return on the same forefoot contact. Interpolate the
    # crouch separately so knee flexion happens after, not before landing.
    deep = mode == 'squat'
    stick = mode == 'stick'
    tuck = mode in ('slap','hug','catch')
    overhead = mode in ('squat','vertical')
    seconds = 4 if stick else 2.5
    flight = .30 if stick else .56 if tuck else .48
    peak = 1.25
    launch, land = peak-flight/2, peak+flight/2

    def pose(x,z,pitch,ankle,wrist,hand,foot):
        return base_pose(pelvis=[x,0,z],p1=pitch,p2=pitch,hp=-pitch*.36,
                         **both(ankle=[ankle[0],.09,ankle[1]], knee=[1,0,0],
                                foot=foot, wrist_rel=[wrist[0],.025,wrist[1]],
                                hand=hand, palm=[0,-1,0], elbow=[-1,.32,-.4], grip=.12))

    down = [0,0,-1]
    flat = [1,0,0]
    ready = pose(.01,.977,0,(0,.08),(.03,-.565),down,flat)
    if deep:
        dip = pose(-.225,.535,39,(0,.08),(-.16,-.538),down,flat)
    else:
        dip = pose(-.13,.77,23,(0,.08),(-.435,-.354),[-.8,0,-.6],flat)
    catch = pose(-.13,.775,23,(0,.08),(.39,-.20),flat,flat)
    if deep:
        catch = dip
    drive = pose(.005,.935,9,(0,.08),(.453,-.20),flat,flat)
    keys = [(0,ready),(.24,ready),(launch-.29,dip),(launch-.055,drive)]
    for i in range(25):
        u = i/24
        lift = 4.905*flight**2*u*(1-u)
        # Fold around the airborne centre of mass, then unfold before contact.
        q = math.sin(math.pi*u)**2
        if tuck:
            q = min(1,1.12*q)
        z = 1.035+lift-(.145*q if tuck else .04*q if mode=='kick' else 0)
        ax, az = .021, z-.898
        if mode == 'kick':
            ax -= .29*q
            az += .764*q
        if tuck:
            ax += .165*q
            az += .75*q
        w = (.42,.225)
        h = [.6,0,.8]
        if overhead:
            r = math.radians(32+55*math.sin(math.pi*u))
            h = [math.cos(r),0,math.sin(r)]
            w = (.569*h[0],.569*h[2])
        elif not tuck:
            w = (.33,-.13)
            h = flat
        k = pose(.021,z,0,(ax,az),w,h,[.91,0,-.41])
        if mode == 'kick':
            angle = math.radians(24+115*q)
            for side in 'lr':
                k['foot_'+side] = [math.cos(angle),0,-math.sin(angle)]
        if tuck:
            _tuck_hands(k,mode,q)
        keys.append((launch+flight*u,k))
    keys.extend([(land+.055,drive),(land+.23,catch),
                 (land+.23+(2 if stick else .18),catch),(seconds-.045,ready)])
    return dict(seconds=seconds,keys=[(t/seconds,k) for t,k in keys],
                interpolation='continuous',cam_az=22,cam_el=7,props=[])


def _tuck_hands(k, mode, q):
    j = solve(k, [])
    for s, sign in [('l',1),('r',-1)]:
        knee, ankle, sh = (j[n+'_'+s] for n in ('knee','ankle','shoulder'))
        if mode == 'slap':
            target = [knee[0]-.06,knee[1],knee[2]+.064]
            hand, palm = [1,0,0], [0,0,-1]
        else:
            depth = .36 if mode == 'catch' else .06
            target = [knee[0]+depth*(ankle[0]-knee[0])+.047,
                      knee[1]+.068*sign,knee[2]+depth*(ankle[2]-knee[2])]
            hand, palm = [0,-sign,0], [-1,0,0]
        # Reach for contact only once the knees are within arm's length.
        f = max(0, (q-.65)/.35)
        w = k['wrist_'+s+'_rel']
        k['wrist_'+s+'_rel'] = [(1-f)*v+f*(target[i]-sh[i]) for i,v in enumerate(w)]
        k['elbow_'+s] = [0,sign,-.5]
        k['hand_'+s] = [(1-f)*v+f*hand[i] for i,v in enumerate(k['hand_'+s])]
        k['palm_'+s] = [(1-f)*v+f*palm[i] for i,v in enumerate(k['palm_'+s])]
        k['grip_'+s] = f*(.55 if mode=='catch' else .18 if mode=='hug' else 0)


def landing_stick():
    return _vertical('stick')


def _hops(mode):
    # Each cycle includes compression, takeoff and flight to the next stance.
    # Pivot about the ball of the foot during contact; turn only in flight.
    keys = []
    for i in range(48):
        side = 1 if (i//12)%2 == 0 else -1
        f = i%12
        u = min(1,max(0,(f-2)/8))
        q = side*(1-2*u)
        shift = .155*q if mode == 'line' else 0
        yaw = 32*q if mode == 'twist' else 0
        a = math.radians(yaw)
        c, s = math.cos(a), math.sin(a)
        spring = min(1, min(f,12-f)/2)
        theta = math.radians(6+15*spring)
        h, v = math.cos(theta), math.sin(theta)
        dx = .165*(1-h)+.045*v
        az = .026+.165*v+.045*h+4.905*(8/24)**2*u*(1-u)
        width = .098 if mode == 'pogo' else .057
        fields = both(wrist_rel=[.17,.055,-.245],elbow=[-1,.3,-1],
                      hand=[1,0,0],palm=[0,-1,0],grip=.3)
        for name, sign in [('l',1),('r',-1)]:
            fields['ankle_'+name] = [dx*c-sign*width*s,shift+dx*s+sign*width*c,az]
            fields['knee_'+name] = [c,s,0]
            fields['foot_'+name] = [c*h,s*h,-v]
        k = base_pose(pelvis=[dx*c,shift+dx*s,az+.884+.014*spring],
                      p1=0,p2=0,yaw=yaw,thoracic_twist=-yaw,**fields)
        keys.append((i/48,k))
    props = [dict(kind='box',center=[0,0,.002],size=[.9,.02,.004])] if mode=='line' else []
    return dict(seconds=2,keys=keys,cam_az=dict(line=78,twist=57,pogo=22)[mode],
                cam_el=18 if mode=='twist' else 8,props=props)


def pogo_hop():
    return _hops('pogo')


def ankle_hop_side_to_side():
    return _hops('line')


def ankle_hop_hip_twist():
    return _hops('twist')


def jump_squat():
    return _vertical('squat')


def jump_vertical():
    return _vertical('vertical')


def jump_butt_kick():
    return _vertical('kick')


def jump_tuck_slap():
    return _vertical('slap')


def jump_tuck():
    return _vertical('hug')


def jump_tuck_catch():
    return _vertical('catch')


def _split(cycle):
    # A bent rear knee and raised heel keep the back toes loaded. Swap only
    # after leaving the floor; each half-loop lands on the opposite lead.
    flight = .52 if cycle else .42
    keys = []
    for half in range(2):
        def stance(q, z, u=0):
            fields = both(wrist_rel=[.24,0,-.055],elbow=[-.5,.2,-1],
                          hand=[.7,0,.7],palm=[0,-1,0],grip=.4)
            for name, sign in [('l',1),('r',-1)]:
                lead = sign*(2*half-1)
                factor = lead*q
                back = (1-factor)/2
                drive = math.sin(math.pi*u)**2 if cycle and lead < 0 else 0
                az = .08+.105*back+4.905*flight**2*u*(1-u)+.41*drive
                fields['ankle_'+name] = [.31*factor-.12*drive,.105*sign,az]
                fields['foot_'+name] = [1-.4*back,0,-.8*back]
                fields['knee_'+name] = [1,0,0]
                if cycle:
                    fields['wrist_'+name+'_rel'] = [.07+.24*lead*math.sin(math.pi*u),0,-.18]
            return base_pose(pelvis=[0,0,z],p1=5,p2=5,hp=-3,**fields)
        def add(t, k):
            keys.append(((half+t)/2,k))
        add(0,stance(1,.65))
        add(.13,stance(1,.72))
        for i in range(21):
            u = i/20
            q = math.cos(math.pi*u)
            z = .91+4.905*flight**2*u*(1-u)
            add(.5+flight*(u-.5),stance(q,z,u))
        add(.91,stance(-1,.65))
    return dict(seconds=2,keys=keys,interpolation='continuous',cam_az=22,cam_el=9,props=[])


def jump_split():
    return _split(False)


def jump_split_cycle():
    return _split(True)


def jump_block():
    # Three approach steps into a two-foot plant, then walk backwards to
    # reset. Only move the lifted foot between the fixed stance positions.
    def step(x, right, left, zr=.08, zl=.08):
        return base_pose(pelvis=[x,0,.925], p1=7,p2=7,hp=-6,
                         ankle_r=[right,-.09,zr],ankle_l=[left,.09,zl],
                         knee_r=[1,0,0],knee_l=[1,0,0],foot_r=[1,0,0],foot_l=[1,0,0],
                         **both(wrist_rel=[.12,.025,-.32],elbow=[-1,.25,-1],
                                hand=[1,0,0],palm=[0,-1,0],grip=.12))
    start = step(-.93,-.93,-.93)
    keys = [(0,start),(.19,step(-.90,-.78,-.93,.16)),
            (.34,step(-.76,-.62,-.93)),(.49,step(-.62,-.62,-.62,.08,.21)),
            (.64,step(-.46,-.62,-.31)),(.78,step(-.31,-.31,-.31,.21)),
            (.93,step(-.15,0,-.31)),(1.06,step(-.07,0,-.16,.08,.16)),
            (1.18,step(0,0,0))]
    jump = _vertical('vertical')
    for t,k in jump['keys'][2:]:
        keys.append((.58+t*jump['seconds'],k))
    keys.extend([(3.23,step(0,0,0)),(3.47,step(-.04,0,-.155,.08,.16)),
                 (3.70,step(-.15,0,-.31)),(3.94,step(-.31,-.31,-.31,.18)),
                 (4.18,step(-.46,-.62,-.31)),(4.42,step(-.62,-.62,-.62,.08,.18)),
                 (4.66,step(-.76,-.62,-.93)),(4.90,step(-.89,-.78,-.93,.16)),
                 (5.15,start)])
    return dict(seconds=5.5,keys=[(t/5.5,k) for t,k in keys],
                interpolation='continuous',cam_az=18,cam_el=7,props=[])


EXERCISES = {
    "landing-stick": landing_stick,
    "pogo-hop": pogo_hop,
    "ankle-hop-side-to-side": ankle_hop_side_to_side,
    "ankle-hop-hip-twist": ankle_hop_hip_twist,
    "jump-squat": jump_squat,
    "jump-vertical": jump_vertical,
    "jump-butt-kick": jump_butt_kick,
    "jump-tuck-slap": jump_tuck_slap,
    "jump-tuck": jump_tuck,
    "jump-tuck-catch": jump_tuck_catch,
    "jump-split": jump_split,
    "jump-split-cycle": jump_split_cycle,
    "jump-block": jump_block,
}