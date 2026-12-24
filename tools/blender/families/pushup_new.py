"""New push-up progressions, using the proven body-line construction."""
import math
from poses import base_pose, both, rep, add, mul, dense, sample


def line(a, ankle_x=-1.1, ankle_y=0.08, ankle_z=0.08, wrist_x=-0.14, wrist_z=0.035,
         wy=0.27, knee=(0,0,-1), foot=(0.95,0,-0.3), elbows=(-0.6,0.7,1)):
    ar=math.radians(a); d=[math.cos(ar),0,math.sin(ar)]
    pelvis=add([ankle_x,0,ankle_z],mul(d,0.8998)); pitch=90-a
    return base_pose(pelvis=pelvis,p1=pitch,p2=pitch,hp=-8,
        **both(ankle=[ankle_x,ankle_y,ankle_z],foot=list(foot),knee=list(knee),
               wrist=[wrist_x,wy,wrist_z],elbow=list(elbows),hand=[1,0,0],palm=[0,0,-1],grip=0))

def line_rep(top, bottom, **opts):
    return dense(lambda a: line(a, **opts), rep({'a': top}, {'a': bottom}), 48)

def one_arm(a, wx=-.03, ankle_x=-.99, wide=True):
    ar=math.radians(a); d=[math.cos(ar),0,math.sin(ar)]; pitch=90-a
    pelvis=add([ankle_x,0,.08],mul(d,.8998)); yf=.11 if wide else .035
    return base_pose(pelvis=pelvis,p1=pitch,p2=pitch,hp=-8,
      ankle_l=[ankle_x,yf,.08],ankle_r=[ankle_x,-yf,.08],foot_l=[.95,0,-.3],foot_r=[.95,0,-.3],
      knee_l=[0,0,-1],knee_r=[0,0,-1],wrist_r=[wx,-.10,.035],elbow_r=[-.6,-.7,1],
      hand_r=[1,0,0],palm_r=[0,0,-1],wrist_l_rel=[-.25,.08,.04],elbow_l=[-.6,.7,1],
      hand_l=[0,0,-1],palm_l=[0,0,1],grip_l=0,grip_r=0)

def pushup_uneven():
    box = dict(kind='box',center=[-.06,.31,.06],size=[.32,.24,.12])
    def key(a):
        k = line(a,wrist_x=-.13)
        k['pelvis'][2] += .03
        k['ankle_l'][2] = k['ankle_r'][2] = .11
        k['wrist_l'] = [-.14,.31,.155]
        return k
    keys = dense(key,rep(dict(a=15.2),dict(a=2)),72)
    return dict(seconds=3,keys=keys,cam_az=72,cam_el=14,props=[box])


def pushup_half_one_arm():
    keys = dense(_supported_plank, rep({'a':20},{'a':11}), 72)
    return dict(seconds=3, keys=keys, cam_az=32, cam_el=19, props=[])


def _supported_plank(a, elevated=False):
    # Wide stance, fixed toes. Rotate the free hand and its elbow pole with the trunk.
    t = math.radians(a)
    c, s = math.cos(t), math.sin(t)
    return base_pose(pelvis=[.885*c, 0, .11+.885*s], p1=90-a, p2=90-a, hp=-5,
        **both(ankle=[0,.245,.11], knee=[0,0,-1], foot=[.95,0,-.30], grip=0),
        wrist_r=[1.19,-.1,.555] if elevated else [1.11,-.1,.035],
        elbow_r=[-1,-.42,.3], hand_r=[1,0,0], palm_r=[0,0,-1],
        wrist_l_rel=[-.41*c-.145*s,-.10,-.41*s+.145*c],
        elbow_l=[-c,.95,-s], hand_l=[.2*c,-1,.2*s], palm_l=[s,0,-c])


def pushup_one_arm_elevated():
    counter = dict(kind='box', center=[1.36,0,.26], size=[.40,.72,.52])
    keys = dense(lambda a: _supported_plank(a, True), rep({'a':45},{'a':24}), 72)
    return dict(seconds=3, keys=keys, cam_az=-22, cam_el=22, props=[counter])


def pushup_one_arm_straight_body():
    keys=dense(lambda a: one_arm(a,wide=False),rep({'a':17},{'a':4}),48)
    return dict(seconds=3,keys=keys,cam_az=28,cam_el=18,props=[])

def pushup_pseudo_planche():
    chair=dict(kind='chair',x=-1.10,seat=.90)
    def k(a,wx):
        p=line(a,ankle_x=-1.20,ankle_z=.98,wrist_x=wx,wy=.27,elbows=(-.4,.7,1))
        # feet elevated, hands shifted behind shoulder line, fingers turned outward
        p['ankle_l']=[-1.20,.08,.98];p['ankle_r']=[-1.20,-.08,.98]
        p['foot_l']=[1,0,0];p['foot_r']=[1,0,0]
        p['wrist_l']=[wx,.27,.035];p['wrist_r']=[wx,-.27,.035]
        p['hand_l']=[0,1,0];p['hand_r']=[0,-1,0]
        return p
    return dict(seconds=3.3,keys=rep(k(-19,-.16),k(-25,-.16)),cam_az=28,cam_el=18,props=[chair])

def pushup_single_leg():
    def k(a,u):
        p=line(a,wrist_x=-.13)
        p['ankle_r']=[-1.12+.02*u,-.08,.14+.04*u]
        p['wrist_l']=[-.13,.27,.035];p['wrist_r']=[-.13,-.27,.035]
        return p
    keys=dense(k,rep({'a':17,'u':0},{'a':4,'u':1}),48)
    return dict(seconds=3,keys=keys,cam_az=28,cam_el=18,props=[])

def pushup_hindu():
    def dog():
        return base_pose(pelvis=[-.60,0,.755],p1=160,p2=160,hp=-60,
            **both(ankle=[-1.1,.12,.08],foot=[1,0,-.3],knee=[0,0,1],wrist=[.05,.24,.035],elbow=[-.5,.7,1],hand=[1,0,0],palm=[0,0,-1],grip=0))
    def dive(u):
        # sweep pelvis toward the hands while the spine lowers from an inverted V to horizontal
        return base_pose(pelvis=[-.60+.28*u,0,.755-.42*u],p1=160-70*u,p2=160-70*u,hp=-60*(1-u),
            **both(ankle=[-1.1,.12,.08],foot=[1,0,-.3],knee=[0,0,1],wrist=[.05,.24,.035],elbow=[-.5,.7,1],hand=[1,0,0],palm=[0,0,-1],grip=0))
    def cobra(u):
        return base_pose(pelvis=[-.32+.04*u,0,.34],p1=90,p2=30+5*u,hp=0,
            **both(ankle=[-1.1,.12,.08],foot=[1,0,-.3],knee=[0,0,1],wrist=[.05,.24,.035],elbow=[-.5,.7,1],hand=[1,0,0],palm=[0,0,-1],grip=0))
    def key(t):
        if t<.25: return dog()
        if t<.50: return dive((t-.25)/.25)
        if t<.68: return cobra((t-.50)/.18)
        return dive(1-(t-.68)/.32)
    return dict(seconds=3.6,keys=dense(key,[(0,{'t':0}),(1,{'t':1})],48),cam_az=28,cam_el=18,props=[])

def pushup_pop_up_incline():
    box=dict(kind='box',center=[.35,0,.485],size=[.5,1.2,.97])
    def k(a,release=False):
        p=line(a,ankle_x=-1.1,wrist_x=.21,wrist_z=.97)
        if release: p['wrist_l']=[.28,.27,1.07];p['wrist_r']=[.28,-.27,1.07]
        return p
    return dict(seconds=2.4,keys=[(0,k(53)),(.18,k(33)),(.36,k(53,True)),(.46,k(53)),(.63,k(53)),(.80,k(53,True)),(.9,k(53)),(1,k(53))],cam_az=28,cam_el=18,props=[box])

def pushup_kneeling_push_off():
    mat=dict(kind='box',center=[-.1,0,.015],size=[1.4,.8,.03])
    def pose(a):
        ar=math.radians(a);d=[math.cos(ar),0,math.sin(ar)]
        pelvis=add([-.75,0,.06],mul(d,.47)); pitch=90-a
        wz=.035+.585*max(0,min(1,(a-20)/70))
        wx=-.20 if a<65 else -.48
        return base_pose(pelvis=pelvis,p1=pitch,p2=pitch,hp=-8,
          **both(ankle=[-1.18,.08,.07],foot=[-1,0,0],knee=[0,0,-1],wrist=[wx,.27,wz],elbow=[-.6,.7,1],hand=[1,0,0],palm=[0,0,-1],grip=0))
    def key(t):
        if t<.18: a=90
        elif t<.42: a=90-(t-.18)/.24*70
        elif t<.58: a=20
        elif t<.84: a=20+(t-.58)/.26*70
        else: a=90
        return pose(a)
    keyed=[(0,{'t':0}),(.18,{'t':.18}),(.42,{'t':.42}),(.58,{'t':.58}),(.84,{'t':.84}),(1,{'t':1})]
    return dict(seconds=2.4,keys=dense(key,keyed,48),cam_az=28,cam_el=18,props=[mat])

def _explosive(kind):
    # Fixed toes. Only change the support width while the hands are clear.
    def key(t):
        second = t >= .5
        u = (2*t) % 1
        wide = kind == 'wideclose'
        start, end = (.21,.32) if wide else (.235,.235)
        if second:
            start, end = end, start
        def lock(width):
            return math.degrees(math.asin((math.sqrt(.568**2-(width-.18)**2-.045**2)-.19)/1.3698))
        dip = 10 if kind in ('pop','wideclose') else 4
        apex = {'chest':25,'clap':23}.get(kind,20)
        angles = [(0,lock(start)-2),(.32,dip),(.49,lock(start)),(.65,apex),
                    (.81,lock(end)),(.92,lock(end)-3),(1,lock(end)-2)]
        a = sample([(t0,dict(a=v)) for t0,v in angles],u)['a']
        lift = math.sin(math.pi*(u-.49)/(1/3+.02))**2 if .49<u<.843333 else 0
        width = start+(end-start)*(.5-.5*math.cos(math.pi*max(0,min(1,(u-.52)/.26))))
        wx = 1.28
        p = line(a,ankle_x=0,ankle_z=.225,foot=(0,0,-1),wrist_x=wx,wy=width,elbows=(-1,.5,.4))
        for side,sg in (('l',1),('r',-1)):
            x,y,z = wx,width,.17
            if kind=='clap':
                x,y,z = 1.27,.026,.44
                p['palm_'+side] = [0,-sg*lift,lift-1]
            elif kind=='chest':
                x,y,z = 1.09,.10,.615
                p['palm_'+side] = [-.42*lift,-sg*math.sin(math.pi*lift),1.91*lift-1]
                p['hand_'+side] = [1,-sg*.28*lift,.46*lift]
            p['wrist_'+side] = [wx+(x-wx)*lift,sg*(width+(y-width)*lift),.035+(z-.035)*lift]
        return p
    return dict(seconds=2.5,keys=[(i/240,key(i/240)) for i in range(241)],
                interpolation='continuous',cam_az=62 if kind!='pop' else 21,cam_el=10,props=[])


def pushup_pop_up(): return _explosive('pop')
def pushup_pop_up_wide_close(): return _explosive('wideclose')
def pushup_clap(): return _explosive('clap')
def pushup_chest_strike(): return _explosive('chest')

def pushup_wall_push_away():
    wall=dict(kind='box',center=[.125,0,1.2],size=[.05,1.6,2.4])
    def k(a):
        ar=math.radians(a);d=[math.cos(ar),0,math.sin(ar)];pelvis=add([-1.15,0,.08],mul(d,.898));pitch=90-a
        return base_pose(pelvis=pelvis,p1=pitch,p2=pitch,hp=-8,
          ankle_l=[-1.15,.10,.08],ankle_r=[-1.15,-.10,.08],foot_l=[.95,0,-.3],foot_r=[.95,0,-.3],knee_l=[0,0,-1],knee_r=[0,0,-1],
          wrist_r=[.10,-.27,1.25],elbow_r=[-.6,-.7,1],hand_r=[1,0,0],palm_r=[0,0,-1],grip_r=0,
          wrist_l_rel=[.12,.28,-.20],elbow_l=[-.6,.7,1],hand_l=[1,0,0],palm_l=[0,0,1],grip_l=0)
    top=k(60);bottom=k(44)
    return dict(seconds=2.7,keys=rep(top,bottom),cam_az=-25,cam_el=10,props=[wall])

EXERCISES={
 'pushup-uneven':pushup_uneven,'pushup-half-one-arm':pushup_half_one_arm,
 'pushup-one-arm-elevated':pushup_one_arm_elevated,'pushup-one-arm-straight-body':pushup_one_arm_straight_body,
 'pushup-pseudo-planche':pushup_pseudo_planche,'pushup-single-leg':pushup_single_leg,'pushup-hindu':pushup_hindu,
 'pushup-pop-up-incline':pushup_pop_up_incline,'pushup-kneeling-push-off':pushup_kneeling_push_off,
 'pushup-pop-up':pushup_pop_up,'pushup-pop-up-wide-close':pushup_pop_up_wide_close,
 'pushup-clap':pushup_clap,'pushup-chest-strike':pushup_chest_strike,'pushup-wall-push-away':pushup_wall_push_away,
}