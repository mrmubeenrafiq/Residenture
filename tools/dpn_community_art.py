#!/usr/bin/env python3
"""Dubai Property Nest community scenes (dusk, soft-lit). Renders dpn-images/dpn_<slug>.jpg at 1600x806.
Usage: python3 tools/dpn_community_art.py [slug ...]   (needs playwright + Pillow)"""
import sys, random, pathlib, io
from playwright.sync_api import sync_playwright
from PIL import Image

W, H = 1600, 806
OUT = pathlib.Path(__file__).resolve().parent.parent / 'dpn-images'

PAL = {
 'dusk':  ['#1b2250', '#4b4a86', '#a8648f', '#f0a27a', '#fbd69a'],
 'gold':  ['#2c4a7e', '#6f7fae', '#d9a1a0', '#f4b982', '#fde1a8'],
 'blue':  ['#16204a', '#34457f', '#7b78a8', '#e6a98c', '#f7d3a1'],
}

def defs(p, sun=(0.5, 0.62)):
    c = PAL[p]
    return f'''<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c[0]}"/><stop offset=".38" stop-color="{c[1]}"/><stop offset=".62" stop-color="{c[2]}"/><stop offset=".82" stop-color="{c[3]}"/><stop offset="1" stop-color="{c[4]}"/></linearGradient>
<radialGradient id="sun" cx="{sun[0]}" cy="{sun[1]}" r=".55"><stop offset="0" stop-color="#fff1c8" stop-opacity=".95"/><stop offset=".12" stop-color="#ffd9a0" stop-opacity=".65"/><stop offset=".4" stop-color="#f4a77c" stop-opacity=".22"/><stop offset="1" stop-color="#f4a77c" stop-opacity="0"/></radialGradient>
<linearGradient id="gl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#1a2147"/><stop offset=".55" stop-color="#2b3668"/><stop offset="1" stop-color="#3a477f"/></linearGradient>
<linearGradient id="gl2" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#202a58"/><stop offset=".5" stop-color="#323f74"/><stop offset="1" stop-color="#25306a"/></linearGradient>
<linearGradient id="wat" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e9a98a"/><stop offset=".25" stop-color="#6a5f95"/><stop offset="1" stop-color="#172044"/></linearGradient>
<linearGradient id="lag" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9fe0d6"/><stop offset=".5" stop-color="#3fb2b4"/><stop offset="1" stop-color="#1b6f8a"/></linearGradient>
<linearGradient id="grass" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5f8a4e"/><stop offset="1" stop-color="#1f4a35"/></linearGradient>
<linearGradient id="vig" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0c1130" stop-opacity=".45"/><stop offset=".25" stop-color="#0c1130" stop-opacity="0"/><stop offset=".78" stop-color="#0c1130" stop-opacity="0"/><stop offset="1" stop-color="#0c1130" stop-opacity=".55"/></linearGradient>
<pattern id="win" width="9" height="13" patternUnits="userSpaceOnUse"><rect width="9" height="13" fill="none"/><rect x="1.5" y="2.5" width="5" height="7" fill="#f6d9a0" opacity=".55"/></pattern>
<pattern id="win2" width="7" height="10" patternUnits="userSpaceOnUse"><rect x="1" y="2" width="4" height="5" fill="#ffe3a8" opacity=".38"/></pattern>
<filter id="b2" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="2"/></filter>
<filter id="b6" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="b14" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="14"/></filter>
</defs>'''

def sky(sunx=800, suny=520, stars=True, R=None):
    o = f'<rect width="{W}" height="{H}" fill="url(#sky)"/>'
    if stars:
        for _ in range(70):
            o += f'<circle cx="{R.uniform(0,W):.0f}" cy="{R.uniform(0,H*.32):.0f}" r="{R.uniform(.4,1.2):.1f}" fill="#fff" opacity="{R.uniform(.15,.6):.2f}"/>'
    o += f'<ellipse cx="{sunx}" cy="{suny}" rx="760" ry="420" fill="url(#sun)"/>'
    # soft clouds
    for _ in range(6):
        cx, cy = R.uniform(0, W), R.uniform(80, 360)
        o += f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{R.uniform(160,320):.0f}" ry="{R.uniform(10,22):.0f}" fill="#ffd5b0" opacity="{R.uniform(.10,.22):.2f}" filter="url(#b6)"/>'
    return o

def haze(y, col='#7b78a8', op=.5, R=None, amp=70):
    pts = f'0,{H} 0,{y}'
    x = 0
    while x < W + 80:
        pts += f' {x},{y - R.uniform(0, amp):.0f}'
        x += R.uniform(40, 120)
    pts += f' {W},{y} {W},{H}'
    return f'<polygon points="{pts}" fill="{col}" opacity="{op}" filter="url(#b2)"/>'

def tower(x, base, w, h, R, crown=None, fill='url(#gl)', lit=1):
    o = f'<g><rect x="{x:.0f}" y="{base-h:.0f}" width="{w:.0f}" height="{h:.0f}" fill="{fill}"/>'
    o += f'<rect x="{x:.0f}" y="{base-h:.0f}" width="{w:.0f}" height="{h:.0f}" fill="url(#win)" opacity="{.8*lit:.2f}"/>'
    o += f'<rect x="{x+w*.78:.0f}" y="{base-h:.0f}" width="{w*.22:.0f}" height="{h:.0f}" fill="#f4b982" opacity=".16"/>'
    if crown == 'spire':
        o += f'<polygon points="{x+w*.42:.0f},{base-h:.0f} {x+w*.5:.0f},{base-h-h*.35:.0f} {x+w*.58:.0f},{base-h:.0f}" fill="#222c5c"/>'
        o += f'<circle cx="{x+w*.5:.0f}" cy="{base-h-h*.35:.0f}" r="3" fill="#ffd9a0"/>'
    elif crown == 'step':
        o += f'<rect x="{x+w*.14:.0f}" y="{base-h-22:.0f}" width="{w*.72:.0f}" height="22" fill="#232d5f"/><rect x="{x+w*.3:.0f}" y="{base-h-40:.0f}" width="{w*.4:.0f}" height="18" fill="#232d5f"/><rect x="{x+w*.2:.0f}" y="{base-h-22:.0f}" width="{w*.6:.0f}" height="3" fill="#f6d9a0" opacity=".8"/>'
    elif crown == 'round':
        o += f'<ellipse cx="{x+w/2:.0f}" cy="{base-h:.0f}" rx="{w/2:.0f}" ry="14" fill="#2a356a"/><ellipse cx="{x+w/2:.0f}" cy="{base-h:.0f}" rx="{w/2-5:.0f}" ry="5" fill="#f6d9a0" opacity=".55"/>'
    return o + '</g>'

def towers(R, base, x0=-20, x1=W+20, hmin=170, hmax=470, wmin=62, wmax=118, gap=(6, 40), crowns=True):
    o = ''
    x = x0
    kinds = ['spire', 'step', 'round', None, None]
    while x < x1:
        w = R.uniform(wmin, wmax); h = R.uniform(hmin, hmax)
        o += tower(x, base, w, h, R, crown=R.choice(kinds) if crowns else None, fill=R.choice(['url(#gl)', 'url(#gl2)']))
        x += w + R.uniform(*gap)
    return o

def palm(x, base, h, R, lean=0):
    top = (x + lean, base - h)
    o = f'<path d="M{x},{base} Q{x+lean*.2:.0f},{base-h*.55:.0f} {top[0]:.0f},{top[1]:.0f}" stroke="#141a38" stroke-width="{max(3,h/38):.1f}" fill="none" stroke-linecap="round"/>'
    for a in (-160, -125, -90, -55, -20, 15, 195):
        import math
        L = h * .42
        ex = top[0] + math.cos(math.radians(a)) * L
        ey = top[1] + math.sin(math.radians(a)) * L * .55 + L * .22
        mx = top[0] + math.cos(math.radians(a)) * L * .5
        my = top[1] + math.sin(math.radians(a)) * L * .55 - L * .12
        o += f'<path d="M{top[0]:.0f},{top[1]:.0f} Q{mx:.0f},{my:.0f} {ex:.0f},{ey:.0f}" stroke="#121936" stroke-width="{max(2,h/55):.1f}" fill="none" stroke-linecap="round"/>'
    return o

def tree(x, base, r, R, col='#14233a'):
    return f'<rect x="{x-2}" y="{base-r*.6:.0f}" width="4" height="{r*.6:.0f}" fill="#101a2e"/><ellipse cx="{x}" cy="{base-r*1.1:.0f}" rx="{r:.0f}" ry="{r*1.05:.0f}" fill="{col}"/><ellipse cx="{x-r*.25:.0f}" cy="{base-r*1.35:.0f}" rx="{r*.55:.0f}" ry="{r*.5:.0f}" fill="#2c4a3a" opacity=".55"/>'

def villa(x, base, w, R, floors=2, lit=True):
    h1 = 46; o = ''
    y = base
    for f in range(floors):
        fw = w * (1 - f * .16) * R.uniform(.92, 1.0)
        fx = x + (w - fw) / 2 + R.uniform(-8, 10) * f
        o += f'<rect x="{fx:.0f}" y="{y-h1:.0f}" width="{fw:.0f}" height="{h1}" fill="#e9dcc4" opacity=".92"/>'
        o += f'<rect x="{fx+10:.0f}" y="{y-h1+8:.0f}" width="{fw-20:.0f}" height="{h1-16}" fill="#f6cf8e" opacity="{.95 if lit else .35}"/>'
        o += f'<rect x="{fx+fw*.5:.0f}" y="{y-h1+8:.0f}" width="3" height="{h1-16}" fill="#3a3a52" opacity=".55"/>'
        o += f'<rect x="{fx-12:.0f}" y="{y-h1-7:.0f}" width="{fw+24:.0f}" height="7" fill="#2a2f4a"/>'
        y -= h1 + 7
    o += f'<rect x="{x-6:.0f}" y="{base:.0f}" width="{w+12:.0f}" height="6" fill="#1a2040"/>'
    return o

def reflect(group_id, wy, op=.32):
    return f'<g clip-path="url(#cw)"><use href="#{group_id}" transform="translate(0,{2*wy}) scale(1,-1)" opacity="{op}" filter="url(#b2)"/></g>'

def water(y, kind='wat'):
    o = f'<rect y="{y}" width="{W}" height="{H-y}" fill="url(#{kind})"/>'
    return o

def glints(y0, y1, R, n=60, col='#ffd9a0', cx=None):
    o = ''
    for _ in range(n):
        yy = R.uniform(y0, y1); ww = R.uniform(30, 160)
        xx = (R.gauss(cx, 220) if cx else R.uniform(0, W)) - ww / 2
        o += f'<rect x="{xx:.0f}" y="{yy:.0f}" width="{ww:.0f}" height="1.6" fill="{col}" opacity="{R.uniform(.12,.45):.2f}"/>'
    return o

def grass_hill(path, fill='url(#grass)', op=1):
    return f'<path d="{path}" fill="{fill}" opacity="{op}"/>'

def lamp_row(y, x0, x1, step, R, col='#ffdca0'):
    o = ''
    x = x0
    while x < x1:
        o += f'<circle cx="{x:.0f}" cy="{y}" r="2.6" fill="{col}" opacity=".95"/><circle cx="{x:.0f}" cy="{y}" r="9" fill="{col}" opacity=".18" filter="url(#b2)"/>'
        x += step
    return o

# ---------------------------------------------------------------- scenes
def jumeirah_beach_residence(R):
    wy = 560
    o = sky(1180, 470, R=R) + haze(430, R=R, op=.45)
    tw = '<g id="tw">' + towers(R, wy - 34, hmin=200, hmax=460, wmin=70, wmax=120, gap=(14, 36)) + '</g>'
    o += tw
    o += f'<rect y="{wy-34}" width="{W}" height="34" fill="#1a2145"/>' + lamp_row(wy - 20, 20, W, 34, R)
    o += water(wy) + f'<clipPath id="cw"><rect y="{wy}" width="{W}" height="{H-wy}"/></clipPath>'
    o += glints(wy + 6, H - 30, R, 90, cx=1180)
    o += f'<path d="M0,{H-60} Q500,{H-96} 1050,{H-70} T{W},{H-86} L{W},{H} L0,{H}Z" fill="#c9a77f" opacity=".92"/><path d="M0,{H-30} Q600,{H-60} {W},{H-40} L{W},{H} L0,{H}Z" fill="#9c8060"/>'
    o += palm(150, H - 58, 220, R, 30) + palm(1430, H - 62, 250, R, -34) + palm(1330, H - 54, 180, R, 20)
    return o

def dubai_creek_harbour(R):
    wy = 548
    o = sky(560, 480, R=R) + haze(440, R=R, op=.4)
    g = '<g id="tw">'
    g += towers(R, wy, x0=-30, x1=640, hmin=120, hmax=300, wmin=60, wmax=100, gap=(10, 30), crowns=False)
    # needle tower
    g += f'<rect x="1030" y="{wy-560}" width="14" height="560" fill="#222c5c"/><polygon points="1037,{wy-700} 1030,{wy-560} 1044,{wy-560}" fill="#2a3569"/><circle cx="1037" cy="{wy-560}" r="9" fill="#f6d9a0"/>'
    g += towers(R, wy, x0=1090, x1=W + 40, hmin=220, hmax=440, wmin=70, wmax=118, gap=(10, 28))
    g += towers(R, wy, x0=700, x1=1000, hmin=140, hmax=260, wmin=60, wmax=100, gap=(14, 30), crowns=False)
    g += '</g>'
    o += g + f'<rect y="{wy-6}" width="{W}" height="10" fill="#18204a"/>'
    o += water(wy) + f'<clipPath id="cw"><rect y="{wy}" width="{W}" height="{H-wy}"/></clipPath>' + reflect('tw', wy, .38) + glints(wy + 6, H - 20, R, 80, cx=560)
    # bridge
    o += f'<path d="M0,{wy+70} Q800,{wy+30} {W},{wy+70}" stroke="#141a3c" stroke-width="10" fill="none"/>' + ''.join(f'<rect x="{x}" y="{wy+36+abs(x-800)*.045:.0f}" width="3" height="{36}" fill="#141a3c"/>' for x in range(40, W, 80))
    return o

def dubai_south(R):
    base = 600
    o = sky(1250, 500, R=R) + haze(base - 70, R=R, op=.35, amp=30)
    # aircraft tail
    o += '<g transform="translate(250,160) rotate(-8)" opacity=".92"><path d="M0,0 L120,0 L170,-120 L130,-120 Z" fill="#e6e3ee"/><rect x="108" y="-86" width="38" height="52" fill="#223777" opacity=".9" transform="skewX(-18) translate(30,0)"/></g>'
    g = '<g id="tw">'
    x = -20
    while x < W:
        w = R.uniform(120, 200); h = R.uniform(90, 190)
        g += f'<rect x="{x:.0f}" y="{base-h:.0f}" width="{w:.0f}" height="{h:.0f}" fill="#e9dcc4" opacity=".95"/>' \
             f'<rect x="{x+10:.0f}" y="{base-h+12:.0f}" width="{w-20:.0f}" height="{h-24:.0f}" fill="url(#win2)" opacity=".95"/><rect x="{x+10:.0f}" y="{base-h+12:.0f}" width="{w-20:.0f}" height="{h-24:.0f}" fill="#40508a" opacity=".55"/>' \
             f'<rect x="{x-8:.0f}" y="{base-h-8:.0f}" width="{w+16:.0f}" height="8" fill="#2a2f4a"/>'
        x += w + R.uniform(18, 50)
    g += '</g>'
    o += g + f'<rect y="{base}" width="{W}" height="{H-base}" fill="#1b2146"/><rect y="{base+60}" width="{W}" height="4" fill="#f0c27a" opacity=".35"/>'
    for i in range(7):
        o += f'<line x1="{800+(i-3)*20}" y1="{base}" x2="{800+(i-3)*260}" y2="{H}" stroke="#f0c27a" stroke-opacity=".22"/>'
    for x in range(0, W, 120):
        o += tree(x + 40, base, R.uniform(20, 34), R)
    o += lamp_row(base + 30, 30, W, 70, R)
    return o

def emirates_hills(R):
    o = sky(800, 470, R=R) + haze(430, R=R, op=.4, amp=40)
    o += grass_hill(f'M0,420 Q260,360 560,410 T1100,390 T{W},410 L{W},{H} L0,{H}Z', '#3d6a4a', .9)
    # lake
    o += f'<ellipse cx="780" cy="640" rx="560" ry="84" fill="url(#wat)"/>' + glints(600, 700, R, 60, cx=780)
    for x, w in [(120, 230), (520, 270), (940, 250), (1290, 230)]:
        o += villa(x, 470 + R.uniform(-10, 14), w, R, floors=2)
    for x in range(30, W, 90):
        o += tree(x + R.uniform(-20, 20), 500 + R.uniform(-10, 20), R.uniform(22, 38), R, '#173326')
    o += grass_hill(f'M0,720 Q400,660 800,700 T{W},690 L{W},{H} L0,{H}Z', 'url(#grass)')
    o += f'<ellipse cx="1180" cy="700" rx="60" ry="9" fill="#d8c79a" opacity=".85"/>' + palm(160, 740, 200, R, 20) + palm(1480, 746, 230, R, -26)
    return o

def mohammed_bin_rashid_city(R):
    wy = 520
    o = sky(620, 470, R=R) + haze(430, R=R, op=.4)
    g = '<g id="tw">' + towers(R, wy, x0=520, x1=980, hmin=120, hmax=280, wmin=50, wmax=80, gap=(8, 22), crowns=False)
    g += f'<rect x="745" y="{wy-520}" width="10" height="520" fill="#222c5c"/><polygon points="750,{wy-640} 745,{wy-520} 755,{wy-520}" fill="#2a3569"/></g>'
    o += g
    o += f'<path d="M0,{wy} Q400,{wy-26} 800,{wy} T{W},{wy-6} L{W},{H} L0,{H}Z" fill="#c9a77f" opacity=".9"/>'
    o += f'<path d="M0,{wy+40} Q500,{wy+10} 1100,{wy+40} T{W},{wy+30} L{W},{H} L0,{H}Z" fill="url(#lag)"/>' + glints(wy + 60, H - 30, R, 70, '#fff1c8', 700)
    for x in range(40, 420, 70):
        o += tree(x, wy + 6, R.uniform(24, 36), R, '#16352f')
    o += f'<path d="M0,{H-70} Q500,{H-100} 1100,{H-76} T{W},{H-90} L{W},{H} L0,{H}Z" fill="#d9bc92"/>'
    for x, w in [(1000, 210), (1250, 230)]:
        o += villa(x, wy + 20, w, R, floors=2)
    o += palm(160, H - 80, 240, R, 24) + palm(1460, H - 84, 210, R, -22)
    return o

def damac_hills(R):
    o = sky(1000, 480, R=R) + haze(420, R=R, op=.4)
    g = towers(R, 470, x0=40, x1=700, hmin=150, hmax=300, wmin=70, wmax=110, gap=(16, 36), crowns=False)
    o += g + grass_hill(f'M0,470 Q300,440 700,470 T{W},450 L{W},{H} L0,{H}Z', '#3d6a4a')
    for x, w in [(760, 220), (1020, 240), (1300, 230)]:
        o += villa(x, 520 + R.uniform(-6, 10), w, R, floors=2)
    o += grass_hill(f'M0,560 Q500,520 900,590 T{W},570 L{W},{H} L0,{H}Z', '#4f7e56') + grass_hill(f'M0,680 Q500,620 1000,700 T{W},690 L{W},{H} L0,{H}Z', 'url(#grass)')
    o += f'<ellipse cx="420" cy="640" rx="130" ry="16" fill="#e3d3a4" opacity=".88"/><rect x="1100" y="560" width="3" height="90" fill="#eee"/><polygon points="1103,560 1146,574 1103,588" fill="#D4A017"/><ellipse cx="1102" cy="652" rx="26" ry="5" fill="#1a3a2a"/>'
    for x in range(80, W, 150):
        o += tree(x, 610 + R.uniform(-8, 12), R.uniform(20, 30), R, '#17362a')
    return o

def jumeirah_lake_towers(R):
    wy = 560
    o = sky(800, 500, R=R) + haze(450, R=R, op=.4)
    g = '<g id="tw">' + towers(R, wy - 28, hmin=240, hmax=520, wmin=70, wmax=110, gap=(14, 30)) + '</g>'
    o += g + f'<rect y="{wy-28}" width="{W}" height="28" fill="#1a2145"/>' + lamp_row(wy - 18, 16, W, 30, R)
    o += water(wy) + f'<clipPath id="cw"><rect y="{wy}" width="{W}" height="{H-wy}"/></clipPath>' + reflect('tw', wy, .4) + glints(wy + 6, H - 30, R, 70, cx=800)
    o += f'<path d="M0,{H-50} Q600,{H-84} {W},{H-56} L{W},{H} L0,{H}Z" fill="#1a2a3a"/>'
    for x in range(60, W, 140):
        o += palm(x, H - 44, R.uniform(150, 210), R, R.uniform(-24, 24))
    return o

def dubai_sports_city(R):
    base = 560
    o = sky(1100, 480, R=R) + haze(420, R=R, op=.4)
    o += towers(R, base - 40, x0=-10, x1=520, hmin=200, hmax=400, wmin=62, wmax=100, gap=(12, 30)) + towers(R, base - 40, x0=1180, x1=W + 20, hmin=180, hmax=380, wmin=62, wmax=100, gap=(12, 30))
    # stadium bowl
    o += f'<path d="M470,{base-30} Q800,{base-200} 1130,{base-30} L1130,{base-6} L470,{base-6}Z" fill="#2a3566"/><path d="M500,{base-34} Q800,{base-176} 1100,{base-34}" fill="none" stroke="#f6d9a0" stroke-width="3" opacity=".7"/>'
    for i in range(18):
        x = 500 + i * 35
        o += f'<line x1="{x}" y1="{base-26-abs(i-9)*-2.5-70+abs(i-9)*10:.0f}" x2="{x}" y2="{base-8}" stroke="#46548d" stroke-width="2" opacity=".7"/>'
    for x in (440, 1160):
        o += f'<rect x="{x}" y="{base-300}" width="6" height="300" fill="#1a2145"/><rect x="{x-26}" y="{base-322}" width="58" height="26" fill="#fff1c8"/><rect x="{x-60}" y="{base-330}" width="130" height="70" fill="#fff1c8" opacity=".2" filter="url(#b14)"/>'
    o += f'<rect y="{base}" width="{W}" height="{H-base}" fill="url(#grass)"/>'
    for i in range(14):
        o += f'<rect x="0" y="{base+i*20}" width="{W}" height="10" fill="#6f9a5a" opacity=".12"/>'
    o += f'<ellipse cx="800" cy="{base+130}" rx="520" ry="50" fill="#d9c79a" opacity=".5"/><rect x="760" y="{base+100}" width="80" height="60" fill="#d9c79a" opacity=".9"/>'
    return o

def dubai_silicon_oasis(R):
    base = 600
    o = sky(900, 500, R=R) + haze(base - 80, R=R, op=.35, amp=30)
    x = 20
    while x < W:
        w = R.uniform(220, 300); h = R.uniform(150, 250)
        o += f'<rect x="{x:.0f}" y="{base-h:.0f}" width="{w:.0f}" height="{h:.0f}" fill="url(#gl2)"/><rect x="{x:.0f}" y="{base-h:.0f}" width="{w:.0f}" height="{h:.0f}" fill="url(#win)" opacity=".8"/>'
        o += f'<rect x="{x-10:.0f}" y="{base-h-10:.0f}" width="{w+20:.0f}" height="10" fill="#e9dcc4"/><rect x="{x+w*.35:.0f}" y="{base-h*.45:.0f}" width="{w*.3:.0f}" height="{h*.45:.0f}" fill="#f6cf8e" opacity=".85"/>'
        x += w + R.uniform(30, 70)
    o += f'<rect y="{base}" width="{W}" height="{H-base}" fill="#1b2146"/><rect y="{base+2}" width="{W}" height="14" fill="#2b3566"/>'
    for i in range(7):
        o += f'<line x1="{800+(i-3)*20}" y1="{base+16}" x2="{800+(i-3)*270}" y2="{H}" stroke="#f0c27a" stroke-opacity=".2"/>'
    for x in range(30, W, 100):
        o += tree(x, base + 10, R.uniform(22, 34), R) + f'<circle cx="{x+50}" cy="{base+4}" r="2.6" fill="#ffdca0"/>'
    o += lamp_row(base + 70, 30, W, 80, R)
    return o

def al_furjan(R):
    base = 600
    o = sky(700, 500, R=R) + haze(base - 120, R=R, op=.35, amp=36)
    # metro viaduct
    o += f'<rect x="0" y="{base-210}" width="{W}" height="18" fill="#3a447a"/>' + ''.join(f'<rect x="{x}" y="{base-192}" width="16" height="192" fill="#2a3466"/>' for x in range(90, W, 300))
    o += f'<rect x="560" y="{base-262}" width="420" height="52" rx="18" fill="#dfe3f2"/><rect x="580" y="{base-250}" width="380" height="18" fill="#2a3466" opacity=".8"/>'
    x = -10
    while x < W:
        w = R.uniform(160, 230)
        o += villa(x, base, w, R, floors=R.choice([2, 2, 3]))
        x += w + R.uniform(30, 60)
    o += f'<rect y="{base+6}" width="{W}" height="{H-base}" fill="#1b2146"/>' + lamp_row(base + 40, 20, W, 64, R)
    for x in (90, 480, 900, 1320):
        o += palm(x, base + 4, R.uniform(190, 250), R, R.uniform(-20, 20))
    return o

def town_square(R):
    base = 540
    o = sky(800, 480, R=R) + haze(base - 80, R=R, op=.4, amp=30)
    o += grass_hill(f'M0,{base} L{W},{base} L{W},{H} L0,{H}Z', '#3f6e49')
    x = -20
    while x < W:
        w = R.uniform(110, 150)
        o += f'<rect x="{x:.0f}" y="{base-120:.0f}" width="{w:.0f}" height="120" fill="#e9dcc4"/><rect x="{x+12:.0f}" y="{base-104:.0f}" width="{w-24:.0f}" height="38" fill="#f6cf8e"/><rect x="{x+12:.0f}" y="{base-54:.0f}" width="{w-24:.0f}" height="34" fill="#f6cf8e" opacity=".85"/><rect x="{x-8:.0f}" y="{base-130:.0f}" width="{w+16:.0f}" height="10" fill="#2a2f4a"/>'
        x += w + 6
    o += f'<path d="M0,{base+80} Q800,{base+20} {W},{base+80} L{W},{H} L0,{H}Z" fill="url(#grass)"/><ellipse cx="800" cy="{base+130}" rx="230" ry="42" fill="url(#lag)" opacity=".9"/>'
    for i in range(9):
        o += f'<path d="M{800+(i-4)*20},{base+130} Q{800+(i-4)*20},{base+60} {800+(i-4)*34},{base+112}" stroke="#d8f3ee" stroke-width="2" fill="none" opacity=".75"/>'
    for x in range(40, W, 110):
        o += tree(x + R.uniform(-15, 15), base + 20 + R.uniform(0, 18), R.uniform(22, 36), R, '#15332a')
    o += f'<path d="M0,{H-40} Q800,{H-90} {W},{H-40} L{W},{H} L0,{H}Z" fill="#d1b78e" opacity=".7"/>'
    return o

def tilal_al_ghaf(R):
    wy = 560
    o = sky(820, 500, R=R) + haze(430, R=R, op=.35, amp=40)
    o += grass_hill(f'M0,{wy-60} Q400,{wy-110} 900,{wy-70} T{W},{wy-90} L{W},{H} L0,{H}Z', '#3d6a4a')
    for x, w in [(80, 210), (330, 230), (1020, 230), (1290, 240)]:
        o += villa(x, wy - 24, w, R, floors=2)
    o += f'<path d="M0,{wy} Q800,{wy-30} {W},{wy} L{W},{H} L0,{H}Z" fill="url(#lag)"/>' + glints(wy + 20, H - 40, R, 70, '#fff1c8', 820)
    o += f'<path d="M0,{H-62} Q500,{H-96} 1000,{H-70} T{W},{H-80} L{W},{H} L0,{H}Z" fill="#dec8a0"/>'
    for x in range(20, W, 130):
        o += tree(x + R.uniform(-30, 30), wy - 24 + R.uniform(-6, 10), R.uniform(22, 36), R, '#143026')
    o += palm(210, H - 60, 240, R, 30) + palm(1400, H - 66, 270, R, -30)
    return o

def meydan(R):
    base = 590
    o = sky(900, 490, R=R) + haze(430, R=R, op=.4)
    o += towers(R, base - 90, x0=1060, x1=W + 20, hmin=160, hmax=300, wmin=62, wmax=100, gap=(12, 30), crowns=False)
    o += f'<rect x="1230" y="{base-90-470}" width="10" height="470" fill="#222c5c"/><polygon points="1235,{base-90-560} 1230,{base-90-470} 1240,{base-90-470}" fill="#2a3569"/>'
    # grandstand canopy
    o += f'<path d="M-20,{base-150} Q640,{base-250} 1280,{base-150} L1280,{base-120} Q640,{base-210} -20,{base-120}Z" fill="#e9dcc4"/>'
    o += f'<rect x="0" y="{base-120}" width="1260" height="120" fill="url(#gl2)"/><rect x="0" y="{base-120}" width="1260" height="120" fill="url(#win)" opacity=".75"/>'
    for x in range(40, 1260, 70):
        o += f'<rect x="{x}" y="{base-118}" width="5" height="118" fill="#e9dcc4" opacity=".7"/>'
    o += f'<rect y="{base-4}" width="{W}" height="12" fill="#c9a77f"/><rect y="{base+8}" width="{W}" height="{H-base}" fill="url(#grass)"/><path d="M0,{base+120} Q800,{base+60} {W},{base+120} L{W},{base+170} Q800,{base+110} 0,{base+170}Z" fill="#d2b588" opacity=".85"/>'
    for i in range(8):
        o += f'<line x1="0" y1="{base+40+i*24}" x2="{W}" y2="{base+40+i*24}" stroke="#fff" stroke-opacity=".06"/>'
    o += lamp_row(base + 4, 30, 1250, 60, R)
    return o

def bluewaters_island(R):
    wy = 570
    o = sky(380, 500, R=R) + haze(450, R=R, op=.4)
    cx, cy, r = 1120, 300, 235
    ring = f'<g id="tw"><circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#e8e2f2" stroke-width="7"/><circle cx="{cx}" cy="{cy}" r="{r-30}" fill="none" stroke="#e8e2f2" stroke-width="3" opacity=".8"/>'
    import math
    for i in range(24):
        a = math.radians(i * 15)
        ring += f'<line x1="{cx}" y1="{cy}" x2="{cx+math.cos(a)*r:.0f}" y2="{cy+math.sin(a)*r:.0f}" stroke="#d9d5ea" stroke-width="2" opacity=".7"/><circle cx="{cx+math.cos(a)*r:.0f}" cy="{cy+math.sin(a)*r:.0f}" r="8" fill="#ffe3a8"/>'
    ring += f'<polygon points="{cx-90},{wy-50} {cx},{cy} {cx+90},{wy-50}" fill="none" stroke="#e8e2f2" stroke-width="6"/></g>'
    o += ring
    o += towers(R, wy - 30, x0=-20, x1=760, hmin=140, hmax=320, wmin=62, wmax=100, gap=(12, 30))
    o += f'<rect y="{wy-30}" width="{W}" height="30" fill="#1a2145"/>' + lamp_row(wy - 16, 16, W, 32, R)
    o += water(wy) + f'<clipPath id="cw"><rect y="{wy}" width="{W}" height="{H-wy}"/></clipPath>' + reflect('tw', wy, .3) + glints(wy + 6, H - 24, R, 80, cx=380)
    o += f'<path d="M0,{H-46} Q700,{H-84} {W},{H-50} L{W},{H} L0,{H}Z" fill="#c9a77f" opacity=".88"/>'
    o += palm(180, H - 40, 230, R, 24) + palm(1420, H - 44, 250, R, -28)
    return o

SCENES = {
 'jumeirah-beach-residence': (jumeirah_beach_residence, 'gold', (.74, .6)),
 'dubai-creek-harbour': (dubai_creek_harbour, 'dusk', (.35, .6)),
 'dubai-south': (dubai_south, 'gold', (.78, .62)),
 'emirates-hills': (emirates_hills, 'gold', (.5, .58)),
 'mohammed-bin-rashid-city': (mohammed_bin_rashid_city, 'dusk', (.39, .6)),
 'damac-hills': (damac_hills, 'gold', (.62, .6)),
 'jumeirah-lake-towers': (jumeirah_lake_towers, 'dusk', (.5, .62)),
 'dubai-sports-city': (dubai_sports_city, 'gold', (.68, .6)),
 'dubai-silicon-oasis': (dubai_silicon_oasis, 'blue', (.56, .62)),
 'al-furjan': (al_furjan, 'gold', (.44, .62)),
 'town-square': (town_square, 'gold', (.5, .6)),
 'tilal-al-ghaf': (tilal_al_ghaf, 'gold', (.51, .62)),
 'meydan': (meydan, 'dusk', (.56, .6)),
 'bluewaters-island': (bluewaters_island, 'dusk', (.24, .62)),
}

def build(slug):
    fn, pal, sun = SCENES[slug]
    R = random.Random(slug)
    body = fn(R)
    return f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{defs(pal, sun)}{body}<rect width="{W}" height="{H}" fill="url(#vig)"/></svg>'

def main(slugs):
    OUT.mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={'width': W, 'height': H})
        for s in slugs:
            svg = build(s)
            pg.set_content(f'<html><body style="margin:0">{svg}</body></html>')
            png = pg.screenshot(type='png')
            Image.open(io.BytesIO(png)).convert('RGB').save(OUT / f'dpn_{s}.jpg', quality=88, optimize=True)
            print('ok', s)
        b.close()

if __name__ == '__main__':
    main(sys.argv[1:] or list(SCENES))
