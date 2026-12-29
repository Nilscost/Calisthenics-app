"""Conditioning and locomotor drills added in R8."""
import math

from poses import base_pose, both


def _pushup_line(angle, knee_hint=(0, 0, -1)):
    """A genuine press line with the same planted feet and hand contacts throughout."""
    a = math.radians(angle)
    pelvis = [-.80 + .8998*math.cos(a), 0, .08 + .8998*math.sin(a)]
    return base_pose(pelvis=pelvis, p1=90-angle, p2=90-angle, hp=-8,
        ankle_l=[-.80,.10,.08], ankle_r=[-.80,-.10,.08],
        foot_l=[.95,0,-.3], foot_r=[.95,0,-.3], knee_l=list(knee_hint), knee_r=list(knee_hint),
        wrist_l=[.25,.23,.035], wrist_r=[.25,-.23,.035],
        elbow_l=[-.6,.7,1], elbow_r=[-.6,-.7,1],
        hand_l=[1,0,0], hand_r=[1,0,0], palm_l=[0,0,-1], palm_r=[0,0,-1],
        grip_l=0, grip_r=0)


def _stride(x, y, z, right, left, drive, power=False):
    p = base_pose(pelvis=[x, y, z], p1=4, p2=4, hp=-3)
    for side, sign, (ax, ay, az) in (('r', -1, right), ('l', 1, left)):
        p['ankle_'+side] = [ax, ay, az]
        p['knee_'+side] = [1, 0, 0]
        p['foot_'+side] = [1, 0, -min(.8, (az-.08)*1.4)]
        u = drive*sign
        p['wrist_'+side+'_rel'] = [.17+.237*u, sign*.04, -.21+(.29 if power else .20)*u]
        p['elbow_'+side] = [-1, sign*.15, -1]
        p['hand_'+side] = [1, 0, .65+.47*u]
        p['grip_'+side] = .53
    return p


def _running_cycle(mode):
    keys = []
    for i in range(72):
        t = i/72
        drive = math.sin(2*math.pi*t)
        feet = []
        for sign in (-1, 1):
            q = max(0, -sign*drive)**2
            x, z = (-.235*q, .08+.694*q) if mode == 'butt' else (.417*q, .08+.442*q)
            feet.append((x, sign*.09, z))
        p = _stride(0, .018*drive, .937+.036*drive**2, *feet, drive)
        keys.append((t, p))
    return dict(seconds=.92 if mode == 'butt' else 1.08, keys=keys, cam_az=24, cam_el=9, props=[])


def _thrust(style):
    def stage(x, z, pitch, right, left, wx=.25, wz=.035):
        p = base_pose(pelvis=[x, 0, z], p1=pitch, p2=pitch, hp=-.09*pitch,
                      **both(wrist=[wx, .225, wz], elbow=[-1, .45, .3],
                             hand=[1, 0, 0], palm=[0, 0, -1], grip=0))
        a = math.radians(pitch)
        for side, sign, (ax, az, toe) in (('r', -1, right), ('l', 1, left)):
            p['ankle_'+side] = [ax, sign*.10, az]
            p['foot_'+side] = [1-.55*toe, 0, -toe]
            p['knee_'+side] = [z-.03*math.cos(a)-az, 0, ax-x+.03*math.sin(a)]
        return p

    flat, air, back = (0, .08, 0), (-.55, .285, .8), (-1.065, .195, 1)
    stand = stage(0, .975, 0, flat, flat, .035, .88)
    stand.update(both(hand=[0, 0, -1], palm=[0, -1, 0]))
    low = stage(-.17, .73, 45, flat, flat, .25, .58)
    crouch = stage(-.245, .525, 82, flat, flat)
    top = stage(-.206, .462, 72.7, back, back)
    out = [stand, low, crouch]
    if style == 'step':
        out.extend([stage(-.23, .545, 84, air, flat), stage(-.235, .525, 82, back, flat),
                    stage(-.235, .531, 82, back, air)])
    else:
        out.append(stage(-.23, .545, 84, air, air))
    poses = out + [top]
    if style == 'sprawl':
        sunk = stage(-.17, .16, 89, back, back)
        sunk.update(p2=44, hp=-15)
        poses.extend([sunk, top])
    elif style == 'tee':
        prone = stage(-.17, .115, 90, back, back)
        spread = dict(prone, **both(wrist=[.30, .747, .16], hand=[0, 1, 0]))
        poses.extend([prone, spread, spread, prone, top])
    else:
        poses.append(top)
    poses.extend(reversed(out[1:]))
    if style == 'clap':
        def overhead(h):
            p = stage(0, .975+h, 0, (0, .08+h, 0), (0, .08+h, 0), 0, 1.979+h)
            p.update(both(wrist=[0, .022, 1.979+h], hand=[0, 0, 1], palm=[0, -1, 0]))
            return p
        swing = stage(-.06, .89, 14, flat, flat, .57, 1.44)
        swing.update(both(hand=[1, 0, .3], palm=[0, -1, 0], elbow=[0, .4, -1]))
        poses.extend([swing, overhead(0), overhead(.14), overhead(0), swing])
    seconds = dict(step=5.5, jump=3.1, sprawl=3.2, tee=6, clap=3.65)[style]
    return dict(seconds=seconds, keys=[(i/len(poses), p) for i, p in enumerate(poses)],
                cam_az=23, cam_el=29 if style == 'tee' else 14, props=[])


def squat_thrust_step_back(): return _thrust('step')
def squat_thrust(): return _thrust('jump')
def sprawl(): return _thrust('sprawl')
def burpee(): return _thrust('clap')


def _burpee_pushup_cycle():
    """Full burpee with planted push-up, foot return, loaded jump and landing."""
    stand, crouch, _air, high = _thrust_stages()
    def knee_guides(pose):
        # Give each two-bone leg a pole perpendicular to its hip/ankle chord
        # in the sagittal plane. This keeps the knee bend plane anatomical as
        # the feet transfer, instead of using the old mirrored lateral poles.
        from poses import solve
        joints = solve(pose, {})
        for side in ("l", "r"):
            dx = joints["ankle_"+side][0] - joints["hip_"+side][0]
            dz = joints["ankle_"+side][2] - joints["hip_"+side][2]
            pole = [-dz, 0., dx]
            length = math.sqrt(pole[0]*pole[0] + pole[2]*pole[2])
            pose["knee_"+side] = [pole[0]/length, 0., pole[2]/length] if length > 1e-8 else [1.,0.,0.]
        return pose
    # Bring the hips over the landing feet rather than folding the thighs
    # horizontally into the trunk while the hands are still planted.
    crouch['pelvis'] = [-.045,0,.60]
    crouch['p1'] = crouch['p2'] = 98
    for pose in (stand,crouch):
        knee_guides(pose)
    knee_guides(high)
    lower = _conditioning_stage([-.15,0,.72],40,
        [[0,-.10,.08],[0,.10,.08]],
        [[.25,-.23,.75],[.25,.23,.75]],hp=-4)
    knee_guides(lower)
    hand_contacts = [[.25,-.23,.035],[.25,.23,.035]]
    hop_back = _conditioning_stage([-.22,0,.55],86,
        [[-.42,-.10,.20],[-.42,.10,.20]],hand_contacts,hp=-8)
    knee_guides(hop_back)
    hop_back_land = _conditioning_stage([-.22,0,.53],86,
        [[-.72,-.10,.16],[-.72,.10,.16]],hand_contacts,hp=-8)
    knee_guides(hop_back_land)
    plank_transition = _conditioning_stage([-.22,0,.53],85,
        [[-.78,-.10,.16],[-.78,.10,.16]],hand_contacts,hp=-8)
    knee_guides(plank_transition)
    plank_transition_mid = _conditioning_stage([-.22,0,.55],85,
        [[-.79,-.10,.12],[-.79,.10,.12]],hand_contacts,hp=-8)
    knee_guides(plank_transition_mid)
    plank_transition_end = _conditioning_stage([-.22,0,.55],85,
        [[-.80,-.10,.09],[-.80,.10,.09]],hand_contacts,hp=-8)
    knee_guides(plank_transition_end)
    plank_contact_pose = _conditioning_stage([-.10,0,.54],85,
        [[-.80,-.10,.08],[-.80,.10,.08]],hand_contacts,hp=-8)
    knee_guides(plank_contact_pose)
    plank_lower_mid = _conditioning_stage([-.10,0,.49],82,
        [[-.80,-.10,.08],[-.80,.10,.08]],hand_contacts,hp=-8)
    knee_guides(plank_lower_mid)
    plank_lower_end = _conditioning_stage([-.10,0,.44],76,
        [[-.80,-.10,.08],[-.80,.10,.08]],hand_contacts,hp=-8)
    knee_guides(plank_lower_end)
    plank = _pushup_line(20,(0,0,1))
    bottom = _pushup_line(8,(0,0,1))
    knee_guides(plank)
    knee_guides(bottom)
    # The renderer builds the foot as a capsule from its heel/toe frame.
    # Keep the toe axis level through the planted push-up: the previous
    # downward toe pitch drove the rendered toe capsule well below the floor.
    for pose in (high, plank, bottom):
        pose["foot_l"] = [1,0,0]
        pose["foot_r"] = [1,0,0]
    feet_lift = _conditioning_stage([-.10,0,.54],85,
        [[-.80,-.10,.28],[-.80,.10,.28]],hand_contacts,hp=-8)
    knee_guides(feet_lift)
    feet_lift_transition = _conditioning_stage([.02,0,.42],74,
        [[-.80,-.10,.11],[-.80,.10,.11]],hand_contacts,hp=-8)
    knee_guides(feet_lift_transition)
    feet_lift_departure = _conditioning_stage([.046,0,.39],70,
        [[-.80,-.10,.085],[-.80,.10,.085]],hand_contacts,hp=-8)
    knee_guides(feet_lift_departure)
    feet_lift_mid = _conditioning_stage([-.05,0,.48],80,
        [[-.80,-.10,.18],[-.80,.10,.18]],hand_contacts,hp=-8)
    knee_guides(feet_lift_mid)
    feet_in_hop = _conditioning_stage([-.18,0,.53],90,
        [[-.34,-.10,.34],[-.34,.10,.34]],hand_contacts,hp=-8)
    knee_guides(feet_in_hop)

    # Load the legs and swing the arms before takeoff; then show a clear flight,
    # soft two-foot landing, recovery, and a stand matching the loop start.
    load = _conditioning_stage([-.10,0,.70],35,
        [[0,-.10,.08],[0,.10,.08]],
        [[-.22,-.23,.88],[-.22,.23,.88]],hp=-3)
    apex = _conditioning_stage([0,0,1.00],0,
        [[0,-.10,.26],[0,.10,.26]],
        [[-.05,-.22,1.58],[-.05,.22,1.58]])
    landing = _conditioning_stage([0,0,.80],8,
        [[0,-.10,.08],[0,.10,.08]],
        [[.12,-.22,1.05],[.12,.22,1.05]])
    recovery = _conditioning_stage([0,0,.91],5,
        [[0,-.10,.08],[0,.10,.08]],
        [[.15,-.22,1.16],[.15,.22,1.16]])
    for pose in (load,apex,landing,recovery):
        knee_guides(pose)

    # Keep the starting and recovery arms relaxed, with the hands following
    # the forearms. Floor-loaded palms retain their push-up wrist articulation.
    from poses import solve
    for pose in (stand,):
        pose["wrist_l"] = [0,.23,.90]
        pose["wrist_r"] = [0,-.23,.90]
        pose["elbow_l"] = [0,1,0]
        pose["elbow_r"] = [0,-1,0]
        joints = solve(pose, {})
        for side in ("l", "r"):
            v = [joints["wrist_"+side][i]-joints["elbow_"+side][i] for i in range(3)]
            n = math.sqrt(sum(x*x for x in v))
            pose["hand_"+side] = [x/n for x in v]

    # A short, unheld ballistic finish: 0.42 s in the air with about 0.21 m
    # rise. Dense keys approximate the parabola while allowing a soft impact.
    launch_z, rise = .95, .21
    for j, u in enumerate((.0,.25,.50,.75,1.0)):
        z = launch_z + 4*rise*u*(1-u)
        jump = _conditioning_stage([0,0,z], 5 + 8*math.sin(math.pi*u),
            [[0,-.10,.08 + .18*math.sin(math.pi*u)],
             [0,.10,.08 + .18*math.sin(math.pi*u)]],
            [[.02,-.22,1.12 + .40*math.sin(math.pi*u)],
             [.02,.22,1.12 + .40*math.sin(math.pi*u)]],
            hp=-2 + 8*math.sin(math.pi*u))
        knee_guides(jump)
        if j == 0:
            jump_start = jump
        elif j == 1:
            jump_q1 = jump
        elif j == 2:
            jump_apex = jump
        elif j == 3:
            jump_q3 = jump
        else:
            jump_land = jump

    # Set a readable toe-supported push-up rather than laying both soles flat.
    # The shallower torso pitches retain arm reach as the heels rise. Bone
    # lengths and the shared two-bone solver remain unchanged.
    high = _pushup_line(18, (0,0,1))
    plank = _pushup_line(18, (0,0,1))
    bottom = _pushup_line(5.5, (0,0,1))
    for pose in (high, plank, bottom):
        pose["pelvis"][2] += .04
        pose["pelvis"][0] -= .008
        for side in ("l", "r"):
            pose["ankle_"+side][2] = .12
            pose["foot_"+side] = [1,0,-.29]
        knee_guides(pose)
    # Leave the toes continuously after the press rather than lowering the
    # ankles below their planted height, lifting, then holding in mid-air.
    for pose, z, pitch in ((plank_contact_pose,.12,-.29),
                           (plank_lower_mid,.12,-.29),
                           (plank_lower_end,.12,-.29),
                           (feet_lift_departure,.125,-.29),
                           (feet_lift_transition,.15,-.30),
                           (feet_lift_mid,.21,-.35),
                           (feet_lift,.28,-.35),
                           (feet_in_hop,.25,-.20)):
        for side in ("l", "r"):
            pose["ankle_"+side][2] = z
            pose["foot_"+side] = [1,0,pitch]
        knee_guides(pose)
    # Spread the return over half a second, with an intermediate forefoot
    # landing and settling crouch. The rise flows into the jump preload.
    feet_in_land = _conditioning_stage([-.135,0,.58],89,
        [[-.08,-.13,.12],[-.08,.13,.12]], hand_contacts, hp=-8)
    knee_guides(feet_in_land)
    # Release the floor as the heels settle, opening the hip before the
    # backswing instead of squeezing the knees against a planted chest.
    rebound = _conditioning_stage([-.13,0,.57],56,
        [[0,-.10,.08],[0,.10,.08]],[[.31,-.23,.29],[.31,.23,.29]],hp=-5)
    knee_guides(rebound)
    keys = [
        (0.00,stand),(.025,stand),(.09,lower),(.14,crouch),
        (.18,hop_back),(.215,hop_back_land),(.24,plank_transition),
        (.25,plank_transition_mid),(.26,plank_transition_end),(.27,plank_contact_pose),
        (.28,plank_lower_mid),(.29,plank_lower_end),(.30,plank),
        (.39,bottom),(.48,high),(.50,feet_lift_departure),(.52,feet_lift_transition),
        (.54,feet_lift_mid),(.565,feet_lift),(.61,feet_in_hop),
        (.645,feet_in_land),(.67,rebound),(.775,load),(.80,jump_start),
        (.81,jump_q1),(.82,jump_apex),(.83,jump_q3),(.84,jump_land),
        (.90,recovery),(.997,stand)
    ]
    return dict(seconds=10.5,keys=keys,interpolation="continuous",
                motion_profile="burpee-pushup-toe-support-fluid-return-v3",
                cam_az=30,cam_el=20,props=[])


def burpee_pushup(): return _burpee_pushup_cycle()


def eight_count_t_pushup(): return _thrust('tee')


def _mountain(kind):
    # Trace the thigh arc explicitly: a fixed upward IK pole flips the
    # knees through the back as the ankle passes under the hip.
    keys = []
    for i in range(96):
        t = i / 96
        beat = math.sin(2*math.pi*t) if kind == 'slow' else math.cos(2*math.pi*t)
        p = base_pose(pelvis=[-.21, 0, .514], p1=80, p2=79, hp=-5,
                      **both(wrist=[.25, .225, .035], elbow=[-1, .35, 0],
                             palm=[0, 0, -1], hand=[1, 0, 0], grip=0))
        for side, sign in (('r', -1), ('l', 1)):
            u = max(0, -sign*beat)**2 if kind == 'slow' else (1-sign*beat)/2
            a = math.radians(-157 + 139*u)
            y = -sign*.30*u*u if kind == 'cross' else 0
            radius = math.sqrt(.44**2-y*y)
            knee = [-.23954+radius*math.cos(a), sign*.09+y, .50879+radius*math.sin(a)]
            dz = .195+.073*math.sin(math.pi*u)-knee[2]
            dy = -.42*y
            ankle = [knee[0]-math.sqrt(.43**2-dz*dz-dy*dy), knee[1]+dy, knee[2]+dz]
            p['ankle_'+side] = ankle
            p['knee_'+side] = [knee[j]-(ankle[j]+[-.23954, sign*.09, .50879][j])/2 for j in range(3)]
            p['foot_'+side] = [.45, 0, -1]
        keys.append((t, p))
    return dict(seconds=4 if kind == 'slow' else 1.35, keys=keys,
                cam_az=59 if kind == 'cross' else 22, cam_el=24, props=[])


def mountain_climber_slow(): return _mountain('slow')
def mountain_climber(): return _mountain('run')
def mountain_climber_cross_body(): return _mountain('cross')


def _jack(style):
    star = style == 'star'
    keys = []
    for i in range(96):
        t = i/96
        step = t if star else (t*2) % 1
        # Together -> wide -> together. Change stance only while airborne.
        q = max(0, min(1, (step-.20)/.60))
        flight = 4*q*(1-q)
        u = flight if star else (.5-.5*math.cos(math.pi*q) if t < .5 else .5+.5*math.cos(math.pi*q))
        bend = math.sin(math.pi*min(step, 1-step)/.20)**2 if not flight else 0
        wide = .075+dict(half=.135, overhead=.265, seal=.265, star=.37)[style]*u
        height = .08+(.24 if star else .095)*flight
        z = height+.03+math.sqrt(.865**2-(wide-.09)**2)-(.155 if star else .055)*bend
        if style == 'seal':
            a = math.radians(-16+106*u)
            arm = [math.cos(a), math.sin(a), 0]
            hand = [1, 0, 0] if u == 0 else [math.cos(a), max(0, math.sin(a)), 0]
            palm = [hand[1], -hand[0], 0]
        else:
            a = math.radians(dict(half=90, overhead=174, star=135)[style]*u)
            arm = hand = [0, math.sin(a), -math.cos(a)]
            palm = [0, -math.cos(a), -math.sin(a)]
        p = base_pose(pelvis=[-.08*bend, 0, z], p1=12*bend, p2=12*bend,
                      **both(ankle=[0, wide, height], knee=[1, .18, 0], foot=[1, 0, -.27*flight],
                             wrist_rel=[.5698*x for x in arm], hand=hand, palm=palm,
                             elbow=[-1, .2, 0], grip=0))
        keys.append((t, p))
    return dict(seconds=1.1 if star else 1.25, keys=keys, cam_az=63 if style == 'seal' else 77,
                cam_el=10, props=[])


def half_jack(): return _jack('half')
def jumping_jack(): return _jack('overhead')
def seal_jack(): return _jack('seal')
def star_jack(): return _jack('star')


def butt_kicks(): return _running_cycle('butt')
def high_knees(): return _running_cycle('high')
def skipping(): return _forward_skip('skip')
def power_skip(): return _forward_skip('power')


def side_skip():
    keys = []
    for i in range(160):
        t = i/160
        step = int(t*4)
        q = t*4-step
        direction = 1 if step < 2 else -1
        origin = .42*(step if step < 2 else 4-step)
        feet = []
        for sign in (-1, 1):
            u = min(1, max(0, (q-(0 if sign == direction else .40))/.60))
            y = origin+direction*.42*(.5-.5*math.cos(math.pi*u))
            feet.append((0, y+sign*.09, .08+.125*math.sin(math.pi*u)**2))
        bounce = math.sin(math.pi*q)**2
        p = _stride(0, (feet[0][1]+feet[1][1])/2, .91+.052*bounce, *feet, 0)
        for side, sign in (('l', 1), ('r', -1)):
            arc = direction*math.sin(math.pi*q)
            arm = [.32+.12*bounce, .285*arc+sign*.015, -.40+.57*bounce]
            p['wrist_'+side+'_rel'] = arm
            p['hand_'+side] = arm
            p['elbow_'+side] = [0, sign*.72, -1]
        keys.append((t, p))
    return dict(seconds=3.2, keys=keys, cam_az=71, cam_el=12, props=[])


def _rope(double=False):
    # The rig exports ring_center_* as world-space moving prop points.
    # A polyline between the handles lets the viewer count actual passes.
    from poses import pt
    points = ['ring_center_rope_'+str(j) for j in range(21)]
    props = [dict(kind='rod', a=pt(a), b=pt(b), r=.008) for a,b in zip(points, points[1:])]
    keys = []
    for i in range(96):
        t = i/96
        phase = 2*math.pi*t*(2 if double else 1)
        s, c = math.sin(phase), math.cos(phase)
        q = min(1, max(0, (t-.13)/.74))
        lift = (.218 if double else .107)*4*q*(1-q)
        bend = .064*max(0, 1-min(t, 1-t)/.13)**2
        z = .973+lift-bend
        wx, wz = .09+.038*s, .012+.038*c
        p = base_pose(pelvis=[0, 0, z], p1=0, p2=0,
                      **both(ankle=[0, .082, .08+lift], foot=[1, 0, -1.3*lift], knee=[1, 0, 0],
                             wrist_rel=[wx, .157, wz-.47], elbow=[-1, .08, -.4], grip=.95,
                             hand=[.1*s, 1, .1*c], palm=[0, 0, -1]))
        for j, name in enumerate(points):
            a = math.pi*j/20
            r = 1.015*math.sin(a)
            p[name] = [wx+r*s, .418*math.cos(a), z+wz+r*c]
        keys.append((t, p))
    return dict(seconds=1. if double else .8, keys=keys, cam_az=32, cam_el=10, props=props)


def jump_rope(): return _rope(False)
def jump_rope_double_under(): return _rope(True)


def _world_wrist_keys(exercise):
    """Keep one wrist representation through the whole clip; convert offsets to world points."""
    spec = exercise()
    out = []
    for t, original in spec['keys']:
        p = dict(original)
        pitch = math.radians((p.get('p1', 0) + p.get('p2', 0)) * .5)
        for s, sign in (('l', 1), ('r', -1)):
            rel_name, world_name = 'wrist_' + s + '_rel', 'wrist_' + s
            if rel_name in p:
                rel = p.pop(rel_name)
                p1 = math.radians(p.get('p1', 0))
                p2 = math.radians(p.get('p2', 0))
                yaw = math.radians(p.get('yaw', 0))
                shoulder = [p['pelvis'][0] + .24*math.sin(p1) + .23*math.sin(p2) - sign*.18*math.sin(yaw),
                            p['pelvis'][1] + sign*.18*math.cos(yaw),
                            p['pelvis'][2] + .24*math.cos(p1) + .23*math.cos(p2)]
                p[world_name] = [shoulder[i] + rel[i] for i in range(3)]
        out.append((t, p))
    spec['keys'] = out
    return spec


def _conditioning_stage(P,p,feet,hands,*,hp=0,knee=(0,0,1)):
    return base_pose(pelvis=P,p1=p,p2=p,hp=hp,
      ankle_r=feet[0],ankle_l=feet[1],foot_r=[1,0,0],foot_l=[1,0,0],knee_r=list(knee),knee_l=list(knee),
      wrist_r=hands[0],wrist_l=hands[1],elbow_r=[0,-1,1],elbow_l=[0,1,1],hand_r=[1,0,0],hand_l=[1,0,0],
      palm_r=[0,0,-1],palm_l=[0,0,-1],grip_r=0,grip_l=0)

def _thrust_stages():
    stand=_conditioning_stage([0,0,.975],0,[[0,-.10,.08],[0,.10,.08]],[[.20,-.23,1.02],[.20,.23,1.02]],knee=(1,0,0))
    crouch=_conditioning_stage([-.30,0,.50],80,[[0,-.10,.08],[0,.10,.08]],[[.25,-.23,.035],[.25,.23,.035]],hp=-8)
    air=_conditioning_stage([-.10,0,.45],75,[[-.40,-.10,.22],[-.40,.10,.22]],[[.25,-.23,.035],[.25,.23,.035]],hp=-8)
    top=_pushup_line(20,(0,0,1))
    return stand,crouch,air,top


def _forward_skip(mode):
    power = mode == 'power'
    keys = []
    # Hop on the support foot, land on that same foot, then transfer.
    for n in range(2):
        start = .36*n
        for t, x, z, sx, sz, fx, fz, drive in [
                (0,0,.92,0,.08,0,.08,0), (.16,.03,.957,0,.08,.19,.29,.6),
                (.35,.10,1.136 if power else 1.048,.10,.28 if power else .18,
                 .51 if power else .34,.68 if power else .44,1),
                (.53,.19,.938,.18,.08,.44,.36,.72), (.68,.27,.914,.18,.08,.36,.08,.32),
                (.84,.35,.93,.27,.17,.36,.08,.1)]:
            feet = [(start+fx, -.09, fz), (start+sx, .09, sz)]
            if n:
                feet = [(a, -b, c) for a,b,c in reversed(feet)]
            keys.append((.30*(n+t), _stride(start+x, 0, z, *feet, -drive if n else drive, power)))
    # Four short backwards recovery steps, alternating the planted foot.
    feet = [(.72, -.09, .08), (.72, .09, .08)]
    for n in range(4):
        x = .72-.18*n
        keys.append((.60+.1*n, _stride(x, 0, .92, *feet, 0)))
        side = n%2
        target = .36 if n < 2 else 0
        y = feet[side][1]
        feet[side] = ((feet[side][0]+target)/2, y, .18)
        keys.append((.65+.1*n, _stride(x-.09, 0, .917, *feet, 0)))
        feet[side] = (target, y, .08)
    return dict(seconds=4.2, keys=keys, interpolation='continuous', cam_az=26, cam_el=10, props=[])


EXERCISES = {
    'squat-thrust-step-back': squat_thrust_step_back,
    'squat-thrust': squat_thrust,
    'sprawl': sprawl,
    'burpee': burpee,
    'burpee-pushup': burpee_pushup,
    'eight-count-t-pushup': eight_count_t_pushup,
    'mountain-climber-slow': mountain_climber_slow,
    'mountain-climber': mountain_climber,
    'mountain-climber-cross-body': mountain_climber_cross_body,
    'half-jack': half_jack,
    'jumping-jack': jumping_jack,
    'seal-jack': seal_jack,
    'star-jack': star_jack,
    'butt-kicks': butt_kicks,
    'high-knees': high_knees,
    'skipping': skipping,
    'side-skip': side_skip,
    'power-skip': power_skip,
    'jump-rope': jump_rope,
    'jump-rope-double-under': jump_rope_double_under,
}

EXERCISES = {exercise_id: (lambda fn=fn: _world_wrist_keys(fn))
             for exercise_id, fn in EXERCISES.items()}