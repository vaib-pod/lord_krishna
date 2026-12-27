#!/usr/bin/env python3
"""
KRISHNA // SUDARSHAN CHAKRA  -  ASCII-art reel in Python

Every pixel of the video is a coloured text character. Each 5x8 cell of the
frame is matched to the character whose SHAPE fits it best.

    1. Krishna slowly rains in as falling characters, waist to crown
    2. the Sudarshan Chakra is forged on his finger: hub, spokes, rim, blades
    3. stars, then the whole universe opens out from behind him

    python krishna_ascii.py                  # renders krishna_reel.mp4
    python krishna_ascii.py still out.png    # just the finished frame
    python krishna_ascii.py frame 3.4 out.png   # any moment, in seconds

setup:  pip install -r requirements.txt      (+ ffmpeg on your PATH, see README.md)
keep next to this file: krishna_art.jpg  krishna_mask.png  DejaVuSansMono-Bold.ttf
"""
import sys, math, os, shutil, subprocess
from multiprocessing import Pool, cpu_count
import numpy as np, cv2
try: import cairo
except ImportError: import cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
CW, CH = 5, 8                        # one character cell
COLS, ROWS = W // CW, H // CH        # 216 x 240 characters
FONT = os.path.join(HERE, "DejaVuSansMono-Bold.ttf")
CHARS = " .'`,:;-_~^\"=+*/\\|()[]{}<>!?icvxzsoaejtrnulLTJYVXCOQ0UZ#%&@$8BWMNHKDRAPE3569"
FPS = 30

# ---- timing in seconds: change these to re-cut the animation ----
T_START, T_CROWN, T_LOTUS = 0.6, 8.7, 9.1    # Krishna starts / complete / lotus lights
T_CHAKRA, T_FORGED = 10.2, 16.4              # chakra starts / complete
T_STARS, T_SPACE, T_FULL = 17.7, 22.7, 27.4  # first stars / nebula opens / fills the frame
DURATION = 30.0
SPIN = 2.3                                   # chakra speed, radians per second

SC, OX, OY = 2.9, -8, 215            # artwork -> frame
P = lambda x, y: (x*SC + OX, y*SC + OY)
CHAKRA = (*P(98.5, 168), 214, .35)     # hub x, y, radius, sine of the angle we look up at it
GOLD, PALE = np.array([1., .69, .18], np.float32), np.array([1., .93, .68], np.float32)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)

def smooth(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)

def fbm(seed, base=3, octv=6):
    r = np.random.RandomState(seed); o = np.zeros((H//2, W//2), np.float32); amp = 1.
    for i in range(octv):
        k = base * 2**i; o += amp * cv2.resize(r.rand(int(k*16/9)+2, k+2).astype(np.float32), (W//2, H//2), interpolation=cv2.INTER_CUBIC); amp *= .55
    o = cv2.resize(o, (W, H)); return (o - o.min()) / (o.max() - o.min())

# ------------------------------------------------------------------ the hand
def paint_fingers(full, palm):
    """Index finger raised beside the thumb; middle, ring and little finger folded into the palm."""
    out = full.astype(np.float32); alpha = np.zeros((H, W), np.float32); mott = .72 + .56*cv2.GaussianBlur(fbm(63, 24, 3), (0, 0), 1.5)
    # one continuous palm behind the fingers, running up into the index finger and the web of the thumb
    (x0, y0), (x1, y1) = P(88, 231), P(108, 243); tone = np.median(out[int(y0):int(y1), int(x0):int(x1)].reshape(-1, 3), 0)
    pm = np.zeros((H, W), np.uint8); poly = [(80,212),(86,208),(98,205),(108.2,203),(109.2,207),(110.6,209.5),(112.6,209),(116,206),(121,214),(121,238),(80,238)]
    cv2.fillPoly(pm, [np.int32([P(x, y) for x, y in poly])], 255, cv2.LINE_AA); pm = cv2.GaussianBlur(pm, (0, 0), 1.2).astype(np.float32)/255
    sx, sy = (XX-OX)/SC, (YY-OY)/SC
    soft = pm*(1-smooth(221, 237, sy))*(1-smooth(110.5, 116, sx))*smooth(79, 86, sx)
    lift = 1 + .22*np.exp(-((sx-104.5)/6)**2)*(1-smooth(206, 230, sy))                 # the finger's root swells gently out of the palm
    out = out*(1-soft[..., None]) + (tone*(lift*(.80+.40*mott/1.28))[..., None])*soft[..., None]; alpha = np.maximum(alpha, soft)
    def finger(pts, base, rim, creases=(), nail=None, ao=.60, melt=None):
        nonlocal out, alpha
        best = np.full((H, W), 1e6, np.float32); nx = np.zeros((H, W), np.float32); ny = nx.copy(); rad = nx.copy() + 1
        q = [(*P(x, y), w*SC) for x, y, w in pts]
        fine = [tuple(np.array(a)*(1-t) + np.array(b)*t) for a, b in zip(q, q[1:]) for t in np.linspace(0, 1, 14)]
        for x, y, w in fine:
            dx, dy = XX-x, YY-y; d = np.sqrt(dx*dx + dy*dy) - w; k = d < best
            best[k] = d[k]; nx[k] = (dx/w)[k]; ny[k] = (dy/w)[k]; rad[k] = w
        keep = 1 - smooth(melt[0], melt[1], sy) if melt else 1.                        # 1 = separate finger, 0 = palm
        nx, ny = nx*keep, ny*keep
        a = np.clip(.5 - best/1.6, 0, 1); out = out*(1 - ao*keep*np.exp(-np.clip(best, 0, None)/7)*(best > -3)*np.maximum(palm, alpha))[..., None]   # contact shadow, only on skin
        nz = np.sqrt(np.clip(1 - nx*nx - ny*ny, 0, 1))
        c = np.array(base, np.float32)*((.16 + .80*nz**1.6 - .22*ny)*mott)[..., None]
        edge = np.clip(1-nz, 0, 1)**2.8*(.15 + .95*np.clip(.15 - .85*ny + .55*np.abs(nx), 0, 1))
        c = c + np.array(rim, np.float32)*edge[..., None]
        for x, y, wd in creases:
            X, Y = P(x, y); c = c*(1 - .30*np.exp(-((YY-Y-.10*(XX-X)**2/12)/3.6)**2)*(np.abs(XX-X) < wd*SC))[..., None]
        if nail:
            X, Y = P(nail[0], nail[1]); e = np.hypot((XX-X)/(nail[2]*SC), (YY-Y)/(nail[3]*SC)); c = c + (np.clip(1.15-e, 0, .3)/.3*np.array([12, 13, 24])[:, None, None]).transpose(1, 2, 0)
        a = a*keep
        out = out*(1-a[..., None]) + c*a[..., None]; alpha = np.maximum(alpha, a)
    skin, back = (40, 36, 92), (150, 178, 240)
    # raised index: knuckle beside the thumb, leaning very slightly to the hub
    finger([(104.6,233,6.0),(103.7,220,6.3),(102.6,207,6.2),(101.2,194,5.6),(100.0,183,5.5),(98.5,168,5.1),(97.5,156,4.8),(96.9,149,4.1)], skin, back, creases=((101.6,199,5),(99.6,181,5),(97.7,159,4)), melt=(200, 217))
    finger([(76.5,211,4.2),(75.8,218,4.4),(78.2,226,3.8)], (33,29,78), back, nail=(78.0,225.5,2.1,2.6))
    finger([(84.6,205.5,4.8),(83.8,216,5.0),(86.0,227,4.3)], (36,32,85), back, nail=(85.8,226.5,2.5,3.1))
    finger([(94.0,203,5.0),(93.2,215,5.3),(95.2,228,4.6)], (39,35,91), back, nail=(95.0,227.5,2.7,3.4))
    return np.clip(out, 0, 255).astype(np.uint8), alpha

# ------------------------------------------------------------------ artwork layers
def load_layers():
    art = cv2.imread(os.path.join(HERE, "krishna_art.jpg"))[:, :, ::-1].copy()
    mask = cv2.imread(os.path.join(HERE, "krishna_mask.png"), 0).astype(np.float32)/255
    h, w = mask.shape; y, x = np.mgrid[0:h, 0:w]
    hole = np.zeros((h, w), np.uint8)                              # lift out the small chakra, its trails and the old fingers
    cv2.ellipse(hole, (91, 157), (59, 34), 0, 0, 360, 255, -1); hole[(y > 186) & (x > 74)] = 0
    old = np.zeros((h, w), np.uint8)
    cv2.fillPoly(old, [np.int32([(86,150),(103,150),(103,190),(110,197),(111,203),(111,207),(108,214),(104,217),(80,217),(74,212),(76,198),(86,188)])], 255); hole |= old
    hole[434:457, 146:242] = 255                                   # lower mist kept clear of lettering
    plate = cv2.inpaint(art, hole, 4, cv2.INPAINT_TELEA)
    # silhouette: strong where he is solid, dissolving downwards
    a = smooth(.05, .34, cv2.GaussianBlur(mask, (0, 0), 1.0))
    a[(hole > 0) & (y < 200)] = 0; a[(x < 69) & (y < 215)] = 0; a[(old > 0) & (y < 213)] = 0; a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), .6)
    a *= 1 - smooth(355, 440, y + 0.)
    # place in the 9:16 frame, mirroring the nebula into the extra height
    M = np.float32([[SC, 0, OX], [0, SC, OY]])
    full = cv2.warpAffine(plate, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    top, bot = OY, OY + h*SC                                       # calm nebula continues above and below
    k = np.maximum(1-smooth(top+5, top+150, YY), smooth(bot-300, bot-40, YY))[..., None]
    n1, n2 = fbm(3), fbm(11); fil = np.clip(1-np.abs(n1-.5)*8, 0, 1)**2
    ext = (n1**1.5)[..., None]*np.array([52, 74, 190.]) + (np.clip(n2-.42, 0, 1)*fil + .5*np.clip(n2-.45, 0, 1))[..., None]*np.array([150, 90, 330.])
    full = (full*(1-k) + ext*k).clip(0, 255).astype(np.uint8)
    rs = np.random.RandomState(9)
    for _ in range(150):
        X, Y = rs.randint(0, W), rs.randint(0, H)
        if k[Y, X, 0] > .5: cv2.circle(full, (X, Y), rs.randint(1, 4), (215, 225, 255), -1, cv2.LINE_AA)
    alpha = np.clip(cv2.warpAffine(a.astype(np.float32), M, (W, H), flags=cv2.INTER_CUBIC), 0, 1)
    full, hand = paint_fingers(full, alpha); alpha = np.maximum(alpha, hand)
    # local contrast so the face, beads and hands survive the character grid
    lab = cv2.cvtColor(full, cv2.COLOR_RGB2LAB); lab[..., 0] = cv2.createCLAHE(1.3, (4, 6)).apply(lab[..., 0])
    full = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)
    full = cv2.addWeighted(full, 1.7, cv2.GaussianBlur(full, (0, 0), 7), -.7, 0).astype(np.float32)/255
    lum = full.mean(2, keepdims=True); full = np.clip(lum + (full-lum)*1.30, 0, 1)
    fig = np.clip(full**1.35*1.02, 0, 1)
    # lift the shadows inside him so face and hands read as dark blue, not black
    m = cv2.GaussianBlur(fig.max(2), (0, 0), 14)[..., None]; fig = fig*(1 + 1.0*np.exp(-m/.25)) + np.array([.015, .03, .09], np.float32)
    fig = fig*(1 - .28*smooth(.55, 1., fig.max(2))[..., None])
    space = np.clip(full**1.9*.80, 0, 1)
    d = np.hypot(XX-CHAKRA[0], YY-CHAKRA[1])                        # gold light the chakra throws on him
    cast = (fig.max(2)*.55*np.exp(-(d/270)**2))[..., None]*GOLD
    return fig, space, alpha, cast

# ------------------------------------------------------------------ sudarshan chakra
def chakra_face(angle, N=900):
    """Flat wheel, seen face-on: RGBA float."""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, N, N); c = cairo.Context(s)
    c.translate(N/2, N/2); c.scale(N/2.16, N/2.16); c.rotate(angle)
    def ring(r, w, col): c.new_path(); c.arc(0, 0, r, 0, 7); c.set_line_width(w); c.set_source_rgb(*col); c.stroke()
    G, D, B = (.96, .63, .10), (.50, .27, .02), (1., .86, .42)
    n = 28
    for i in range(n):                                              # sweeping blades
        a = i*2*math.pi/n; q = 2*math.pi/n; pt = lambda r, t: (r*math.cos(a+q*t), r*math.sin(a+q*t))
        c.new_path(); c.move_to(*pt(.84, 0)); c.curve_to(*pt(.92, .1), *pt(1., .6), *pt(1.06, 1.25)); c.curve_to(*pt(.97, 1.1), *pt(.90, 1.), *pt(.84, .95)); c.close_path()
        c.set_source_rgb(*G); c.fill()
    ring(.80, .13, G); ring(.865, .018, B); ring(.735, .018, B); ring(.80, .02, D)
    for i in range(40):
        a = i*math.pi/20; c.new_path(); c.arc(.80*math.cos(a), .80*math.sin(a), .018, 0, 7); c.set_source_rgb(*B); c.fill()
    for i in range(6):                                              # spokes
        c.save(); c.rotate(i*math.pi/3); c.new_path(); c.move_to(.18, -.022); c.curve_to(.38, -.070, .5, -.070, .74, -.032)
        c.line_to(.74, .032); c.curve_to(.5, .070, .38, .070, .18, .022); c.close_path(); c.set_source_rgb(*G); c.fill()
        c.move_to(.24, 0); c.line_to(.70, 0); c.set_line_width(.016); c.set_source_rgb(*B); c.stroke(); c.restore()
    ring(.150, .12, G); ring(.205, .014, B)
    s.flush(); return np.frombuffer(bytes(s.get_data()), np.uint8).reshape(N, N, 4)[..., [2, 1, 0, 3]].astype(np.float32)/255

def forge(f, q, angle, N=900):
    """Part-built wheel, q 0..1: hub, spokes growing outwards, rim sweeping round, blades sweeping round."""
    y, x = np.mgrid[0:N, 0:N].astype(np.float32); x -= N/2; y -= N/2; r = np.hypot(x, y)*2.16/N
    th = (np.arctan2(y, x) - angle) % (2*math.pi)
    reach = np.interp(q, [0, .10, .42], [.0, .23, .735]); rim = np.interp(q, [.42, .68], [-.1, 6.45]); bl = np.interp(q, [.68, 1.], [-.1, 6.5])
    inner = (r <= .735); mid = (r > .735) & (r <= .876); m = np.where(inner, np.clip((reach-r)/.012, 0, 1), np.where(mid, np.clip((rim-th)/.04, 0, 1), np.clip((bl-th)/.04, 0, 1)))
    if q >= 1: m = np.ones_like(m)
    hot = np.where(inner, np.exp(-np.clip(reach-r, 0, 9)/.05)*(q < .42), np.where(mid, np.exp(-np.clip(rim-th, 0, 9)/.30)*(q < .68), np.exp(-np.clip(bl-th, 0, 9)/.30)*(q < 1)))*m
    f = f*m[..., None]; f[..., :3] += (hot*f[..., 3])[..., None]*np.array([1., .85, .5], np.float32)*1.1
    return f.astype(np.float32)

def build_chakra(angle=0., scale=1., built=1.):
    """Tilted wheel with thickness, fixed studio highlights, light trails. -> rgb, alpha, glow"""
    cx, cy, R, T = CHAKRA; R *= scale; N = 900; k = 2.16*R/N; th = math.radians(-4)
    f = chakra_face(angle, N)
    if built < 1: f = forge(f, built, angle, N)
    # We look UP at it: the near edge is the top of the ellipse, we see the underside,
    # and the wheel's thickness shows above the face, never below it.
    D, cph = 5.2*R, math.sqrt(1-T*T)
    def project(X, Z, up=0.):                                       # X right, Z towards us, up = height above the underside
        w = D/(D - Z*cph + up*T); u, v = X*w, -(Z*T + up*cph)*w
        return cx + u*math.cos(th) - v*math.sin(th), cy + u*math.sin(th) + v*math.cos(th)
    def place(im, up):
        q = k*N/2; M = cv2.getPerspectiveTransform(np.float32([[0, 0], [N, 0], [N, N], [0, N]]), np.float32([project(-q, q, up), project(q, q, up), project(q, -q, up), project(-q, -q, up)]))
        return cv2.warpPerspective(im, M, (W, H), flags=cv2.INTER_AREA)
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); xx = (xx-N/2)*2.16/N; yy = (yy-N/2)*2.16/N; rr = np.hypot(xx, yy); an = np.arctan2(yy, xx)
    rgb = np.zeros((H, W, 3), np.float32); al = np.zeros((H, W, 1), np.float32); f = f.astype(np.float32)
    # side wall: faces us, darker low down, a bright line where its top edge catches the light
    thick = 15*R/214
    for i in range(11, -1, -1):
        up = thick*i/11; v = .40 + .38*(i/11) + (.75 if i == 11 else 0)
        e = f.copy(); e[..., :3] = f[..., 3:]*np.array([.98, .60, .14], np.float32)*(v*(.80 + .30*np.cos(an + 1.0)))[..., None]
        e = place(e, up); rgb = rgb*(1-e[..., 3:]) + e[..., :3]; al = np.maximum(al, e[..., 3:])
    # underside: in its own shade, deepest at the hub and the near edge; light from behind him grazes the far right
    sh = .68 + .32*np.clip(yy*.75 + xx*.45, -1, 1) + .42*np.exp(-((an-.75)/.42)**2)*smooth(.5, .9, rr) + .16*np.cos(an*2 - 2.2)**6
    sh = sh*(1 - .45*np.exp(-((rr-.10)/.17)**2))
    t = f.copy(); t[..., :3] *= sh[..., None]
    t[..., :3] += f[..., 3:]*np.array([.04, .05, .13], np.float32)*np.clip(.5 + .6*yy, 0, 1)[..., None]     # blue bounce from space below
    e = place(t, 0); rgb = rgb*(1-e[..., 3:]) + e[..., :3]*1.18; al = np.maximum(al, e[..., 3:])
    # collar: a gold sleeve under the hub that grips the finger; we look up into its open end
    drop, wr = 17*R/214, 23*R/214; tilt = .055                      # length, radius, lean of the finger
    X = XX - cx - tilt*(YY-cy); arc = lambda y0, sgn: y0 + sgn*wr*T*np.sqrt(np.clip(1-(X/wr)**2, 0, 1))
    ins = np.clip((wr-np.abs(X))/1.5, 0, 1)
    wall = ins*np.clip((YY-arc(cy-4, -1))/1.5, 0, 1)*np.clip((arc(cy+drop, 1)-YY)/1.5, 0, 1)*float(smooth(.02, .12, built))
    u = X/wr; metal = .50 + .75*np.exp(-((u-.45)/.22)**2) + .28*np.exp(-((u+.62)/.16)**2)
    lip = np.exp(-(np.abs(YY-arc(cy+drop, 1))/2.6)**2) + np.exp(-(np.abs(YY-arc(cy+drop, -1))/2.2)**2)
    cr = GOLD*metal[..., None]*1.05 + PALE*(lip*.95)[..., None]
    inside = (YY > arc(cy+drop, -1)+1) & (YY < arc(cy+drop, 1)-2); cr = np.where(inside[..., None], cr*.22, cr)      # dark mouth of the sleeve
    rgb = rgb*(1-wall[..., None]) + cr*wall[..., None]; al = np.maximum(al, wall[..., None])
    d = np.hypot(XX-cx, (YY-cy)/T)/R
    glow = (np.exp(-np.maximum(d-.55, 0)**2*2.6)*.36 + np.exp(-(np.hypot(XX-cx, YY-cy)/(R*1.0))**2)*.20)[..., None]*GOLD
    tr = np.zeros((H, W, 3), np.float32)
    for i, (r, l, w) in enumerate(((1.20, 2.2, 5), (1.33, 1.6, 3), (1.27, 1.9, 4), (1.46, 1.1, 2))):   # streaks of light
        a0 = angle*2.3 + i*1.75
        for j in range(60):
            p = lambda q: tuple(int(v) for v in project(R*r*math.cos(q), -R*r*math.sin(q), thick*.5))
            q = a0 + l*j/60; cv2.line(tr, p(q), p(q + l/60*1.3), tuple(float(z)*.7*(j/60)**1.6 for z in GOLD), w, cv2.LINE_AA)
    return np.clip(rgb, 0, 1.2), al, (glow*(.45+.55*built) + tr*scale*float(smooth(.80, 1., built))).astype(np.float32)

# ------------------------------------------------------------------ ascii engine
class Ascii:
    def __init__(s):
        f = ImageFont.truetype(FONT, 8); g = []
        for ch in CHARS:
            im = Image.new("L", (CW, CH)); ImageDraw.Draw(im).text((0, -1), ch, 255, font=f); g.append(np.array(im, np.float32)/255)
        s.g = np.array(g); s.cov = s.g.mean((1, 2)); s.top = np.percentile(s.cov, 97)
        b = np.array([cv2.GaussianBlur(q, (0, 0), .9) for q in s.g]).reshape(len(g), -1)
        s.b = b; s.bb = (b*b).sum(1)
    def render(s, img, seed=0, rain=None):
        """img: float HxWx3 -> uint8 HxWx3 made only of coloured characters."""
        lum = img.max(2)
        P = lum.reshape(ROWS, CH, COLS, CW).transpose(0, 2, 1, 3).reshape(-1, CH*CW)
        m = P.max(1, keepdims=True); mean = P.mean(1)
        # shape target: normalised cell, scaled so brighter cells want denser glyphs
        T = P/(m+1e-6) * (.10 + .85*np.clip(m, 0, 1)**.75)
        k = (T @ s.b.T)*-2 + s.bb[None]
        r = np.random.RandomState(seed).rand(*k.shape); k = k + r*(.25 + 2.2*m)
        i = k.argmin(1); i[mean < .03] = 0
        # each character is filled with the artwork's own colour, so detail survives inside the strokes
        px = img + .55*(img - cv2.GaussianBlur(img, (0, 0), 3.5))
        px = np.clip(px, 0, None); px = px/(1 + .22*px.max(2, keepdims=True)**2)*1.14
        s.text = ["".join(CHARS[j] for j in row) for row in i.reshape(ROWS, COLS)]
        G = s.g[i].reshape(ROWS, COLS, CH, CW).transpose(0, 2, 1, 3).reshape(H, W)
        if rain is not None:                                         # loose falling characters
            g = np.random.RandomState(seed*7+1).randint(20, len(CHARS), (ROWS, COLS))
            RG = s.g[g].transpose(0, 2, 1, 3).reshape(H, W)[..., None]*cv2.resize(rain, (W, H), interpolation=cv2.INTER_NEAREST)
        ink = .16 + 1.02*np.clip(G*1.25, 0, 1)                       # strokes over a faint tint of the same colour
        out = np.clip(ink[..., None]*px*255, 0, 255).astype(np.uint8)
        if rain is not None: out = cv2.add(out, np.clip(RG*330, 0, 255).astype(np.uint8))
        sm = cv2.resize(out, (W//4, H//4), interpolation=cv2.INTER_AREA)     # bloom
        gl = cv2.addWeighted(cv2.GaussianBlur(sm, (0, 0), 2.5), .30, cv2.GaussianBlur(sm, (0, 0), 14), .16, 0)
        return cv2.add(out, cv2.resize(gl, (W, H)))



def compose(L, chakra=None, reveal=0., ignite=1.):
    """reveal: 0..1 or a per-pixel map of how much of the background has appeared."""
    fig, space, a, cast = L; a3 = a[..., None]
    r = reveal[..., None] if isinstance(reveal, np.ndarray) else reveal
    body = fig + (cast*ignite if chakra else 0)
    if chakra is None: return (space*r*(1-a3) + body*a3).astype(np.float32)
    rgb, al, glow = chakra; cx, cy, R, T = CHAKRA
    hub = np.clip(1.12 - np.hypot(XX-cx, (YY-cy)/T)/R, 0, .12)[..., None]/.12
    hub = np.maximum(hub, 0)
    img = space*r*(1-(.72+.16*np.exp(-((XX-cx)/60)**2))[..., None]*hub) + glow*ignite
    head = cv2.GaussianBlur(np.where(XX > cx+90, a, 0).astype(np.float32), (0, 0), 16)[..., None]
    arm = cv2.GaussianBlur(np.roll(np.where(XX < cx+90, a, 0).astype(np.float32), 9, axis=1), (0, 0), 6)[..., None]   # finger's soft shade on the wheel
    img = img*(1-al) + rgb*(1 - .62*np.clip(head*1.5, 0, 1))*(1 - .45*arm)*al     # wheel sits behind his face, shaded where it tucks in
    # the finger goes THROUGH the wheel: in front below the collar's mouth, behind the metal above it
    drop, wr = 17*R/214, 23*R/214; X = XX - cx - .055*(YY-cy)
    mouth = cy + drop - wr*T*np.sqrt(np.clip(1-(X/wr)**2, 0, 1))
    zone = (np.abs(XX-cx) < 46) & (YY < cy+drop+wr)
    above = np.clip((mouth-YY)/1.5+.5, 0, 1)*zone
    a3 = a3*(1 - al*above[..., None])
    grip = np.exp(-(np.clip(YY-mouth, 0, None)/13)**2)*(YY > mouth-2)*zone
    body = body*(1 - .72*grip[..., None])                           # contact shadow where the collar holds the skin
    body = body*(1 + .9*above[..., None]) + np.array([.04, .06, .17], np.float32)*above[..., None]      # tip catches the light above the wheel
    body = body + GOLD*(.10*ignite*above*a*np.clip(.4+np.abs(X)/18, 0, 1))[..., None]   # fingertip lit gold from the wheel around it
    return (img*(1-a3) + body*a3).astype(np.float32)

# ------------------------------------------------------------------ the animation
class Reel:
    def __init__(s):
        s.eng, s.L = Ascii(), load_layers(); r = np.random.RandomState(12)
        cell = lambda im: cv2.resize(im, (COLS, ROWS), interpolation=cv2.INTER_AREA)
        s.ca = cell(s.L[2]); s.cl = cell(s.L[0].max(2)*s.L[2])
        s.noise = r.rand(ROWS, COLS).astype(np.float32)
        gy, gx = np.mgrid[0:ROWS, 0:COLS].astype(np.float32); s.gy, s.gx = gy, gx
        # when each character locks: from the waist up (the lotus lights up last)
        up = 1 - np.clip((gy - 46)/(178-46), 0, 1)
        lx, ly = P(180, 296); s.lotus = np.exp(-((gx-lx/CW)/27)**2 - ((gy-ly/CH)/14)**2)
        span = T_CROWN - T_START; L0 = (.86*up + .14*s.noise)*span
        s.lock = T_START + L0; s.lotus = cv2.resize(np.clip(s.lotus*1.7, 0, 1).astype(np.float32), (W, H))[..., None]
        s.speed = 24 + 34*r.rand(COLS); s.phase = r.rand(COLS)*400; s.tail = 9 + 20*r.rand(COLS)
        s.wob = fbm(31, 4)-.5
        s.sparks = r.rand(170, 5); r2 = np.random.RandomState(77)
        s.stars = [(r2.randint(0, W), r2.randint(0, H), r2.rand(), r2.rand(), r2.rand()) for _ in range(330)]
        s.stars = [p for p in s.stars if s.L[2][p[1], p[0]] < .05]

    def frame(s, n):
        t = n/FPS
        fig, space, a, cast = s.L; rain = None
        # 1. Krishna: rain -> lock -> settle
        if t < T_CHAKRA + .2:
            done = np.clip((t - s.lock)/.16, 0, 1); flash = done*np.exp(-np.clip(t-s.lock, 0, None)/.34)
            D = cv2.resize(done.astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST)
            F = cv2.resize(flash.astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST)[..., None]
            u = t - T_LOTUS; lit = float(smooth(0, 1.0, u))
            grey = fig.mean(2, keepdims=True)*np.array([.22, .30, .75], np.float32); w = s.lotus*(1-min(lit, 1))
            fig = fig*(1-w) + grey*w
            fig = fig*(1 + 1.1*F) + F*np.array([.10, .20, .42], np.float32); a = a*D
            head = (s.speed*t + s.phase) % (ROWS + 90); d = head[None] - s.gy         # distance behind each falling head
            tr = np.where((d >= 0) & (d < s.tail), np.exp(-d/(s.tail*.45)), 0)
            near = .34 + 1.1*np.clip(cv2.GaussianBlur(s.ca, (0, 0), 7)*1.3, 0, 1)
            k = tr*near*(1-done*(s.ca > .15))*smooth(-.25, .10, t)*(1-smooth(T_CROWN-.8, T_CHAKRA-.1, t))
            rain = (k[..., None]*np.array([.22, .45, 1.]) + ((d >= 0) & (d < 1.2))[..., None]*k[..., None]*np.array([.6, .5, .2])).astype(np.float32)
        # 2. chakra: forged piece by piece, then spins on
        ck, ignite = None, 0.
        if t >= T_CHAKRA:
            u = t - T_CHAKRA; q = min(1., u/(T_FORGED-T_CHAKRA))
            ignite = (.35 + .75*q)*float(smooth(0, .8, u)); ck = build_chakra(.1 + SPIN*u, 1., q)
        # 3. the universe unfolds at a steady pace
        rev = 0.; wave = None
        if t >= T_SPACE:
            u = (t - T_SPACE)/(T_FULL - T_SPACE); cx, cy = P(190, 190); dist = np.hypot(XX-cx, (YY-cy)*.86) + 420*s.wob
            R = -150 + 1900*min(u, 1.2)**1.15; rev = smooth(0, 260, R-dist)
            wave = (np.exp(-((dist-R)/20)**2) + .40*np.exp(-np.clip(R-dist, 0, None)/110)*(dist < R))*.40*float(smooth(0, .12, u)*(1-smooth(.75, 1., u)))
        img = compose((fig, space, a, cast), ck, rev if isinstance(rev, np.ndarray) else 0., ignite)
        if wave is not None: img = img + (wave*(1-.75*a))[..., None]*np.array([.55, .72, 1.1], np.float32)
        # stars come out one by one before the nebula, and keep twinkling
        if t >= T_STARS:
            st = np.zeros((H, W, 3), np.float32)
            for X, Y, p, q0, k in s.stars:
                v = t - T_STARS - p*(T_SPACE-T_STARS)*.95
                if v <= 0: continue
                b = min(1, v/.5)*(.45+.55*k)*(.65+.35*math.sin(t*(1.5+3*q0)+q0*40))
                cv2.circle(st, (X, Y), 1 + int(2.9*k**2), (.78*b, .87*b, 1.*b), -1, cv2.LINE_AA)
            img = np.maximum(img, st*(1-a[..., None])*(1 if ck is None else 1-ck[1]))
        # gold sparks thrown off the wheel
        if ck is not None:
            cx, cy, R0, T = CHAKRA; u = t - T_FORGED; sp = np.zeros((H, W, 3), np.float32)
            for p in s.sparks:
                life = 1.3 + 1.8*p[0]; v = ((u - p[1]*life) / life)
                if v < 0: continue
                v %= 1; an = p[2]*2*math.pi + 1.2*v; rr = R0*(1.0 + (.35+.75*p[3])*v)
                b = (1-v)**1.5*min(1, v*8)*.85
                cv2.circle(sp, (int(cx+rr*math.cos(an)), int(cy+rr*T*math.sin(an) - 130*v*p[4])), 2 + int(p[3]*2.4), tuple(float(z*b) for z in PALE), -1, cv2.LINE_AA)
            img = np.maximum(img, sp)
        return s.eng.render(img, n//5, rain)

def encode(job):
    k, a, b = job; cv2.setNumThreads(1); out = os.path.join(HERE, f"_part{k:02d}.mp4"); reel = Reel()
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "13M", "-bufsize", "26M", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for n in range(a, b): p.stdin.write(reel.frame(n).tobytes())
    p.stdin.close()
    if p.wait(): raise RuntimeError("ffmpeg failed")
    return out

def render_reel(path):
    if not shutil.which("ffmpeg"): sys.exit("ffmpeg was not found. Install it and make sure it is on your PATH (see README.md).")
    N = int(round(DURATION*FPS)); jobs = max(1, min(cpu_count(), 8))
    e = np.linspace(0, N, jobs+1).astype(int); print(f"rendering {N} frames on {jobs} cores...")
    with Pool(jobs) as pool: parts = pool.map(encode, [(k, e[k], e[k+1]) for k in range(jobs)])
    lst = os.path.join(HERE, "_parts.txt"); open(lst, "w").write("".join(f"file '{os.path.basename(p)}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", lst, "-c", "copy", "-movflags", "+faststart", path], check=True)
    for f in parts + [lst]: os.remove(f)
    print("saved", path)

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "reel"
    if mode == "still": Image.fromarray(Ascii().render(compose(load_layers(), build_chakra(.1), 1.))).save(sys.argv[2])
    elif mode == "frame":
        reel = Reel()
        for t, out in zip(sys.argv[2::2], sys.argv[3::2]): Image.fromarray(reel.frame(int(float(t)*FPS))).save(out)
    else: render_reel(sys.argv[2] if len(sys.argv) > 2 else "krishna_reel.mp4")
