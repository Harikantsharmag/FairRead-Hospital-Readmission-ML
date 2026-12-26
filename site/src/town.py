"""Draws the FairRead town as SVG: houses, trees, hills, lamps and vans.

Shapes come from fixed seeds, so the town looks the same every time.
In "live" mode a house takes its colours from CSS variables, so the page can
light its windows and turn day into night. Otherwise the colours are written in.
"""
import math
import random

# (wall, shaded wall, roof, shaded roof, door)
DUSK=[('#e9c7b4','#cf9f9a','#a8483f','#87333a','#2f6b6b'),('#d6bfd8','#b098c2','#4b4a86','#393868','#d9704f'),
('#f0d6ac','#d9b089','#2f6b6b','#235356','#8c3b56'),('#c3cbe0','#9fa6c8','#7a3f63','#5e2f52','#e3a64a'),
('#efb79b','#d4917f','#3a4f7d','#2c3c65','#f0d6ac'),('#b9cfc6','#93afad','#b0603f','#8c4637','#4b4a86')]
def mix(a,b,t):
    a=[int(a[i:i+2],16) for i in(1,3,5)]; b=[int(b[i:i+2],16) for i in(1,3,5)]
    return '#'+''.join(f'{round(x+(y-x)*t):02x}' for x,y in zip(a,b))
def pal(k,time):
    p=DUSK[k%6]
    if time=='live': return ['var(--w)','var(--s)','var(--r)','var(--q)','var(--d)']
    if time=='night': return [mix(c,'#1f1f4d',.62) for c in p]
    if time=='day': return [mix(c,'#fff6e0',.18) for c in p]
    return list(p)
def P(pts,f,extra=''): return f'<path d="M{" ".join(f"{x:.1f} {y:.1f}" for x,y in pts)}Z" fill="{f}" {extra}/>'
def house(cx,by,s,seed,lit=False,time='dusk',mark=None):
    """cx centre, by ground line, s scale (1 = 46 wide). Windows glow when the house has been phoned."""
    r=random.Random(seed); color=r.randrange(6); w,sh,ro,rs,do=pal(color,time)
    v=r.randrange(5); W=[44,40,47,38,45][v]; H=[36,46,32,50,38][v]; R=[24,20,17,26,22][v]
    j=lambda a=1.1:r.uniform(-a,a)
    x0,x1=-W/2,W/2; o=[]
    if lit or time=='live': o.append(f'<ellipse class="gl" cx="0" cy="{-H*.42:.0f}" rx="{W*1.05:.0f}" ry="{H*.95:.0f}" fill="url(#glow)"/>')
    ch=x0+W*r.choice([.22,.72])
    o.append(P([(ch-4,-H-R*.35),(ch-4+j(),-H-R-7),(ch+5,-H-R-7+j()),(ch+5,-H-R*.35)],rs))
    o.append(P([(x0+j(),2),(x0+j(),-H),(x1+j(),-H),(x1+j(),2)],w))
    o.append(P([(x1-W*.24,2),(x1-W*.24+j(),-H),(x1,-H),(x1,2)],sh))
    e=5
    if v in(0,3): o+= [P([(x0-e,-H+3+j()),(j(2),-H-R),(x1+e,-H+3+j())],ro),P([(j(1),-H-R),(x1+e,-H+3),(x1-W*.2,-H+3)],rs)]
    elif v in(1,4): o+= [P([(x0-e,-H+3+j()),(x0+W*.17,-H-R),(x1-W*.17,-H-R+j()),(x1+e,-H+3+j())],ro),P([(x1-W*.17,-H-R),(x1+e,-H+3),(x1-W*.22,-H+3),(x1-W*.3,-H-R)],rs)]
    else: o+= [f'<path d="M{x0-e} {-H+3} Q{x0} {-H-R*1.25:.1f} 0 {-H-R*1.25:.1f} Q{x1} {-H-R*1.25:.1f} {x1+e} {-H+3}Z" fill="{ro}"/>',f'<path d="M{W*.18:.1f} {-H-R*1.2:.1f} Q{x1} {-H-R*1.15:.1f} {x1+e} {-H+3} L{x1-W*.22:.1f} {-H+3} Q{x1-W*.2:.1f} {-H-R*.8:.1f} {W*.18:.1f} {-H-R*1.2:.1f}Z" fill="{rs}"/>']
    g='var(--g)' if time=='live' else '#ffd766' if lit else ('#23234f' if time=='night' else '#4b4473' if time=='dusk' else '#7c87ad')
    fr='var(--f)' if time=='live' else '#fff3c4' if lit else mix(w,'#ffffff',.35)
    def win(x,y,a=9.5,b=11): return f'<rect x="{x-a/2-1.6:.1f}" y="{y-b/2-1.6:.1f}" width="{a+3.2}" height="{b+3.2}" rx="1.4" fill="{fr}"/><rect x="{x-a/2:.1f}" y="{y-b/2:.1f}" width="{a}" height="{b}" fill="{g}"/><path d="M{x} {y-b/2:.1f}v{b}M{x-a/2:.1f} {y}h{a}" stroke="{fr}" stroke-width="1.5"/>'
    dx=r.choice([-W*.24,W*.02]); 
    o.append(f'<path d="M{dx-5.5:.1f} 2V-14a5.5 5.5 0 0 1 11 0V2Z" fill="{do}"/><circle cx="{dx+2.8:.1f}" cy="-6.5" r="1.1" fill="{fr}"/>')
    ox=dx+W*.36 if dx<-4 else dx-W*.31
    o.append(win(ox,-13))
    if H>=44: o+= [win(-W*.24,-H+13),win(W*.1,-H+13)]
    elif H>=36: o.append(win(dx,-H+9,8.5,8)); o.append(win(ox,-H+9,8.5,8))
    if time=='live': return color,''.join(o)
    return f'<g transform="translate({cx:.1f} {by:.1f}) scale({s:.3f})">{"".join(o)}{MARKS[mark] if mark else ""}</g>'
# a small van outside means this person went back to hospital
VAN='<g transform="translate(9 3) scale(.92)"><ellipse cx="0" cy="1" rx="21" ry="2.6" fill="#1a1538" opacity=".35"/><path d="M-19-2V-17a2.5 2.5 0 0 1 2.5-2.5H6V-14h6l6.5 6.500V-2Z" fill="#fffaf0"/><path d="M8-12h3.500l4.500 5H8Z" fill="#5f7fa8"/><path d="M-19-8.500H6v3.200H-19Z" fill="#e8553d"/><rect x="-6.500" y="-23" width="7" height="3.800" rx="1.500" fill="#e8553d"/><circle cx="-11" cy="-1.500" r="4" fill="#2a2046"/><circle cx="11" cy="-1.500" r="4" fill="#2a2046"/><circle cx="-11" cy="-1.500" r="1.500" fill="#cfc9e6"/><circle cx="11" cy="-1.500" r="1.500" fill="#cfc9e6"/></g>'
MARKS={'van':VAN,'new':'<circle cx="0" cy="-31" r="43" fill="none" stroke="#fff3c4" stroke-width="3" stroke-dasharray="6 5"/>'}
TREES={True:'<path d="M-2 1V-18H2V1Z" fill="var(--tk)"/><path d="M0-54Q17-30 14-12Q0-5-14-12Q-17-30 0-54Z" fill="var(--a)"/><path d="M0-54Q17-30 14-12Q8-9 4-9Q8-30 0-54Z" fill="var(--b)"/>',
False:'<path d="M-2 1V-18H2V1Z" fill="var(--tk)"/><path d="M-17-20Q-22-34-8-38Q-4-52 9-44Q23-40 17-27Q22-12 5-13Q-10-7-17-20Z" fill="var(--a)"/><path d="M9-44Q23-40 17-27Q22-12 5-13Q14-24 9-44Z" fill="var(--b)"/>'}
def tree(x,y,s,seed,time='dusk'):
    if time=='live': return f'<g class="t{seed%3}" transform="translate({x:.0f} {y:.0f}) scale({s:.2f})">{TREES[seed%3==0]}</g>'
    c={'dusk':['#3f6a5e','#2f5853','#587a55'],'night':['#223a55','#1d3049','#2a4458'],'day':['#5f9a6c','#4a8663','#83ad62']}[time][seed%3]
    d=mix(c,'#14122e',.28); t=mix('#5b3f45','#1f1f4d',.5 if time=='night' else 0)
    if seed%3==0: b=f'<path d="M0-54Q17-30 14-12Q0-5-14-12Q-17-30 0-54Z" fill="{c}"/><path d="M0-54Q17-30 14-12Q8-9 4-9Q8-30 0-54Z" fill="{d}"/>'
    else: b=f'<path d="M-17-20Q-22-34-8-38Q-4-52 9-44Q23-40 17-27Q22-12 5-13Q-10-7-17-20Z" fill="{c}"/><path d="M9-44Q23-40 17-27Q22-12 5-13Q14-24 9-44Z" fill="{d}"/>'
    return f'<g transform="translate({x:.0f} {y:.0f}) scale({s:.2f})"><path d="M-2 1V-18H2V1Z" fill="{t}"/>{b}</g>'
def hillpath(x0,x1,base,amp,ph,bottom,n=14):
    pts=[(x0+(x1-x0)*i/n,base+amp*math.sin(ph+i*2*math.pi/n*1.35)) for i in range(n+1)]
    d=f'M{x0} {bottom}L{pts[0][0]:.0f} {pts[0][1]:.0f}'
    for (a,b),(c,e) in zip(pts,pts[1:]): m=(a+c)/2; d+=f'C{m:.0f} {b:.0f} {m:.0f} {e:.0f} {c:.0f} {e:.0f}'
    return d+f'L{x1} {bottom}Z', lambda x: base+amp*math.sin(ph+(x-x0)/(x1-x0)*2*math.pi*1.35)
HILLS={'dusk':['#8f85b3','#7c7fa6','#66808f','#557a76','#456b60','#38584f'],'night':['#3a3a78','#333670','#2d3165','#282c5a','#23274f','#1e2145'],'day':['#c3d3a5','#afca98','#9bbf8a','#86b27d','#73a572','#5f9568']}
def town(W,rows,top,gap,s0,s1,time='dusk',lit=(),van=(),new=(),per=20,pad=40,tail=110,trees=True,amp=13,grow=.10):
    """`rows` hills with `per` houses on each, back to front. House numbers run 0..rows*per-1."""
    o=[]; vans=[]
    for r in range(rows):
        t=r/max(1,rows-1); y=top+gap*r*(1+grow*r); s=s0+(s1-s0)*t
        d,f=hillpath(-20,W+20,y,amp*(1+.3*t),r*1.9+.6,top+gap*rows*1.7+tail)
        o.append(f'<path d="{d}" fill="{HILLS[time][min(5,r)]}"/>')
        o.append(f'<path d="{d}" fill="none" stroke="#fff" stroke-opacity=".13" stroke-width="2.5"/>')
        rr=random.Random(r*77+5)
        if trees:
            for i in range(int(W/95)):
                x=rr.uniform(0,W); o.append(tree(x,f(x)-1,s*.9,rr.randrange(999),time))
        step=(W-2*pad)/(per)
        for i in range(per):
            n=r*per+i; x=pad+step*(i+.5)+rr.uniform(-.09,.09)*step; yy=f(x)+rr.uniform(3,9)*s
            o.append(house(x,yy,s,n*13+7,n in lit,time,'new' if n in new else None))
            if n in van: vans.append(f'<g transform="translate({x:.1f} {yy:.1f}) scale({s*1.08:.3f})">{VAN}</g>')
    return ''.join(o+vans)
def live_town(W,rows,top,gap,s0,s1,per,pad,tail,amp,grow,height):
    """Hills and trees as one SVG, and (x %, y, scale) for each of the houses."""
    o=[]; spots=[]
    for r in range(rows):
        t=r/max(1,rows-1); y=top+gap*r*(1+grow*r); s=s0+(s1-s0)*t
        d,f=hillpath(-20,W+20,y,amp*(1+.3*t),r*1.9+.6,height)
        o.append(f'<path d="{d}" fill="var(--h{min(5,r)})"/><path d="{d}" fill="none" stroke="#fff" stroke-opacity=".13" stroke-width="2.5"/>')
        rr=random.Random(r*77+5)
        for i in range(int(W/95)):
            x=rr.uniform(0,W); o.append(tree(x,f(x)-1,s*.9,rr.randrange(999),'live'))
        step=(W-2*pad)/per
        for i in range(per):
            x=pad+step*(i+.5)+rr.uniform(-.09,.09)*step; spots.append((100*x/W,f(x)+rr.uniform(3,9)*s,s))
    return ''.join(o),spots
def palette_css():
    """The house, tree and hill colours for dusk and night, as CSS."""
    out=[]
    for time,pre in(('dusk',''),('night','.night ')):
        for k in range(6):
            w,s,r,q,d=pal(k,time); out.append(f'{pre}.p{k}{{--w:{w};--s:{s};--r:{r};--q:{q};--d:{d};--f:{mix(w,"#ffffff",.35)}}}')
        for k,c in enumerate({'dusk':['#3f6a5e','#2f5853','#587a55'],'night':['#223a55','#1d3049','#2a4458']}[time]): out.append(f'{pre}.t{k}{{--a:{c};--b:{mix(c,"#14122e",.28)};--tk:{mix("#5b3f45","#1f1f4d",.5 if time=="night" else 0)}}}')
        out.append((pre.strip() or ':root')+'{'+';'.join(f'--h{i}:{c}' for i,c in enumerate(HILLS[time]))+f';--g:{"#23234f" if time=="night" else "#4b4473"}}}')
    return ''.join(out)
DEFS='''<radialGradient id="glow"><stop offset="0" stop-color="#ffd766" stop-opacity=".75"/><stop offset=".55" stop-color="#ffc04a" stop-opacity=".22"/><stop offset="1" stop-color="#ffc04a" stop-opacity="0"/></radialGradient>
<radialGradient id="sun"><stop offset="0" stop-color="#fff0c2"/><stop offset=".3" stop-color="#ffdf9a"/><stop offset=".32" stop-color="#ffc98a" stop-opacity=".55"/><stop offset="1" stop-color="#ffb27a" stop-opacity="0"/></radialGradient>'''
def cloud(x,y,s,c,o=.8): return f'<path transform="translate({x} {y}) scale({s})" d="M-90 12Q-96-6-70-8Q-60-30-34-20Q-14-44 14-24Q40-34 52-10Q86-14 88 8Q60 20 0 17Q-60 21-90 12Z" fill="{c}" opacity="{o}"/>'
def hospital(x,y,s,time='dusk'):
    w,sh,g=('#d9cbe6','#b3a3cd','#ffd766') if time=='dusk' else (('#8c8fc4','#6f72ab','#ffd766') if time=='night' else ('#fdf6ea','#dccfd6','#8fb0c9'))
    o=[f'<path d="M-120 0V-70H-52V-112H52V-70H120V0Z" fill="{w}"/><path d="M52 0V-112H30V0ZM120 0V-70H98V0Z" fill="{sh}"/><path d="M-126-70h78v-7h-78ZM48-70h78v-7H48ZM-58-112H58v-7H-58Z" fill="{sh}"/>']
    for a in range(-108,115,24):
        for b in(-54,-32): 
            if abs(a)>58 : o.append(f'<rect x="{a-6}" y="{b}" width="12" height="13" fill="{g if (a+b)%5 else sh}"/>')
    o.append(f'<path d="M-16 0V-30H16V0Z" fill="{sh}"/><rect x="-17" y="-100" width="34" height="34" rx="4" fill="#2f6b6b"/><path d="M-7-92V-74M7-92V-74M-7-83H7" stroke="#fff" stroke-width="5"/>')
    for a in(-40,40): o.append(f'<rect x="{a-7}" y="-92" width="14" height="16" fill="{g}"/><rect x="{a-7}" y="-60" width="14" height="16" fill="{g}"/>')
    return f'<g transform="translate({x} {y}) scale({s})">{"".join(o)}</g>'
def stars(W,H,n,seed=3,clear=0):
    r=random.Random(seed); pts=[(r.uniform(0,W),r.uniform(0,H)) for _ in range(n*2)]; pts=[p for p in pts if p[0]>clear or p[1]<24 or p[1]>192]
    return ''.join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r.choice([1,1.3,1.8,2.4])}" fill="#fff6d8" opacity="{r.uniform(.4,.95):.2f}"/>' for x,y in pts[:n])
