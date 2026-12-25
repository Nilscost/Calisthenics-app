"""Agility drills, crawling patterns and controlled mat rolls."""

import math
from poses import base_pose, trunk_frame, sample, solve


def _stand(pelvis, ar, al, kr=(1, 0, 0), kl=(1, 0, 0), p1=8, p2=10,
           wr=(.25,-.07,-.21), wl=(.25,.07,-.21), yaw=0):
    """A low athletic stance. Foot targets are explicit so each step can lift."""
    return base_pose(pelvis=pelvis, p1=p1, p2=p2, yaw=yaw, hp=-5,
                     ankle_r=ar, ankle_l=al, foot_r=[1, 0, 0], foot_l=[1, 0, 0],
                     knee_r=kr, knee_l=kl,
                     wrist_r_rel=wr, wrist_l_rel=wl,
                     elbow_r=[-1, -.25, -1], elbow_l=[-1, .25, -1],
                     hand_r=[1, 0, 0], hand_l=[1, 0, 0])


def lateral_shuffle():
    def k(py,r,l,rz=.08,lz=.08):
        return _stand([0,py,.80],[0,r,rz],[0,l,lz],kr=(1,0,0),kl=(1,0,0),p1=10,p2=12)
    a=k(0,-.10,.10)
    keys=[(0,a),(.12,k(-.10,-.35,.10,.22,.08)),(.24,k(-.15,-.40,.10)),
      (.36,k(-.25,-.40,-.20,.08,.22)),(.46,k(-.30,-.40,-.20)),
      (.60,k(-.20,-.40,.10,.08,.22)),(.72,k(-.15,-.40,.10)),
      (.84,k(-.05,-.10,.10,.22,.08)),(.96,a)]
    return dict(seconds=2.4,keys=keys,cam_az=78,cam_el=12,props=[])


def carioca():
    # Leave space in X for the passing shin; unwind the chest over the hips.
    feet = [[0,-.12,.08],[0,.12,.08]]
    def pose(r,l,turn):
        k = _stand([0,(r[1]+l[1])/2,.845],r,l,p1=3,p2=4,yaw=turn,
                   wr=(.22,-.19,-.17),wl=(.22,.19,-.17))
        k['thoracic_twist'] = -turn
        return k
    keys = [(0,pose(*feet,0))]
    steps = [(1,.26,-.31,-22),(0,0,-.55,0),(1,-.26,-.74,22),(0,0,-.98,0),
             (0,.26,-.55,22),(1,0,-.31,0),(0,-.26,-.12,-22),(1,0,.12,0),(0,0,-.12,0)]
    angle = 0
    for n,(side,x,y,turn) in enumerate(steps):
        start = feet[side]
        for u in (.25,.5,.75,1):
            # Bring a previously crossed leg around on its own side before passing.
            depth = start[0]+min(1,2*u)*(x-start[0])
            advance = u*u if x else u
            feet[side] = [depth, start[1]+advance*(y-start[1]),
                          .08+.13*math.sin(math.pi*u)]
            keys.append(((n+u)/len(steps),pose(*feet,angle+u*(turn-angle))))
        angle = turn
    return dict(seconds=4.9,keys=keys,cam_az=63,cam_el=29,props=[])


def _shuttle(low):
    # Compact indoor lane. Ground targets change only on the swing side.
    start = -.95
    feet = [[start,-.10,.08],[start,.10,.08]]
    keys = []
    def add(dt, x, yaw, stance, pitch, lead=0, touch=False):
        k = _agility_pose([x,0,stance],pitch,feet,yaw=yaw,lead=lead,touch=touch)
        keys.append(((keys[-1][0] if keys else 0)+dt,k))
    def step(side, target, x, yaw, height, pitch, seconds, turning=False):
        old = feet[side]
        mid = [(a+b)/2 for a,b in zip(old,target)]
        mid[2] = .21 if turning else .26
        prev = keys[-1][1]
        feet[side] = mid
        add(seconds/2,(prev['pelvis'][0]+x)/2,(prev['yaw']+yaw)/2,
            height+.03,pitch,0)
        feet[side] = target
        add(seconds/2,x,yaw,height,pitch,1 if side==0 else -1)
    def turn(x,sign):
        # Plant on the outside foot; move the inside foot around it in an arc.
        side = 0
        for i,(foot,dx,dy) in enumerate([(side,.18,0),(1-side,-.18,0),
                                          (side,0,.10*sign),(1-side,0,-.10*sign)]):
            angle = 45*(i+1) if sign==1 else 180-45*(i+1)
            step(foot,[x+dx,dy,.08],x,angle,.69,30,.18,True)
    if low:
        def plank(drive):
            k = _agility_pose([start-.37,0,.473],74,
                [[start-.47 if drive else start-1.234,-.13,.34 if drive else .225],
                 [start-1.234,.10,.225]], hands=[[start+.08,-.18,.035],[start+.08,.18,.035]])
            k.update(foot_l=[0,0,-1],foot_r=[0,0,-1],knee_l=[0,0,-1],
                     knee_r=[1,-.49,-.25],elbow_l=[-1,.3,0],elbow_r=[-1,-.3,0])
            return k
        keys.extend([(0,plank(False)),(.32,plank(True)),(.6,plank(False))])
        for dt,ax,az in [(.78,-.65,.34),(.98,0,.08)]:
            k = _agility_pose([start-.34,0,.48],86,
                [[start+ax,-.10,az],[start+ax,.10,az]],
                hands=[[start+.08,-.18,.035],[start+.08,.18,.035]])
            keys.append((dt,k))
    add(.3 if low else 0,start,0,.67 if low else .84,35 if low else 15)
    # A final straight run through the first finish, then a jogging reset.
    ends = [.95,start] if low else [.95,start,1.62,start]
    for leg,end in enumerate(ends):
        sign = (-1)**leg
        yaw = 0 if sign==1 else 180
        origin = start if not leg else ends[leg-1]
        count = 7 if low else (5 if leg<2 else 7)
        for i in range(count+1):
            x = origin+(end-origin)*min(i+1,count)/count
            short = low and not (leg==1 and i>=count-3)
            side = i%2
            step(side,[x,sign*(.1 if side else -.1),.08],
                 x-sign*.14 if i<count else x,yaw,.665 if short else .885,
                 36 if short else 13,.225 if short else .19)
        if not low and leg<2:
            add(.29,end,yaw,.365,77,touch=True)
            add(.10,end,yaw,.365,77,touch=True)
            add(.21,end,yaw,.64,37)
        turn(end,sign)
    if low:
        for t,k in reversed(keys[0:5]):
            if t >= .6:
                keys.append((keys[-1][0]+.32,k))
        keys.append((keys[-1][0]+.18,keys[0][1]))
    else:
        keys.append((keys[-1][0]+.22,keys[0][1]))
    duration = keys[-1][0]
    lines = [] if low else [dict(kind='rod',a=[x,-.55,.01],b=[x,.55,.01],r=.008)
                             for x in (-1.45,1.45)]
    return dict(seconds=duration,keys=[(t/duration,k) for t,k in keys],
                cam_az=18,cam_el=16,props=lines)


def shuttle_sprint():
    return _shuttle(False)


def crouch_run():
    return _shuttle(True)


def _hops(points, markings, seconds):
    keys = []
    for n,((x,y),(tx,ty)) in enumerate(zip(points,points[1:])):
        for j in range(24):
            t = j/24
            # Both soles stay still during absorption and takeoff.
            f = min(1,max(0,(t-.16)/.68))
            lift = 4.905*(seconds*.68)**2*f*(1-f)
            px,py = x+(tx-x)*f,y+(ty-y)*f
            bend = max(0,1-min(t,1-t)/.16)
            k = _stand([px,py,.945+lift-.092*bend],[px,py-.075,.08+lift],
                       [px,py+.075,.08+lift],p1=5+8*bend,p2=6+7*bend)
            keys.append(((n+t)/(len(points)-1),k))
    return dict(seconds=seconds*(len(points)-1), keys=keys,cam_az=40,cam_el=39,
                props=markings)


def four_square_hops():
    cross = [dict(kind='rod',a=[-.6,0,.01],b=[.6,0,.01],r=.007),
             dict(kind='rod',a=[0,-.6,.01],b=[0,.6,.01],r=.007)]
    return _hops([(.17,-.23),(.17,.23),(-.30,.23),(-.30,-.23),(.17,-.23)],cross,.42)


def hexagon_drill():
    points = [(-.10,0)]
    vertices = []
    for n in range(6):
        a = math.radians(60*n)
        vertices.append([.6*math.cos(a),.6*math.sin(a),.01])
        b = a+math.pi/6
        points.extend([(.74*math.cos(b)-.10,.74*math.sin(b)),(-.10,0)])
    edges = [dict(kind='rod',a=v,b=vertices[(n+1)%6],r=.007) for n,v in enumerate(vertices)]
    return _hops(points,edges,.46)


def _bear(px, right, left, lift=0):
    # Opposite limbs share a step; toes stay tucked even during swing.
    k = base_pose(pelvis=[px, 0, .535+lift], p1=82, p2=82, hp=-4)
    for side, sign, (hand, h), (foot, f) in (
            ('r', -1, right, left), ('l', 1, left, right)):
        k['wrist_'+side] = [hand+.465, sign*.18, .035+h]
        k['ankle_'+side] = [foot-.435, sign*.10, .225+f]
        k['foot_'+side] = [0, 0, -1]
        k['knee_'+side] = [1, 0, -1]
        k['elbow_'+side] = [-1, sign*.25, 0]
        k['hand_'+side] = [1, 0, 0]
        k['palm_'+side] = [0, 0, -1]
    return k


def bear_plank():
    keys = [(t, _bear(0, (0,0), (0,0), h)) for t,h in [(0,0),(.5,.003)]]
    return dict(seconds=3, keys=keys, cam_az=22, cam_el=13, props=[])


def bear_crawl():
    a, b, mid = (0,0), (.12,0), (.06,.075)
    steps = [(a,a), (mid,a), (b,a), (b,mid), (b,b), (b,mid), (b,a), (mid,a)]
    keys = [(i/8, _bear((r[0]+l[0])/2, r, l)) for i,(r,l) in enumerate(steps)]
    return dict(seconds=3.2, keys=keys, cam_az=32, cam_el=17, props=[])


def crab_walk():
    # Reverse tabletop: hands under the shoulders, feet ahead of the hips.
    def k(px, wr, wl, ar, al):
        return base_pose(pelvis=[px, 0, .545], p1=-85, p2=-85, hp=0,
                         ankle_r=ar, ankle_l=al, foot_r=[1, 0, 0], foot_l=[1, 0, 0],
                         knee_r=[1, 0, 0], knee_l=[1, 0, 0], wrist_r=wr, wrist_l=wl,
                         elbow_r=[-1, -.2, 0], elbow_l=[-1, .2, 0], hand_r=[-1, -.5, 0], hand_l=[-1, .5, 0],
                         palm_r=[0, 0, -1], palm_l=[0, 0, -1])
    a = k(0, [-.50, -.20, .035], [-.50, .20, .035], [.40, -.1, .08], [.40, .1, .08])
    # Opposite hand/foot pairs take lifted short steps; stance targets remain fixed.
    b = k(0, [-.62, -.20, .14], [-.50, .20, .035], [.40, -.1, .08], [.25, .1, .17])
    bl = k(0, [-.62, -.20, .035], [-.50, .20, .035], [.40, -.1, .08], [.25, .1, .08])
    advance1 = k(-.08, [-.62, -.20, .035], [-.50, .20, .035], [.40, -.1, .08], [.25, .1, .08])
    c = k(-.08, [-.62, -.20, .035], [-.62, .20, .14], [.25, -.1, .17], [.25, .1, .08])
    cl = k(-.08, [-.62, -.20, .035], [-.62, .20, .035], [.25, -.1, .08], [.25, .1, .08])
    advance2 = k(-.16, [-.62, -.20, .035], [-.62, .20, .035], [.25, -.1, .08], [.25, .1, .08])
    back_c = k(-.16, [-.62, -.20, .035], [-.50, .20, .14], [.40, -.1, .17], [.25, .1, .08])
    back_cl = k(-.16, [-.62, -.20, .035], [-.50, .20, .035], [.40, -.1, .08], [.25, .1, .08])
    back_b = k(-.08, [-.50, -.20, .14], [-.50, .20, .035], [.40, -.1, .08], [.40, .1, .17])
    back_bl = k(-.08, [-.50, -.20, .035], [-.50, .20, .035], [.40, -.1, .08], [.40, .1, .08])
    return dict(seconds=4.0, keys=[(0, a), (.10, b), (.17, bl), (.25, advance1),
                                  (.34, c), (.41, cl), (.49, advance2), (.58, back_c),
                                  (.65, back_cl), (.73, back_b), (.80, back_bl), (.88, a)],
                cam_az=25, cam_el=24, props=[])


def inchworm():
    # Feet are indexed by heel position when flat. Roll up on the same
    # forefoot as the hands walk away; solve the hinge against both wrists.
    def hinge(feet,hands,foot_lift,hand_lift):
        gap = (sum(hands)-sum(feet))/2
        q = max(0,min(1,(gap-.25)/1.265))
        turn = math.pi/2*max(0,(q-.35)/.65)
        toe = [math.cos(turn),0,-math.sin(turn)]
        ax = [x+.20*(1-toe[0]) for x in feet]
        base = .08+.145*math.sin(turn)
        az = [base+h for h in foot_lift]
        alpha = math.radians(90-74*q)
        hx = min(ax)+.869*math.cos(alpha)
        # Keep the loaded leg long, even with staggered foot contacts.
        hz = min(z+math.sqrt(.869**2-(hx-x)**2) for x,z in zip(ax,az))
        wz = [.035+h for h in hand_lift]
        def feasible(p):
            x = hx+.50*math.sin(p)
            z = hz+.50*math.cos(p)
            return all(math.hypot(x-w,z-h)<=.568 for w,h in zip(hands,wz))
        lo,hi = math.radians(60),math.radians(165)
        for _ in range(20):
            mid = (lo+hi)/2
            if feasible(mid):
                hi = mid
            else:
                lo = mid
        pitch = math.degrees(hi)
        return base_pose(pelvis=[hx+.03*math.sin(hi),0,hz+.03*math.cos(hi)],
            p1=pitch,p2=pitch,hp=-6,
            ankle_r=[ax[0],-.09,az[0]],ankle_l=[ax[1],.09,az[1]],
            foot_r=toe,foot_l=toe,knee_r=[1,0,-.1],knee_l=[1,0,-.1],
            wrist_r=[hands[0],-.18,wz[0]],wrist_l=[hands[1],.18,wz[1]],
            elbow_r=[-1,-.3,0],elbow_l=[-1,.3,0],
            hand_r=[1,0,0],hand_l=[1,0,0],palm_r=[0,0,-1],palm_l=[0,0,-1],
            grip_r=0,grip_l=0)
    feet = [0,0]
    hands = [.25,.25]
    fold = hinge(feet,hands,[0,0],[0,0])


    keys = []
    for j in range(41):
        t = j/40
        p = fold['p1']*t
        a = math.radians(p)
        hip = .949
        k = dict(fold,pelvis=[.03*math.sin(a),0,hip+.03*math.cos(a)],p1=p,p2=p)
        u = min(1,t/.65)
        for side,sign in (('r',-1),('l',1)):
            end_x = .25-.5*math.sin(math.radians(fold['p1']))
            dx = .08*(1-t)+end_x*t
            k['wrist_'+side] = [.5*math.sin(a)+dx,sign*.18,
                                 max(.035,hip+.5*math.cos(a)-math.sqrt(.568**2-dx**2))]
            k['hand_'+side] = [u,0,u-1]
            k['palm_'+side] = [u-1,0,-u]
        keys.append((.18+1.3*t,k))
    keys.insert(0,(0,keys[0][1]))
    for moving in (hands,feet):
        for n in range(12):
            side = n%2
            old = moving[side]
            for i in range(1,9):
                t = i/8
                moving[side] = old+1.265/6*t
                fl,hl = [0,0],[0,0]
                (hl if moving is hands else fl)[side] = .067*math.sin(math.pi*t)
                keys.append((keys[-1][0]+.04,hinge(feet,hands,fl,hl)))
        keys.append((keys[-1][0]+.35,keys[-1][1]))
    # Reverse the walk to close the loop without a sliding reset.
    duration = 2*keys[-1][0]
    keys += [(duration-t,k) for t,k in reversed(keys[:-1])]
    return dict(seconds=duration,keys=[(t/duration,k) for t,k in keys],
                cam_az=23,cam_el=13,props=[])


def frogger():
    def key(x,z,p,ax,ay,az,tilt):
        return base_pose(pelvis=[x,0,z], p1=p, p2=p, hp=-5,
            wrist_r=[1.315,-.19,.035], wrist_l=[1.315,.19,.035],
            elbow_r=[-1,-.4,0], elbow_l=[-1,.4,0],
            hand_r=[1,0,0], hand_l=[1,0,0], palm_r=[0,0,-1], palm_l=[0,0,-1],
            ankle_r=[ax,-ay,az], ankle_l=[ax,ay,az],
            foot_r=[math.cos(tilt),-.15,-math.sin(tilt)],
            foot_l=[math.cos(tilt),.15,-math.sin(tilt)],
            knee_r=[1,-1,-.25], knee_l=[1,1,-.25])
    plank = key(.864,.473,74,0,.10,.223,math.pi/2)
    tuck = key(.91,.57,96,.65,.34,.34,.85)
    squat = key(1.05,.218,40,1.32,.36,.08,0)
    keys = [(0,plank),(.12,plank),(.24,tuck),(.36,squat),(.56,squat),
            (.68,tuck),(.80,plank)]
    return dict(seconds=2.6, keys=keys, cam_az=36, cam_el=18, props=[])


def _mat():
    return dict(kind="box", center=[0, 0, -.02], size=[2.4, 1.5, .05])


def shoulder_roll():
    from poses import add, sub, mul, cross, unit, sample_continuous, ease

    # One 108-frame pass; reflect the entire path for the other shoulder.
    # Specify the chest during the inversion so rounding the two segments
    # does not change the back's contact with the mat.
    body = []
    def key(i, x, y, z, p, t, roll=0, twist=0, chin=0, tilt=0, shrug=0, chest=False):
        P = [x,y,z]
        if chest:
            P = sub(sub(P, mul(trunk_frame(p)[0],.24)), mul(trunk_frame(t)[0],.26))
        body.append((i/108, dict(pelvis=P, p1=p, p2=t, roll=roll,
                    thoracic_twist=twist, hp=chin, head_side_tilt=tilt,
                    shoulder_offset_l=[0,0,0], shoulder_offset_r=[0,0,shrug])))

    key(0, -.79,0,.973, 0,0)
    key(10,-.65,0,.88, 15,20)
    key(18,-.55,0,.60, 48,65, 0,10,5)
    key(24,-.5,0,.47, 74,94, 0,22,15)
    key(29,-.44,0,.48, 90,112, 4,38,32,15)
    key(34, .04,0,.20, 110,137, 8,51,78,45,.065,True)
    key(38, .14,.015,.16, 138,166, 8,45,83,39,.075,True)
    key(42, .22,.04,.125, 170,201, 5,10,77,14,.04,True)
    key(47, .28,.08,.105, 211,245, 0,0,60,0,0,True)
    key(52, .31,.11,.17, 249,284, 14,0,42,0,0,True)
    key(56, .80,.12,.122, 283,317, 24,0,30)
    key(61, .88,.12,.24, 334,364, 9,0,20)
    key(66, 1.01,.12,.43, 384,401, 0,0,5)
    key(74, 1.11,.12,.845, 375,380)
    key(79, 1.13,.12,.973, 360,360)
    key(108,1.13,.12,.973,360,360)

    # Independent footfall times: the trailing foot pushes off last.
    feet = [(i/108,dict(ankle_r=r, ankle_l=l, pitch=angle)) for i,r,l,angle in [
        (0,[-.79,-.11,.08],[-.79,.11,.08],0),
        (5,[-.61,-.13,.17],[-.79,.11,.08],0),
        (10,[-.43,-.15,.08],[-.79,.11,.08],0),
        (25,[-.43,-.15,.08],[-.79,.11,.08],0),
        (30,[-.6,-.16,.22],[-.79,.11,.08],0),
        (34,[-.77,-.15,.49],[-.86,.12,.32],32),
        (38,[-.64,-.14,.93],[-.76,.13,.76],82),
        (42,[-.18,-.12,1.18],[-.36,.15,1.13],145),
        (47,[.63,-.07,1.07],[.48,.18,1.12],212),
        (52,[1.16,-.03,.64],[1.06,.21,.76],288),
        (56,[1.24,0,.24],[1.14,.23,.32],342),
        (59,[1.2,.01,.08],[1.06,.23,.12],360),
        (61,[1.2,.01,.08],[1.06,.23,.08],360),
        (108,[1.2,.01,.08],[1.06,.23,.08],360)]]

    arms = [(i/108,dict(wrist_r=r,wrist_l=l,er=er,el=el)) for i,r,l,er,el in [
        (0,[-.70,-.21,.90],[-.70,.21,.90],[-1,-.3,0],[-1,.3,0]),
        (10,[-.36,-.23,.85],[-.2,.23,.98],[-1,-.4,0],[-1,.4,0]),
        (18,[.04,-.14,.32],[.13,.22,.36],[-1,-.6,0],[-1,.6,0]),
        (24,[.06,-.015,.035],[.2,.27,.035],[-1,-1,0],[-1,1,0]),
        (30,[.06,-.015,.035],[.2,.27,.035],[-1,-1,-.4],[-1,1,0]),
        (35,[.06,-.015,.035],[.2,.27,.035],[-1,-1,0],[-1,1,.4]),
        (40,[.02,-.31,.17],[.2,.27,.035],[-1,-1,.2],[-1,1,.4]),
        (46,[.23,-.43,.40],[.29,.55,.37],[-1,-1,.2],[-1,1,.2]),
        (52,[.65,-.27,.43],[.69,.50,.42],[-1,-1,.3],[-1,1,.3]),
        (57,[1,-.17,.56],[1,.41,.51],[-1,-1,-.3],[-1,1,-.3]),
        (63,[1.38,-.12,.75],[1.38,.36,.75],[-1,-1,-1],[-1,1,-1]),
        (69,[1.61,-.09,.75],[1.61,.33,.75],[-1,-.5,-.5],[-1,.5,-.5]),
        (79,[1.22,-.09,.90],[1.22,.33,.90],[-1,-.3,0],[-1,.3,0]),
        (108,[1.22,-.09,.90],[1.22,.33,.90],[-1,-.3,0],[-1,.3,0])]]

    def reach(k):
        """Keep hands and feet within the limbs' reach and clear of the mat."""
        J = solve(k, {})
        for side in 'rl':
            for end,root,length,floor in (('ankle_','hip_',.866,.08),('wrist_','shoulder_',.562,.035)):
                v = sub(k[end+side], J[root+side])
                d = math.sqrt(sum(x*x for x in v))
                if d > length:
                    k[end+side] = add(J[root+side], mul(v, length/d))
                k[end+side][2] = max(k[end+side][2], floor)
        return k

    def roll(i):
        k = sample_continuous(body,i/108)
        legs = sample_continuous(feet,i/108)
        angle = math.radians(legs.pop('pitch'))
        hands = sample_continuous(arms,i/108)
        k.update(legs, elbow_r=hands.pop('er'), elbow_l=hands.pop('el'))
        k.update(hands)
        up,left = trunk_frame(k['p1'],0,k['roll'])
        for side,sg in [('r',-1),('l',1)]:
            hip = add(sub(k['pelvis'],mul(up,.03)),mul(left,.09*sg))
            # Rotate the flexion plane with the pelvis and shin target.
            k['knee_'+side] = unit(cross(left,sub(hip,k['ankle_'+side])))
            k['foot_'+side] = [math.cos(angle),0,-math.sin(angle)]
            down = ease(max(0,min(1,(i-8)/12,(52-i)/10)))
            k['hand_'+side] = [sg*down,0,down-1]
            k['palm_'+side] = [0,sg*(down-1),-down]
            k['grip_'+side] = 0
        k['yaw'] = 0
        return reach(base_pose(**k))

    END, TURN = 79, 29          # roll and stand up, then turn round on the spot in small steps
    first, last = roll(0), roll(END)
    centre = (first['pelvis'][0]+last['pelvis'][0])/2

    def turn(u):
        """Four small steps through 180 degrees; the feet move one at a time."""
        q = ease(u)
        x,y0,y1 = last['pelvis'][0],last['pelvis'][1],first['pelvis'][1]
        k = dict(last, p1=360, p2=360, yaw=180*q, roll=0, thoracic_twist=0, head_side_tilt=0, hp=0,
                 pelvis=[x,y0+(y1-y0)*q,.973-.03*math.sin(math.pi*u)])
        for side,sg,n in (('r',-1,0),('l',1,1)):
            begin = last['ankle_'+side]
            stops = [begin]
            for deg,c in ((90,.5),(180,1)):
                a = math.radians(deg)
                stops.append([x-sg*.11*math.sin(a), y0+(y1-y0)*c+sg*.11*math.cos(a), .08])
            heading = [0,90,180]
            at,yaw,lift = stops[0],0,0
            for j in (0,1):
                w = max(0,min(1,(u-(2*j+n)*.25)/.25))
                if w > 0:
                    e = ease(w)
                    at = add(stops[j],mul(sub(stops[j+1],stops[j]),e))
                    yaw = heading[j]+90*e
                    lift = .07*math.sin(math.pi*w)**2
            r = math.radians(yaw)
            k['ankle_'+side] = [at[0],at[1],at[2]+lift]
            k['foot_'+side] = [math.cos(r),math.sin(r),0]
            k['knee_'+side] = [math.cos(r),math.sin(r),0]
            r = math.radians(180*q)
            def world(v): return [v[0]*math.cos(r)-v[1]*math.sin(r), v[0]*math.sin(r)+v[1]*math.cos(r), v[2]]
            k['wrist_'+side] = add(k['pelvis'],world([.09,sg*.21,-.073]))
            k['elbow_'+side] = world([-1,sg*.3,0])
            k['hand_'+side] = [0,0,-1]
            k['palm_'+side] = world([0,-sg,0])
        return reach(k)

    def mirrored(k):
        """The same moment on the other shoulder, travelling back the other way."""
        m = {}
        for name,v in k.items():
            if name.endswith(('_r','_l')):
                name = name[:-1]+('l' if name[-1]=='r' else 'r')
            if isinstance(v,(list,tuple)):
                position = name.startswith(('pelvis','ankle','wrist'))
                m[name] = list(v) if name.startswith('shoulder_offset') else [(2*centre if position else 0)-v[0],v[1],v[2]]
            elif name in ('roll','thoracic_twist','head_side_tilt'):
                m[name] = -v
            elif name == 'yaw':
                m[name] = 180-v
            else:
                m[name] = v
        return m

    def settle(frames):
        """Continuous elbows: the arm never folds shut under the shoulder, and the bend turns gradually."""
        previous = {}
        for i,k in enumerate(frames):
            for side in 'rl':
                for _ in range(2 if 27 <= i <= 50 else 0):
                    J = solve(k, {})
                    v = sub(k['wrist_'+side], J['shoulder_'+side])
                    d = math.sqrt(sum(x*x for x in v))
                    if d < .30:
                        # slide the hand outwards along the mat, away from the shoulder
                        sg = -1 if side == 'r' else 1
                        flat = unit([v[0]*.4, v[1]+sg*.12, 0])
                        drop = min(.29, abs(v[2]))
                        gap = math.sqrt(.30**2-drop**2)
                        k['wrist_'+side] = [J['shoulder_'+side][0]+flat[0]*gap, J['shoulder_'+side][1]+flat[1]*gap,
                                            max(.035, J['shoulder_'+side][2]+math.copysign(drop, v[2]))]
                pole = unit(k['elbow_'+side])
                if side in previous:
                    pole = unit(add(mul(previous[side], .72), mul(pole, .28)))
                k['elbow_'+side] = pole
                previous[side] = pole
        # Smooth the hands over five frames wherever the arm is moving fast.
        for side in 'rl':
            path = [list(k['wrist_'+side]) for k in frames]
            for i in range(26, 56):
                k = frames[i]
                k['wrist_'+side] = [sum(path[i+j][c]*w for j,w in ((-2,.12),(-1,.24),(0,.28),(1,.24),(2,.12))) for c in range(3)]
        # Knees and elbows stay above the mat.
        for k in frames:
            for _ in range(6):
                J = solve(k, {})
                low = max(.035-J['elbow_r'][2], .035-J['elbow_l'][2], .045-J['knee_r'][2], .045-J['knee_l'][2])
                if low <= 0:
                    break
                for side in 'rl':
                    if J['elbow_'+side][2] < .035:
                        k['elbow_'+side] = unit(add(k['elbow_'+side], [0,0,.35]))
                    if J['knee_'+side][2] < .045:
                        k['knee_'+side] = unit(add(k['knee_'+side], [0,0,.25]))
        return frames

    # Ease the first and last standing frames of the roll into the turn's arm position.
    half = settle([roll(i) for i in range(END)]) + [turn(i/TURN) for i in range(TURN)]
    for i in range(8):
        w = ease((i+1)/9)
        for source,target in ((half[END-8+i],turn(0)),(half[7-i],mirrored(turn(1)))):
            for name in ('wrist_r','wrist_l','elbow_r','elbow_l','ankle_r','ankle_l'):
                source[name] = add(source[name],mul(sub(target[name],source[name]),w))
    keys = [(i/216,k) for i,k in enumerate(half)] + [((108+i)/216,mirrored(k)) for i,k in enumerate(half)]
    return dict(seconds=9, keys=keys, cam_az=22, cam_el=18,
                props=[dict(kind='box',center=[.17,.06,-.02],size=[3,1.5,.05])])


def rolling_sit_up():
    keys=[]
    for i in range(121):
        t=i/120;s=math.sin(math.pi*t)**2
        keys.append((t,_contact_rock(s)))
    return dict(seconds=3.6,keys=keys,cam_az=30,cam_el=22,props=[dict(kind='box',center=[0,0,-.02],size=[2.4,1.5,.05])])


def rolling_squat():
    stand=_contact_rock(0,0);stand.update(pelvis=[0,0,.975],wrist_r=[.25,-.16,1.05],wrist_l=[.25,.16,1.05],knee_r=[1,0,0],knee_l=[1,0,0])
    squat=_contact_rock(0,0);squat.update(pelvis=[-.18,0,.34],p1=65,p2=65,hp=10,wrist_r=[.28,-.16,.50],wrist_l=[.28,.16,.50])
    seat=_contact_rock(0,0)
    setup=[(0,stand),(.10,squat),(.20,seat)]
    keys=[(i/120,sample(setup,i/120)) for i in range(25)]
    for i in range(1,73):
        t=.20+.60*i/72;s=math.sin(math.pi*(t-.20)/.60)**2
        keys.append((t,_contact_rock(s,0)))
    close=[(0,seat),(.5,squat),(1,stand)]
    for i in range(1,25):
        t=.8+.2*i/24;keys.append((t,sample(close,(t-.8)/.2)))
    return dict(seconds=4.5,keys=keys,cam_az=30,cam_el=22,props=[dict(kind='box',center=[0,0,-.02],size=[2.4,1.5,.05])])


def shoulder_pop():
    def key(P,p1,p2,feet,hands,hp):
        return base_pose(pelvis=P,p1=p1,p2=p2,hp=hp,
          ankle_r=feet[0],ankle_l=feet[1],knee_r=[0,0,1],knee_l=[0,0,1],foot_r=[1,0,0],foot_l=[1,0,0],
          wrist_r=hands[0],wrist_l=hands[1],elbow_r=[0,-1,1],elbow_l=[0,1,1],
          hand_r=[1,0,0],hand_l=[1,0,0],palm_r=[0,0,-1],palm_l=[0,0,-1],grip_r=0,grip_l=0)
    seat=key([-.10,0,.12],0,0,[[.20,-.1,.08],[.20,.1,.08]],[[.15,-.2,.45],[.15,.2,.45]],0)
    rock=key([-.10,0,.25],-65,-82,[[.18,-.1,.42],[.18,.1,.42]],[[-.68,-.26,.035],[-.68,.26,.035]],40)
    shoulders=key([0,0,.40],-145,-115,[[.32,-.1,.68],[.32,.1,.68]],[[-.68,-.26,.035],[-.68,.26,.035]],50)
    pop=key([0,0,.435],-125,-100,[[.21,-.1,1.15],[.21,.1,1.15]],
            [[-.68,-.26,.035],[-.68,.26,.035]],44)
    flight=key([0,0,.30],-70,-56,[[.54,-.1,.57],[.54,.1,.57]],
               [[-.48,-.2,.25],[-.48,.2,.25]],22)
    for k,h in [(seat,0),(rock,0),(shoulders,0),(pop,.095),(flight,.16)]:
        k['lift']=h
    keys=[(0,seat),(.20,rock),(.38,shoulders),(.48,shoulders),
          (.56,pop),(.62,flight),(.73,seat),(.90,seat)]

    dense_keys=[]
    for i in range(121):
        t=i/120
        k=sample(keys,t)
        J=solve(k,{})
        low=min(J['pelvis'][2]-.09,J['spine'][2]-.09,J['chest'][2]-.10)
        k['pelvis'][2]+=.01+k.pop('lift')-low
        dense_keys.append((t,k))
    return dict(seconds=4,keys=dense_keys,cam_az=30,cam_el=22,props=[dict(kind='box',center=[0,0,-.02],size=[2.4,1.5,.05])])


def _agility_pose(P,pitch,feet,*,yaw=0,lead=1,touch=False,hands=None):
    u,l=trunk_frame(pitch,yaw);d=[math.cos(math.radians(yaw)),math.sin(math.radians(yaw)),0]
    shoulders=[[P[i]+.47*u[i]+sgn*.18*l[i] for i in range(3)] for sgn in (-1,1)]
    if hands is None:
        hands=[]
        for n,sgn in enumerate((-1,1)):
            swing=.12+(.09 if pitch>=30 else .22)*lead*(1 if n==1 else -1)
            hands.append([shoulders[n][i]+swing*d[i]+sgn*.06*l[i]+(-.27 if i==2 else 0) for i in range(3)])
    if touch:
        hands[0]=[P[0]+.50*d[0],P[1]+.50*d[1]-.20*l[1],.035]
    return base_pose(pelvis=P,p1=pitch,p2=pitch,hp=0,yaw=yaw,
      ankle_r=feet[0],ankle_l=feet[1],knee_r=[d[0],d[1],.4],knee_l=[d[0],d[1],.4],
      foot_r=d,foot_l=d,wrist_r=hands[0],wrist_l=hands[1],elbow_r=[-d[0],-d[1],-.6],elbow_l=[-d[0],-d[1],-.6],
      hand_r=d,hand_l=d,palm_r=[0,0,-1],palm_l=[0,0,-1],grip_r=0,grip_l=0)

def _contact_rock(s, feet_start=.20):
    from poses import add, sub, mul, cross, unit
    p1=-145*s;p2=-115*s
    u1,left=trunk_frame(p1);u2,_=trunk_frame(p2)
    spine=.24*u1[2];chest=spine+.26*u2[2]
    z=.01-min(-.09,spine-.09,chest-.10)
    P=[-.10+.10*s,0,z]
    # The tuck turns with the trunk: knees stay at the chest, heels near the seat.
    front=cross(left,u1)
    hip=sub(P,mul(u1,.03))
    seat_hip=.01+.09-.03
    q=min(1,s*2.5);q=q*q*(3-2*q)
    fwd=(feet_start+.10)*(1-q)+.35*q;up=(.08-seat_hip)*(1-q)-.09*q
    ankle=add(hip,add(mul(front,fwd),mul(u1,up)))
    ankle[2]=max(ankle[2],.08)
    line=sub(hip,ankle);pole=unit(cross(left,line))
    half=math.sqrt(sum(x*x for x in line))/2
    knee=add(mul(add(hip,ankle),.5),mul(pole,math.sqrt(.435**2-half**2)))
    wrist=add(mul(ankle,.70),mul(knee,.30))
    fields={}
    for side,sg in (('r',-1),('l',1)):
        fields.update({'ankle_'+side:[ankle[0],sg*.10,ankle[2]],'knee_'+side:pole,'foot_'+side:front,
                       'wrist_'+side:[wrist[0]+.04*front[0],sg*.15,wrist[2]+.04*front[2]],
                       'elbow_'+side:unit([-front[0]*.3,sg,-front[2]*.3]),'hand_'+side:unit([front[0],-sg*.4,front[2]]),
                       'palm_'+side:[0,-sg,0],'grip_'+side:.3})
    return base_pose(pelvis=P,p1=p1,p2=p2,hp=50*s,**fields)


EXERCISES = {
    "lateral-shuffle": lateral_shuffle,
    "carioca": carioca,
    "shuttle-sprint": shuttle_sprint,
    "crouch-run": crouch_run,
    "four-square-hops": four_square_hops,
    "hexagon-drill": hexagon_drill,
    "bear-plank": bear_plank,
    "bear-crawl": bear_crawl,
    "crab-walk": crab_walk,
    "inchworm": inchworm,
    "frogger": frogger,
    "shoulder-roll": shoulder_roll,
    "rolling-sit-up": rolling_sit_up,
    "rolling-squat": rolling_squat,
    "shoulder-pop": shoulder_pop,
}
