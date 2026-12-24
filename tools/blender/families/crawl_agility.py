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
    return dict(kind="box", center=[0, 0, -.025], size=[2.4, 1.5, .05])


def shoulder_roll():
    def key(P,p1,p2,feet,hands,*,hp=0,yaw=0,roll=0,knee=(0,0,1)):
        return base_pose(pelvis=P,p1=p1,p2=p2,hp=hp,yaw=yaw,roll=roll,
          ankle_r=feet[0],ankle_l=feet[1],knee_r=list(knee),knee_l=list(knee),
          foot_r=[1,0,0],foot_l=[1,0,0],wrist_r=hands[0],wrist_l=hands[1],
          elbow_r=[0,-1,4],elbow_l=[0,1,4],hand_r=[-1,0,0],hand_l=[1,0,0],
          palm_r=[0,0,-1],palm_l=[0,0,-1],grip_r=0,grip_l=0)
    def anchored(C,p1,p2,feet,hands,*,hp=65,yaw=20,roll=0):
        u1,_=trunk_frame(p1,yaw,roll);u2,_=trunk_frame(p2,yaw,roll)
        P=[C[i]-.24*u1[i]-.26*u2[i] for i in range(3)]
        return key(P,p1,p2,feet,hands,hp=hp,yaw=yaw,roll=roll)
    start=key([-.70,0,.975],0,0,[[-.70,-.10,.08],[-.70,.10,.08]], [[-.55,-.20,1.02],[-.55,.20,1.02]],knee=(1,0,0))
    crouch=anchored([-.15,0,.40],70,85,[[-.40,-.10,.08],[-.40,.10,.08]], [[0,-.22,.035],[0,.22,.035]],hp=10,yaw=0)
    shoulder=anchored([.02,-.10,.31],115,135,[[-.32,-.15,.48],[-.24,.08,.50]], [[.02,-.30,.035],[.15,.10,.035]],roll=35)
    inverted=anchored([.18,0,.29],165,185,[[.10,-.05,.92],[.12,.15,.90]], [[.02,-.30,.035],[.15,.10,.035]],roll=22)
    back=anchored([.35,.10,.11],225,245,[[.53,.10,.67],[.55,.30,.65]], [[.10,-.35,.25],[.05,.55,.25]],roll=0)
    seat=anchored([.60,.20,.48],300,315,[[.75,.10,.08],[.75,.30,.08]], [[.82,.02,.38],[.82,.38,.38]],hp=35,roll=0)
    stand=key([1.05,.30,.975],360,360,[[1.05,.20,.08],[1.05,.40,.08]], [[1.20,.10,1.02],[1.20,.50,1.02]],knee=(1,0,0))
    keys=[(0,start),(.08,crouch),(.17,shoulder),(.25,inverted),(.35,back),(.43,seat),(.54,stand)]
    # The full turn has ended. Reset the angle without changing its orientation.
    reset=dict(stand,p1=0,p2=0)
    # Lift each foot in turn while walking backward around the short diagonal path.
    right=[1.05,.20,.08];left=[1.05,.40,.08]
    keys.append((.56,reset))
    steps=6
    for n in range(steps):
        for side in (0,1):
            progress=(n+(side+1)/2)/steps
            x=1.05-1.75*progress;y=.30*(1-progress)
            target=[x,y+(-.10 if side==0 else .10),.08]
            before=[right[:],left[:]];after=[right[:],left[:]];after[side]=target
            lifted=[before[0][:],before[1][:]];lifted[side]=[target[0],target[1],.22]
            time=.57+.40*(n*2+side)/(steps*2)
            P=[(before[0][0]+before[1][0]+target[0])/3,(before[0][1]+before[1][1]+target[1])/3,.78]
            hands=[[P[0]+.15,P[1]-.20,1.0],[P[0]+.15,P[1]+.20,1.0]]
            keys.append((time,key(P,0,0,lifted,hands,knee=(1,0,0))))
            P=[(after[0][0]+after[1][0])/2,(after[0][1]+after[1][1])/2,.78]
            hands=[[P[0]+.15,P[1]-.20,1.0],[P[0]+.15,P[1]+.20,1.0]]
            keys.append((time+.015,key(P,0,0,after,hands,knee=(1,0,0))))
            right,left=after
    keys.append((.99,start))
    # Keep the completed turn through the reset. An explicit t=1 key avoids
    # interpolating 360 back through 0 before the playback loop wraps.
    keys=[(t,dict(k,p1=k['p1']+360,p2=k['p2']+360) if .56<=t<.99 else k) for t,k in keys]
    keys[-1]=(.99,dict(start,p1=360,p2=360))
    keys.append((1.0,dict(start,p1=360,p2=360)))
    for t,k in keys:
        if .08 <= t <= .17:
            k['hand_r']=[-1,0,0]
    # Preserve head clearance between the keyed shoulder/back contacts too.
    arc=[]
    for i in range(136):
        t=.54*i/135
        k=sample(keys,t)
        joints=solve(k,{})
        k['pelvis'][2]+=max(0,.145-joints['head'][2])
        arc.append((t,k))
    keys=arc+[(t,k) for t,k in keys if t>.54]
    return dict(seconds=9,keys=keys,cam_az=30,cam_el=22,props=[dict(kind='box',center=[.2,.1,-.025],size=[3,1.5,.05])])


def rolling_sit_up():
    keys=[]
    for i in range(121):
        t=i/120;s=math.sin(math.pi*t)**2
        keys.append((t,_contact_rock(s)))
    return dict(seconds=3.6,keys=keys,cam_az=30,cam_el=22,props=[dict(kind='box',center=[0,0,-.025],size=[2.4,1.5,.05])])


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
    return dict(seconds=4.5,keys=keys,cam_az=30,cam_el=22,props=[dict(kind='box',center=[0,0,-.025],size=[2.4,1.5,.05])])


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
    return dict(seconds=4,keys=dense_keys,cam_az=30,cam_el=22,props=[dict(kind='box',center=[0,0,-.025],size=[2.4,1.5,.05])])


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
    p1=-145*s;p2=-115*s
    u1,_=trunk_frame(p1);u2,_=trunk_frame(p2)
    spine=.24*u1[2];chest=spine+.26*u2[2]
    z=.01-min(-.09,spine-.09,chest-.10)
    P=[-.10+.10*s,0,z]
    ax=feet_start*(1-s)-.35*s;az=.08+.37*s
    return base_pose(pelvis=P,p1=p1,p2=p2,hp=50*s,
      ankle_r=[ax,-.10,az],ankle_l=[ax,.10,az],knee_r=[0,0,1],knee_l=[0,0,1],foot_r=[1,0,0],foot_l=[1,0,0],
      wrist_r=[ax,-.13,az+.07],wrist_l=[ax,.13,az+.07],elbow_r=[0,-1,1],elbow_l=[0,1,1],
      hand_r=[1,0,0],hand_l=[1,0,0],palm_r=[0,0,-1],palm_l=[0,0,-1],grip_r=0,grip_l=0)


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