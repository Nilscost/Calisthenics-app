"""Plyometric bounds, hops and box drills for the R8 pose batch."""

import math
from poses import base_pose


def _pose(pelvis, right, left, *, p1=0, p2=0, arms=None):
    """A key with explicit ankle targets; all exercises keep the same fields per key."""
    opts = arms or {}
    return base_pose(pelvis=pelvis, p1=p1, p2=p2, hp=-4,
                     ankle_r=right[0], foot_r=right[1], knee_r=right[2],
                     ankle_l=left[0], foot_l=left[1], knee_l=left[2], **opts)


def _walk_back(keys, frame, x, count, y=0, stance=.09):
    # Step-to reset: a raised mid-swing key keeps the other foot planted.
    feet = [[x,y-stance,.08],[x,y+stance,.08]]
    stride = x/count
    keys.append((frame,_athlete(x,y,.94,feet[0][:],feet[1][:])))
    for j in range(count):
        for side in (0,1):
            moving = feet[side]
            for u in (.5,1):
                moving[0] = x-(j+u)*stride
                moving[2] = .225 if u==.5 else .08
                px = sum(v[0] for v in feet)/2
                frame += 5
                keys.append((frame,_athlete(px,y,.94,feet[0][:],feet[1][:])))
    return frame


def jump_lateral():
    keys = []
    for t,y in [(0,-.36),(44,.36)]:
        keys += [(t,_pair(0,y,stance=.067)),
                 (t+9,_pair(0,y,bend=.80,swing=-125,stance=.067))]
        _flight(keys,t+14,10,(0,y,0),(0,-y,0),stance=.067)
        catch = _pair(0,-y,bend=.80,swing=-18,stance=.067)
        keys += [(t+28,catch),(t+36,catch)]
    return _clip(keys,88,68)


def _forward(count, markers=False):
    stride = .82 if markers else (1.22 if count==1 else .95)
    stance = .065 if markers else .10
    props = [dict(kind='box',center=[i*stride+.3,0,.025],size=[.06,.25,.05])
             for i in range(count)] if markers else []
    keys = [(0,_pair(0,stance=stance)), (10,_pair(0,bend=.85,swing=-135,stance=stance))]
    frame = 16
    for j in range(count):
        end = (j+1)*stride
        n = 9 if markers else 12
        _flight(keys,frame,n,(end-stride,0,0),(end,0,0),.14 if markers else .08,stance)
        frame += n
        if j+1<count:
            keys.append((frame+3,_pair(end,bend=.50 if markers else .78,swing=-108,stance=stance)))
            frame += 6 if markers else 8
    catch = _pair(end,bend=.82,swing=-17,stance=stance)
    keys += [(frame+5,catch),(frame+21,catch)]
    finish = _walk_back(keys,frame+31,end,math.ceil(end/.42),stance=stance)
    return _clip(keys,finish+8,20,props,16)


def jump_broad(): return _forward(1)
def jump_broad_consecutive(): return _forward(3)
def cone_hops_front(): return _forward(4,True)


def cone_hops_lateral():
    props = [dict(kind='box',center=[.07,y,.025],size=[.22,.055,.05])
             for y in (-.72,-.24,.24,.72)]
    keys = [(0,_pair(0,-.96,stance=.065))]
    frame = 0
    for direction in (1,-1):
        y = -.96*direction
        keys.append((frame+6,_pair(0,y,bend=.55,swing=-105,stance=.065)))
        frame += 10
        for j in range(4):
            target = y+.48*direction
            _flight(keys,frame,8,(0,y,0),(0,target,0),.075,.065)
            y = target
            keys.append((frame+11,_pair(0,y,bend=.52,swing=-87,stance=.065)))
            frame += 14
        frame += 5
        keys.append((frame,_pair(0,y,stance=.065)))
    return _clip(keys,frame+5,70,props,15)


def _one(x, y, bend, swing, lead=.14, right=True):
    # y is the planted foot, not the pelvis centre.
    sign = 1 if right else -1
    free = [x+lead,y+.16*sign,.37]
    support = [x,y,.08]
    return _athlete(x-.11*bend,y+.045*sign,.955-.17*bend,
                    support if right else free,free if right else support,
                    6+19*bend,swing)


def skater_bound():
    keys = []
    for t,sign in [(0,1),(35,-1)]:
        y = -.52*sign
        def catch(bend):
            back = [-.43,y-.115*sign,.24]
            stance = [0,y,.08]
            return _athlete(-.10*bend,y+.06*sign,.94-.21*bend,
                            stance if sign==1 else back,back if sign==1 else stance,
                            12+21*bend,-106 if sign==1 else -22,-22 if sign==1 else -106)
        keys += [(t,catch(.82)),(t+9,catch(.82)),(t+14,catch(1))]
        for i in range(12):
            u = i/11
            rise = 4.905*(11/24)**2*u*(1-u)
            cy = y*(1-2*u)
            spread = .105*sign*math.sin(math.pi*u)
            take = [-.27*u,cy-spread,.08+rise+.22*u]
            land = [-.27*(1-u),cy+spread,.08+rise+.22*(1-u)]
            keys.append((t+19+i,_athlete(0,cy+.065*sign*(1-2*u),.94+rise,
                         take if sign==1 else land,land if sign==1 else take,
                         10,-65-sign*math.cos(math.pi*u)*43,-65+sign*math.cos(math.pi*u)*43)))
    return _clip(keys,70,58)


def _hop(keys, t, a, b, n, cycle=False):
    for j in range(n+1):
        u = j/n
        x,y = [v+(w-v)*u for v,w in zip(a,b)]
        rise = 4.905*(n/24)**2*u*(1-u)
        lift = math.sin(math.pi*u)
        dx = -.18*math.sin(math.tau*u)*lift if cycle else 0
        keys.append((t+j,_athlete(x,y+.045,.955+rise,
                     [x+dx,y,.08+rise+(.24 if cycle else .07)*lift],
                     [x+.14+.17*lift,y+.16,.37+rise+.10*lift],
                     8,14-42*u)))


def _single_run(points, *, stick=False, cycle=False, props=None):
    x,y = points[0]
    keys = [(0,_one(x,y,0,-80)),(9,_one(x,y,.91,-115))]
    frame = 15
    for dest in points[1:]:
        _hop(keys,frame,(x,y),dest,11,cycle)
        x,y = dest
        frame += 11
        keys.append((frame+4,_one(x,y,.87,-78)))
        if dest!=points[-1]:
            frame += 9
    keys.append((frame+4+(48 if stick else 9),_one(x,y,.87,-78)))
    frame = keys[-1][0]+9
    keys.append((frame,_one(x,y,0,-80)))
    # Lower the free leg before the walking reset. The start and end
    # points share a lane so there is no lateral slide across the seam.
    frame = _walk_back(keys,frame+9,x,math.ceil(x/.40),y+.09)
    return _clip(keys,frame+12,41 if props else 23,props,19 if props else 12)


def hop_single_leg_stick():
    return _single_run([(0,-.09),(.76,-.09)],stick=True)


def hop_single_leg_lateral():
    keys = []
    for i in range(4):
        y = -.165 if i%2==0 else .165
        keys.append((i*16,_one(0,y,.6,-80)))
        _hop(keys,i*16+4,(0,y),(0,-y),8)
    line = dict(kind='box',center=[.07,0,.002],size=[.65,.025,.004])
    return _clip(keys,64,61,[line],17)


def zigzag_hop():
    lines = [dict(kind='box',center=[1,y,.002],size=[2.5,.022,.004]) for y in (-.25,.25)]
    return _single_run([(.5*i,.25 if i%2 else -.25) for i in range(5)],props=lines)


def bounding_single_leg():
    return _single_run([(.84*i,-.09) for i in range(4)],cycle=True)


def bounding_alternate():
    # Land on the leg that drove forward; keep that foot planted while
    # the other knee comes through for the next flight.
    keys = [(0,_pair(0)),(8,_athlete(-.05,0,.82,[0,-.09,.08],[.08,.09,.25],18,-100))]
    x,t = .15,14
    for j in range(4):
        for i in range(12):
            u = i/11
            px = x+.78*u
            lift = math.sin(math.pi*u)
            rise = 4.905*(11/24)**2*u*(1-u)
            front = [px+.15+.17*lift,.09,.08+rise+.30*(1-u)+.19*lift]
            rear = [px-.15-.20*lift,-.09,.08+rise+.27*u+.08*lift]
            if j%2:
                front[1],rear[1] = -.09,.09
            keys.append((t+i,_athlete(px,0,.946+rise,
                         front if j%2 else rear,rear if j%2 else front,
                         10,-109 if j%2 else -12,-12 if j%2 else -109)))
        x += .93
        free = [x-.24,.09 if j%2 else -.09,.40]
        stance = [x,-.09 if j%2 else .09,.08]
        keys.append((t+14,_athlete(x,0,.852,stance if j%2 else free,
                                    free if j%2 else stance,16,-67,-67)))
        x += .15
        t += 18
    finish = _walk_back(keys,t+7,x-.15,10)
    return _clip(keys,finish+8,24)


def _athlete(x, y, z, right, left, pitch=6, swing=-80, other=None):
    # Arm angles are measured from forward, not from the hanging position.
    arms = {}
    for side, sign, angle in [('r',-1,swing), ('l',1,swing if other is None else other)]:
        a = math.radians(angle)
        arms['wrist_'+side+'_rel'] = [.53*math.cos(a),sign*.10,.53*math.sin(a)]
        arms['hand_'+side] = [math.cos(a),0,math.sin(a)]
        arms['elbow_'+side] = [-.55,sign*.25,-.65]
    return _pose([x,y,z],(right,[1,0,0],[1,-.06,0]),(left,[1,0,0],[1,.06,0]),
                 p1=pitch,p2=pitch,arms=arms)


def _clip(keys, frames, az=26, props=None, el=12):
    # The takeoff and touchdown samples bracket real flight, not a long
    # interpolation from the bottom of one squat to the next.
    from poses import sample, solve
    timed = [(i/frames,p) for i,p in keys]
    poses = []
    for i in range(frames):
        k = sample(timed,i/frames)
        # Avoid collapsing the elbow when interpolating a long arm sweep.
        for side in 'lr':
            reach = k['wrist_'+side+'_rel']
            radius = math.hypot(reach[0],reach[2])
            if radius < .47:
                for axis in (0,2):
                    reach[axis] *= .47/radius
        joints = solve(k,{})
        for side in 'lr':
            k['hand_'+side] = [(w-e)/.27 for w,e in zip(joints['wrist_'+side],
                                                        joints['elbow_'+side])]
        poses.append((i/frames,k))
    return dict(seconds=frames/24,keys=poses,cam_az=az,cam_el=el,props=props or [])


def _pair(x, y=0, base=0, bend=0, swing=-80, stance=.09):
    return _athlete(x-.15*bend,y,base+.972-.255*bend,
                    [x,y-stance,base+.08],[x,y+stance,base+.08],
                    3+29*bend,swing)


def _flight(keys, frame, n, start, end, tuck=.09, stance=.09):
    # Ballistic pelvis with an independent knee tuck for obstacle clearance.
    for j in range(n+1):
        u = j/n
        x,y,h = [a+(b-a)*u for a,b in zip(start,end)]
        rise = 4.905*(n/24)**2*u*(1-u)
        lift = tuck*math.sin(math.pi*u)
        z = h+.08+rise+lift
        keys.append((frame+j,_athlete(x,y,h+.965+rise,[x,y-stance,z],
                     [x,y+stance,z],6+70*lift,22-40*u)))


def box_step_off_landing():
    # Use the same 30 cm step and planted recovery as the depth jump,
    # but absorb and freeze instead of rebounding.
    ref = depth_jump()
    keys = [(i,k) for i,(_,k) in enumerate(ref['keys']) if i<=18]
    catch = _pair(.09,bend=.9,swing=-12,stance=.10)
    keys += [(24,catch),(72,catch)]
    keys += [(i+34,k) for i,(_,k) in enumerate(ref['keys']) if i>=51]
    return _clip(keys,244,28,ref['props'])


def _push_off(switch):
    box = dict(kind='box',center=[0,0,.10],size=[.52,.62,.20])
    keys = []
    for step in range(2):
        side = step if switch else 0
        def key(z, on, off, angle):
            feet = [on,off] if not side else [off,on]
            return _athlete(-.24 if switch else -.06,0,z,
                            [feet[0][0],-.10,feet[0][1]],
                            [feet[1][0],.10,feet[1][1]],9,angle)
        low = (-.53,.08) if switch else (.18,.45)
        deck = (-.07,.28)
        start = 26*step
        keys.append((start,key(.86 if switch else 1.01,deck,low,-110)))
        keys.append((start+4,key(.919 if switch else 1.173,deck,low,-4)))
        # Lift the trailing foot vertically before it crosses the near edge.
        for i in range(13):
            u = i/12
            rise = 4.905*.25*u*(1-u)
            if switch:
                v = max(0,min(1,(u-.25)*2))
                on = (-.07-.46*v,.28+rise-.20*max(0,4*u-3))
                off = (-.53+.46*v,.08+rise+.20*min(1,4*u))
                z = .919+rise+.11*math.sin(math.pi*u)
            else:
                on, off = (-.07,.28+rise),(.18,.45+rise)
                z = 1.173+rise
            keys.append((start+5+i,key(z,on,off,22-42*u)))
        if switch:
            side = 1-side
        keys.append((start+21,key(.86 if switch else 1.01,deck,low,-79)))
        keys.append((start+25,key(.86 if switch else 1.01,deck,low,-110)))
    return _clip(keys,52,35,[box])


def box_push_off_alternating(): return _push_off(True)
def box_push_off_single(): return _push_off(False)


def _box_jump(rebound):
    box = dict(kind='box',center=[.36,0,.125],size=[.60,.68,.25])
    floor, deck = (-.32,0,0),(.30,0,.25)
    keys = [(0,_pair(*floor)),(11,_pair(*floor,bend=1,swing=-132))]
    _flight(keys,17,11,floor,deck,.19)
    keys += [(33,_pair(*deck,bend=.63,swing=-22)),(45,_pair(*deck))]
    if rebound:
        keys.append((53,_pair(*deck,bend=.45,swing=-110)))
        _flight(keys,58,12,deck,floor,.18)
        keys.append((73,_pair(*floor,bend=.63,swing=-98)))
        _flight(keys,77,11,floor,deck,.19)
        keys += [(93,_pair(*deck,bend=.63,swing=-22)),(106,_pair(*deck))]
    # Step backward off the same face, one foot at a time. Keep the toes
    # high until the whole foot has passed the edge.
    t = keys[-1][0]
    for i,x,z,rx,rz,lx,lz in [(7,.22,1.18,.25,.43,.30,.33),
                              (15,.11,1.11,-.32,.43,.30,.33),
                              (24,-.09,.918,-.32,.08,.30,.33),
                              (32,-.26,.935,-.32,.08,.22,.44),
                              (40,-.32,.95,-.32,.08,-.32,.44)]:
        keys.append((t+i,_athlete(x,0,z,[rx,-.09,rz],[lx,.09,lz],14,-56)))
    keys.append((t+49,_pair(*floor)))
    return _clip(keys,t+55,24,[box])


def box_jump(): return _box_jump(False)
def box_jump_rebound(): return _box_jump(True)


def depth_jump():
    import math

    # Source cue sequence: a lead-foot step off the ~30 cm box, both feet
    # descend under gravity, a short bilateral absorption, immediate vertical
    # rebound, second landing, recovery and an unhurried walk back to the box.
    # The rebound and landing occupy the opening phase; the return uses planted steps.
    seconds = 8.75  # 210 frames at 24 fps, so authored seconds map exactly.
    fps = 24
    h = .30
    box = dict(kind="box", center=[-.42, 0, h / 2], size=[.60, .62, h])

    def arms(angle_deg, radius=.54):
        # Sweep on a near-constant shoulder radius to keep elbows extended.
        # Hands point with the forearms, avoiding a fixed-world-axis wrist kink.
        theta = math.radians(angle_deg)
        wx, wz = radius * math.cos(theta), radius * math.sin(theta)
        right = [wx, -.12, wz]; left = [wx, .12, wz]
        return dict(wrist_r_rel=right, wrist_l_rel=left,
                    elbow_r=[-.15, -.03, -.18], elbow_l=[-.15, .03, -.18],
                    hand_r=[v / math.sqrt(sum(x * x for x in right)) for v in right],
                    hand_l=[v / math.sqrt(sum(x * x for x in left)) for v in left])

    def rotate(v, yaw):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        return [c*v[0]-s*v[1], s*v[0]+c*v[1], v[2]]

    def pose(x, y, z, r, l, *, p=0, arm=(-85, .51), yaw=0, headings=None):
        headings = headings or (yaw, yaw)
        aa = {k:rotate(v,yaw) for k,v in arms(*arm).items()}
        aa.update(palm_r=rotate([0,1,0],yaw), palm_l=rotate([0,-1,0],yaw))
        value = _pose([x,y,z], (r,rotate([1,0,0],headings[0]),rotate([1,-.15,0],yaw)),
                      (l,rotate([1,0,0],headings[1]),rotate([1,.15,0],yaw)), p1=p,p2=p,arms=aa)
        value['yaw']=yaw
        return value

    keys_by_frame = {}
    def put(frame, value): keys_by_frame[int(frame)] = value

    top = pose(-.30, 0, h + .975,
               [-.30, -.10, h + .08], [-.30, .10, h + .08])
    put(0, top)

    # Step the lead foot forward beyond the box edge while the rear foot stays
    # level on the box; then the rear foot walks off without a push-off jump.
    lead_step = pose(-.18, 0, 1.25, [.02, -.10, h + .08], [-.30, .10, h + .08],
                     p=4, arm=(-105, .54))
    rear_edge = pose(-.06, 0, 1.25, [.02, -.10, h + .08], [-.16, .10, h + .08],
                     p=4, arm=(-105, .54))
    rear_off = pose(.02, 0, 1.25, [.02, -.10, h + .08], [.02, .10, h + .08],
                    p=4, arm=(-105, .54))
    put(5, lead_step); put(9, rear_edge); put(12, rear_off)

    # Gravity drop from ankle height .38 m to .08 m: about .247 s. Both feet
    # share the same vertical path, avoiding a single-foot floor catch.
    drop_start, impact, g = 12 / fps, 18 / fps, 9.81
    x0, x1, z0, z_floor = .02, .09, 1.25, .08
    for frame in range(12, 19):
        time_s = frame / fps
        dt = time_s - drop_start
        z = max(z_floor, h + .08 - .5 * g * dt * dt)
        u = dt / (impact - drop_start)
        x = x0 + (x1 - x0) * u
        pelvis_z = z0 - .5 * g * dt * dt
        pitch = 4 + 5 * u
        put(frame, pose(x, 0, pelvis_z, [x, -.10, z], [x, .10, z],
                        p=pitch, arm=(-105 + 7 * u, .54)))

    # Absorb with a modest hip/knee bend, then extend into takeoff by 1.0 s.
    # Bilateral feet stay anchored for .25 s; arms swing from back to overhead.
    for frame in range(18, 25):
        u = (frame - 18) / 6
        if u <= 1 / 3:
            s = u * 3
            pelvis_z = .94 + (.80 - .94) * (s * s * (3 - 2 * s))
        else:
            # Hermite extension from the absorption trough (zero velocity) to
            # the ballistic launch state. Position and velocity meet the
            # airborne arc rather than ease-to-stop then jump instantaneously.
            s = (u - 1 / 3) * 1.5
            duration = 4 / fps
            start_z, launch_z, launch_v = .80, .97, g * .625 / 2
            h00 = 2 * s**3 - 3 * s**2 + 1
            h01 = -2 * s**3 + 3 * s**2
            h11 = s**3 - s**2
            pelvis_z = h00 * start_z + h01 * launch_z + h11 * duration * launch_v
        # Start the forward drive at first contact and carry it through the
        # first airborne frames. This gives the arms a smoother stroke than
        # reaching overhead before takeoff, while still reaching overhead near
        # the rebound apex.
        arm_angle = -98 + (32 + 98) * u
        pitch = 13 * (1 - u)
        put(frame, pose(.09, 0, pelvis_z, [.09, -.10, z_floor], [.09, .10, z_floor],
                        p=pitch, arm=(arm_angle, .54)))

    # A .625 s ballistic COM/pelvis arc gives a .479 m rise under g=9.81.
    # One authored key per frame preserves gravity-shaped acceleration and
    # prevents a visually weightless apex hold. Arms lower toward landing.
    # The landing height is ~.94 m; launch is a distinct extended state above
    # it. Do not reuse the drop's ballistic impact height for rebound takeoff.
    takeoff, flight, takeoff_z = 24 / fps, .625, .97
    v0 = g * flight / 2
    for frame in range(24, 40):
        time_s = frame / fps
        dt = time_s - takeoff
        rise = v0 * dt - .5 * g * dt * dt
        rise = max(0.0, rise)
        u = dt / flight
        if frame <= 26:
            arm_angle = 32 + (79 - 32) * ((frame - 24) / 2)
        else:
            arm_angle = 79 + (45 - 79) * ((frame - 26) / 13)
        p = 3 + 4 * u
        ankle_z = z_floor + 1.03 * rise
        put(frame, pose(.09, 0, takeoff_z + rise,
                        [.09, -.10, ankle_z], [.09, .10, ankle_z], p=p, arm=(arm_angle, .54)))

    # Second landing and recovery: arms come down as the figure stands before
    # the planted turn and sequential step-up restore the initial pose.
    for frame in range(39, 52):
        u = (frame - 39) / 12
        if u <= .35:
            s = u / .35
            z = takeoff_z + (.84 - takeoff_z) * (s * s * (3 - 2 * s))
        else:
            s = (u - .35) / .65
            z = .84 + (.975 - .84) * (s * s * (3 - 2 * s))
        arm_angle = 45 + (-85 - 45) * u
        put(frame, pose(.09, 0, z, [.09, -.10, z_floor], [.09, .10, z_floor],
                        p=8 * (1 - u), arm=(arm_angle, .51)))
    # A short forward step gives room to turn on the floor. Each swing
    # foot is lifted; the supporting sole and its heading stay planted.
    feet = [[.09,-.10,.08],[.09,.10,.08]]
    headings = [0.,0.]
    def ease(t): return t*t*(3-2*t)
    def step(first,last,side,target,*,start_center,end_center,z,yaw0,yaw1,lift=.065):
        old=feet[side][:]; old_heading=headings[side]
        for frame in range(first,last+1):
            q=(frame-first)/(last-first); u=ease(q)
            moving=[old[k]+(target[k]-old[k])*u for k in range(3)]
            moving[2]+=lift*math.sin(math.pi*q)
            pair=[v[:] for v in feet];pair[side]=moving
            hh=headings[:];hh[side]=old_heading+(yaw1-old_heading)*u
            center=[start_center[k]+(end_center[k]-start_center[k])*u for k in range(2)]
            put(frame,pose(*center,z,pair[0],pair[1],yaw=yaw0+(yaw1-yaw0)*u,headings=hh))
        feet[side]=target[:]; headings[side]=yaw1

    step(51,60,0,[.27,-.10,.08],start_center=[.09,0],end_center=[.18,0],z=.96,yaw0=0,yaw1=0)
    step(60,69,1,[.27,.10,.08],start_center=[.18,0],end_center=[.27,0],z=.96,yaw0=0,yaw1=0)

    def turn(first,last,center,height,yaw0,stance):
        for j in range(5):
            side=j%2; angle=yaw0+min(j+1,4)*45
            offset=rotate([0,(-1 if side==0 else 1)*stance,0],angle)
            target=[center[0]+offset[0],center[1]+offset[1],height+.08]
            step(round(first+(last-first)*j/5),round(first+(last-first)*(j+1)/5),side,target,
                 start_center=center,end_center=center,z=height+.96,
                 yaw0=yaw0+min(j,4)*45,yaw1=angle,lift=.065)
    turn(69,104,[.27,0],0,0,.10)

    # Lift before advancing over the solid box edge, then lower onto it.
    # Body weight transfers over the lead leg before the rear leg comes up.
    waypoints=[(104,.27,.96,[[.27,.10,.08],[.27,-.10,.08]]),
               (115,.23,.94,[[.27,.10,.48],[.27,-.10,.08]]),
               (127,.13,.90,[[-.42,.075,.48],[.27,-.10,.08]]),
               (132,.08,.91,[[-.42,.075,.38],[.27,-.10,.08]]),
               (142,-.26,1.16,[[-.42,.075,.38],[.19,-.10,.48]]),
               (152,-.42,1.26,[[-.42,.075,.38],[-.42,-.075,.48]]),
               (157,-.42,1.26,[[-.42,.075,.38],[-.42,-.075,.38]])]
    for index in range(len(waypoints)-1):
        f0,x0,z0,pair0=waypoints[index];f1,x1,z1,pair1=waypoints[index+1]
        for frame in range(f0,f1+1):
            u=ease((frame-f0)/(f1-f0))
            pair=[[aa+(bb-aa)*u for aa,bb in zip(a,b)] for a,b in zip(pair0,pair1)]
            put(frame,pose(x0+(x1-x0)*u,0,z0+(z1-z0)*u,*pair,yaw=180,headings=[180,180]))
    feet=[v[:] for v in waypoints[-1][3]];headings=[180.,180.]
    turn(157,192,[-.42,0],h,180,.075)
    step(192,200,1,[-.30,.10,.38],start_center=[-.42,0],end_center=[-.36,0],z=1.26,yaw0=360,yaw1=360,lift=.045)
    step(200,208,0,[-.30,-.10,.38],start_center=[-.36,0],end_center=[-.30,0],z=1.26,yaw0=360,yaw1=360,lift=.045)
    end=pose(-.30,0,1.275,feet[0],feet[1],yaw=360)
    put(210,end)

    keys = [(frame / (seconds * fps), value) for frame, value in sorted(keys_by_frame.items())]
    # Sample exactly on the 24 fps grid with linear interpolation, then resolve
    # each elbow/wrist pair and point the hand along its forearm. This avoids
    # both eased ballistic phases and wrist kinks between sparse return keys.
    from poses import sample, solve
    dense_keys = []
    frame_count = round(seconds * fps)
    for frame in range(frame_count):
        t = frame / frame_count
        value = sample(keys, t)
        joints = solve(value, {})
        for side in ("r", "l"):
            forearm = [joints[f"wrist_{side}"][i] - joints[f"elbow_{side}"][i] for i in range(3)]
            length = math.sqrt(sum(component * component for component in forearm))
            value[f"hand_{side}"] = [component / length for component in forearm]
        dense_keys.append((t, value))
    return dict(seconds=seconds, keys=dense_keys, cam_az=28, cam_el=12, props=[box],
                motion_profile="depth-jump-ballistic-planted-return-v3")


EXERCISES = {
    "jump-lateral": jump_lateral,
    "jump-broad": jump_broad,
    "jump-broad-consecutive": jump_broad_consecutive,
    "cone-hops-front": cone_hops_front,
    "cone-hops-lateral": cone_hops_lateral,
    "skater-bound": skater_bound,
    "hop-single-leg-stick": hop_single_leg_stick,
    "hop-single-leg-lateral": hop_single_leg_lateral,
    "zigzag-hop": zigzag_hop,
    "bounding-alternate": bounding_alternate,
    "bounding-single-leg": bounding_single_leg,
    "box-step-off-landing": box_step_off_landing,
    "box-push-off-alternating": box_push_off_alternating,
    "box-push-off-single": box_push_off_single,
    "box-jump": box_jump,
    "box-jump-rebound": box_jump_rebound,
    "depth-jump": depth_jump,
}