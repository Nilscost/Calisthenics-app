"""R8 front/back lever progressions and lever rows."""
import math

from poses import base_pose, rep, dense

BAR_Z = 2.30
WRIST_Z = BAR_Z - 0.065
BAR = dict(kind="bar", z=BAR_Z, half=0.72, r=0.017)


def _hands(x=-0.045, z=WRIST_Z, width=0.24, elbows=None):
    el = elbows or ((0.25, 1.0, -0.2), (0.25, -1.0, -0.2))
    return dict(wrist_l=[x, width, z], wrist_r=[x, -width, z],
                palm_l=[1, 0, 0], palm_r=[1, 0, 0],
                hand_l=[0, 0, 1], hand_r=[0, 0, 1], grip_l=0.95, grip_r=0.95,
                elbow_l=list(el[0]), elbow_r=list(el[1]))


def _legs(x=0.8695, z=0.0, tuck=0.0, spread=0.015):
    # Relative targets are measured from each hip; elbows/poles keep the knee bend
    # visible and symmetric. x is toward the feet in a horizontal lever.
    if tuck:
        x, z = 0.10, 0.43
        pole = [-1, 0, 1]
        foot = [1, 0, 0.2]
    else:
        pole = [-1, 0, 0]
        foot = [1, 0, 0]
    return dict(ankle_l_rel=[x, spread, z], ankle_r_rel=[x, -spread, z],
                knee_l=list(pole), knee_r=list(pole), foot_l=list(foot), foot_r=list(foot))


def _front(legs=None, pz=1.67, px=0.425, elbow=None):
    return base_pose(pelvis=[px, 0, pz], p1=-90, p2=-90, hp=0,
                     **_hands(elbows=elbow), **(legs or _legs()))


def _back(legs=None, pz=1.67, px=-0.545, elbow=None):
    # Face down, head toward +X; shoulder at x=-0.045 under fixed bar grip.
    return base_pose(pelvis=[px, 0, pz], p1=90, p2=90, hp=0,
                     **_hands(elbows=elbow), **(legs or _legs(x=-0.8695)))


def _hold(a, b=None, seconds=3.0):
    return dict(seconds=seconds, keys=rep(a, b or a), cam_az=32, cam_el=15, props=[BAR])


def front_lever_one_leg():
    bent = dict(ankle_l_rel=[0.8695, 0.025, 0.0], ankle_r_rel=[0.12, -0.025, 0.43],
                knee_l=[-1, 0, 0], knee_r=[-1, 0, 1], foot_l=[1, 0, 0], foot_r=[1, 0, 0.2])
    return _hold(_front(bent), _front({**bent, "ankle_r_rel":[0.10,-0.025,0.44]}))


def front_lever():
    return _hold(_front(_legs(x=0.8695, spread=0.004)), _front(_legs(x=0.8685, spread=0.004)))


def skin_the_cat():
    # Curl below the bar before passing between the arms. Rotate the knee
    # poles with the torso; never switch IK branches midway through inversion.
    def pose(angle, fold, swing):
        a=math.radians(angle)
        up=[math.sin(a),0,math.cos(a)]
        dx=.565*math.sin(math.radians(swing))
        shoulder=[-.045+dx,0,WRIST_Z-math.sqrt(.5695**2-.06**2-dx**2)]
        a-=math.radians(55*fold)
        lower=[math.sin(a),0,math.cos(a)]
        pelvis=[shoulder[i]-.23*up[i]-.24*lower[i] for i in range(3)]
        def leg_vector(deg):
            r=a-math.radians(deg)
            return [-math.sin(r),0,-math.cos(r)]
        thigh=leg_vector(158*fold)
        shin=leg_vector(15*fold)
        ankle=[.4396*thigh[i]+.43*shin[i] for i in range(3)]
        legs=_legs(ankle[0],ankle[2],spread=0)
        for side in ('l','r'):
            legs['knee_'+side]=leg_vector(90+86.5*fold)
            legs['foot_'+side]=leg_vector(96*fold)
        return base_pose(pelvis=pelvis,p1=angle-55*fold,p2=angle,hp=0,**_hands(),**legs)
    phases=[(0,0,0,0),(.12,-45,1,8),(.25,-180,1,-12),
            (.36,-265,1,12),(.46,-320,.14,57)]
    phases += [(1-t,a,f,s) for t,a,f,s in reversed(phases[1:])]
    keys=dense(pose,[(t,dict(angle=a,fold=f,swing=s)) for t,a,f,s in phases],192)
    return dict(seconds=8,keys=keys,cam_az=17,cam_el=9,props=[BAR])


def _back_sequence(x, z, spread=.006, half=False):
    # Keep the straight arms on a fixed grip radius. Leave space behind the
    # bar for the legs in inversion, then move shoulders ahead to counterbalance.
    def pose(q):
        angle = -180-90*q
        a = math.radians(angle)
        up = [math.sin(a),0,math.cos(a)]
        dx = -.26 + .46*q
        shoulder = [-.045+dx,0,WRIST_Z-math.sqrt(.5695**2-.06**2-dx**2)]
        pelvis = [shoulder[i]-.47*up[i] for i in range(3)]
        def rotate(long, lateral, down):
            return [-long*up[0]+down*up[2], lateral, -long*up[2]-down*up[0]]
        legs = {}
        for side, sign in [('l',1),('r',-1)]:
            bent = half and side == 'r'
            legs['ankle_'+side+'_rel'] = rotate(.44 if bent else x,sign*spread,-.43 if bent else z)
            legs['knee_'+side] = rotate(0,0,1)
            legs['foot_'+side] = rotate(.25 if bent else 1,sign*spread,-1 if bent else 0)
        return base_pose(pelvis=pelvis,p1=angle,p2=angle,hp=0,**_hands(),**legs)
    keys=dense(pose,rep(dict(q=0),dict(q=1),hold_top=.06,down_end=.32,hold_bottom=.38),144)
    return dict(seconds=6, keys=keys, cam_az=-18,cam_el=26 if spread>.1 else 9,
                props=[BAR],camera_focus=['head','wrist_l','wrist_r','hip_r','knee_r','ankle_r','ankle_l','toe_l','toe_r'])


def back_lever_tuck():
    return _back_sequence(.15,.30)


def back_lever_adv_tuck():
    return _back_sequence(.43,.44)


def back_lever_straddle():
    return _back_sequence(math.sqrt(.8695**2-.42**2),0,.42)


def back_lever_one_leg():
    return _back_sequence(.8695,0,half=True)


def back_lever():
    return _back_sequence(.8695,0)


def _front_row(legs, q):
    # Shift shoulders headward so the bar meets the lower chest, not the face.
    return _front(legs, pz=1.67+.50*q, px=.425-.215*q,
                  elbow=((1,.17,-.65),(1,-.17,-.65)))


def _row(legs, elevation=9):
    return dict(seconds=3.6, keys=rep(_front_row(legs,0),_front_row(legs,1),
                hold_top=.08,down_end=.42,hold_bottom=.12), cam_az=14,
                cam_el=elevation,props=[BAR],camera_focus=['head','wrist_r','elbow_r','ankle_l','ankle_r','knee_r','pelvis'])


def front_lever_row_tuck():
    # Thigh folds toward the chest without passing through the bar.
    return _row(_legs(x=.25,z=.27))


def front_lever_row_adv_tuck():
    return _row(_legs(x=.43,z=.44))


def ice_cream_maker():
    def pose(q):
        angle=-90*q
        a=math.radians(angle)
        up=[math.sin(a),0,math.cos(a)]
        shoulder=[-.19+.145*q,0,2.245-.575*q]
        pelvis=[shoulder[i]-.47*up[i] for i in range(3)]
        legs=_legs(-.8695*up[0],-.8695*up[2],spread=.004)
        for side in ('l','r'):
            legs['knee_'+side]=[up[2],0,-up[0]]
            legs['foot_'+side]=[-up[0],0,-up[2]]
        return base_pose(pelvis=pelvis,p1=angle,p2=angle,hp=0,
                         **_hands(elbows=((.15,.48,-1),(.15,-.48,-1))),**legs)
    return dict(seconds=4.2,keys=dense(pose,rep(dict(q=0),dict(q=1)),100),
                cam_az=16,cam_el=8,props=[BAR])


def front_lever_row_straddle():
    sx=math.sqrt(0.8695**2-0.32**2)
    l=dict(ankle_l_rel=[sx,0.32,0],ankle_r_rel=[sx,-0.32,0],knee_l=[-1,0,0],knee_r=[-1,0,0],foot_l=[1,0.2,0],foot_r=[1,-0.2,0])
    return _row(l, 26)


def front_lever_row_hang():
    def at(q):
        angle=-90*q
        a=math.radians(angle)
        up=[math.sin(a),0,math.cos(a)]
        shoulder=[-.045-.215*q,0,1.67+.50*q]
        pelvis=[shoulder[i]-.47*up[i] for i in range(3)]
        legs=_legs(-.8695*up[0],-.8695*up[2])
        for side in ('l','r'):
            legs['foot_'+side]=[-up[0],0,-up[2]]
            legs['knee_'+side]=[up[2],0,-up[0]]
        return base_pose(pelvis=pelvis,p1=angle,p2=angle,hp=0,
                         **_hands(elbows=((1,.17,-.65),(1,-.17,-.65))),**legs)
    keys=dense(at,rep(dict(q=0),dict(q=1),hold_top=.06,down_end=.37,hold_bottom=.1),96)
    return dict(seconds=4,keys=keys,cam_az=14,cam_el=10,props=[BAR])


def front_lever_row():
    return _row(_legs(spread=.004))


EXERCISES = {
    "front-lever-one-leg": front_lever_one_leg,
    "front-lever": front_lever,
    "skin-the-cat": skin_the_cat,
    "back-lever-tuck": back_lever_tuck,
    "back-lever-adv-tuck": back_lever_adv_tuck,
    "back-lever-straddle": back_lever_straddle,
    "back-lever-one-leg": back_lever_one_leg,
    "back-lever": back_lever,
    "front-lever-row-tuck": front_lever_row_tuck,
    "front-lever-row-adv-tuck": front_lever_row_adv_tuck,
    "ice-cream-maker": ice_cream_maker,
    "front-lever-row-straddle": front_lever_row_straddle,
    "front-lever-row-hang": front_lever_row_hang,
    "front-lever-row": front_lever_row,
}