# Builds the Tacklebox theme for Momentum: animations, menu icons and pictures.
import struct, os, io, json, base64, gzip, tarfile, sys
import heatshrink2
from art import *
W, H, TAU = 128, 64, math.tau
sin = math.sin
new = lambda light=False, w=W, h=H: np.full((h, w), light)

def bed(img, seed=1, amp=2, base=59):
    r = random.Random(seed); p = r.random()*9
    for x in range(W):
        y = int(base + amp*sin(x/17+p) + sin(x/5+p)*.8)
        img[y:, x] = False; img[y, x] = True
        for yy in range(y+2, H):
            if (x*7+yy*13+seed) % 11 == 0: img[yy, x] = True
def weed(img, x, h, ph, base=61, n=1):
    for i in range(h):
        xx = int(round(x + sin(ph+i/4.5)*i/7))
        yy = base-i
        if 0 <= xx < W and 0 <= yy < H:
            img[yy, xx] = True
            if i % 5 == 2 and 0 <= xx-2 and xx+1 < W: img[yy-1, xx-1] = img[yy-2, xx-2 if n else xx] = True
            if i % 5 == 4 and xx+2 < W: img[yy-1, xx+1] = img[yy-2, xx+2] = True
def ring(img, x, y, r):
    for yy in range(max(0,int(y-r-1)), min(H,int(y+r+2))):
        for xx in range(max(0,int(x-r-1)), min(W,int(x+r+2))):
            if abs(math.hypot(xx-x, yy-y)-r) < .55: img[yy, xx] = True
def bubbles(img, t, src, seed=0, n=4):
    r = random.Random(seed)
    for i in range(n):
        q = (t + r.random()) % 1; x0 = src[0]+r.uniform(-3,3); rr = r.choice((0, 1, 1.6, 2.2))
        ring(img, round(x0+sin(q*9+i)*2.5), round(src[1]-q*(src[1]-4)), rr) if rr else dot(img, x0+sin(q*9+i)*2.5, src[1]-q*(src[1]-4))
def dot(img, x, y, v=True):
    x, y = int(round(x)), int(round(y))
    if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]: img[y, x] = v
def snow(img, t, seed, n=16):
    r = random.Random(seed)
    for i in range(n): dot(img, (r.random()*W + sin(t*TAU+i)*1.5), (r.random()+t*r.choice((1,1,2))) % 1*58)
FISHY = ['..##...#','.####.##','#.######','.####.##','..##...#']
def small(img, x, y, flip=False, alt=False):
    for j, r in enumerate(FISHY):
        r = r[::-1] if flip else r
        for i, c in enumerate(r):
            if c == '#': dot(img, x+i, y+j+(1 if alt and i > 5 else 0))
def jelly(img, x, y, ph, k=1.):
    sq = 1+.14*sin(ph); L = Layer(W, H)
    b = L.mask(lambda d: d.pieslice([(x-7*k*sq)*S, (y-6*k/sq)*S, (x+7*k*sq)*S, (y+6*k/sq)*S], 180, 360, fill=255))
    img[grow(b)] = False; thr = np.tile(BAYER, (H//4, W//4)); img[b & (thr < .35)] = True; img[b & ~shrink(b)] = True
    for i in range(-2, 3):
        for q in range(int(13*k)): dot(img, x+i*2.6*k*sq+sin(ph+q/2.4+i)*q/7, y+1+q) if (q+i) % 4 else None

SC = {}
def scene(name, passive, active=0, fps=6, order=None, duration=3600, cooldown=5, level=(1,30), mood=(0,14), weight=3, bubble=None):
    def deco(fn):
        SC[name] = dict(frames=[fn(i) for i in range(passive+active)], p=passive, a=active, fps=fps, order=order or list(range(passive+active)), duration=duration, cd=cooldown, level=level, mood=mood, weight=weight, bubble=bubble)
        return fn
    return deco

def gap(n, i): return i/n
@scene('TB_Cruise', 16, 8, fps=7, mood=(0,9), weight=5, bubble=('Snack\\nspotted!', 3, 24, 17, 20))
def cruise(i):
    img = new(); q = (i % 16)/16
    if i < 16:
        b = sin(q*TAU)*2.2; snow(img, q, 4); lx, ly = 40+0, 21+b; glow(img, 40+sin(q*TAU)*1.5, 24+b, 27)
        for x, h in ((6,16),(14,10),(104,14),(118,20)): weed(img, x, h, q*TAU+x)
        bed(img); bubbles(img, q, (50,40), 2)
        angler(img, 72, 40+b, 1, .25+.12*sin(q*TAU), tail=sin(q*TAU*2), fin=sin(q*TAU*2)*1.6, lure=(sin(q*TAU)*1.5, -1.5*sin(q*TAU)), look=(0,0))
    else:
        a = i-16; o = [.3,.7,1.15,1.25,.1,0,.2,.1][a]; dx = [0,1,-4,-9,-11,-9,-5,-2][a]
        snow(img, a/8, 4); glow(img, 43+dx, 24, 27)
        for x, h in ((6,16),(14,10),(104,14),(118,20)): weed(img, x, h, a/8*TAU+x)
        bed(img)
        if a < 4: small(img, [6,13,21,27][a], [30,33,36,38][a], True, a % 2)
        angler(img, 72+dx, 40, 1, o, tail=sin(a*2.2), fin=sin(a*2)*2, lure=(0,-2 if a > 1 else 0), eye='open' if a < 4 else 'happy')
        if a in (4,5):
            for x, y in ((24,28),(22,38),(26,50),(18,33)): ring(img, x, y, 1.4)
    return img
@scene('TB_Sleep', 16, 4, fps=4, mood=(0,12), weight=3, order=list(range(16))+[16,17,18,17,18,19], bubble=('Huh? Oh.\\nIt is you.', 74, 20, 17, 21))
def sleep(i):
    img = new(); q = (i % 16)/16
    snow(img, q, 9, 12)
    for x, h in ((8,20),(112,24),(121,15)): weed(img, x, h, q*TAU+x)
    bed(img, 5, 1.5, 58); b = sin(q*TAU)*1.1
    if i < 16:
        angler(img, 58, 41+b, 1, 0+.06*max(0,sin(q*TAU)), tail=.2*sin(q*TAU), lure=(3,5+b), lit=.1, eye='shut')
        for n in range(3):
            z = (q+n/3) % 1; text(img, 'Z' if z > .35 else 'z', int(66+z*18+sin(z*8)*3), int(24-z*18))
    else:
        a = i-16; angler(img, 58, 41, 1, [.1,.35,.4,.1][a], tail=.3, lure=(3-a,5-a*1.5), lit=[.2,.7,1,.6][a], eye=['shut','open','open','mad'][a], look=(4,0)); 
    return img
@scene('TB_Grumpy', 12, 4, fps=6, mood=(8,14), weight=6, order=list(range(12))+[12,13,14,15,14,15], bubble=('Feed me.\\nNow.', 3, 22, 13, 18))
def grumpy(i):
    img = new(); q = (i % 12)/12; snow(img, q, 3)
    bed(img, 7); a = i-12; sh = (a % 2)*2-1 if i >= 12 else 0
    glow(img, 40, 24, 20 if i >= 12 or i % 6 else 12)
    angler(img, 72+sh, 40+sin(q*TAU), 1, .9 if i >= 12 else .04, tail=sin(q*TAU*2)*.8 if i < 12 else sh, fin=sin(q*TAU)*1.2, lure=(0, sin(q*TAU*2)), eye='mad', lit=.9 if i % 6 else .6)
    return img
@scene('TB_Wreck', 20, 0, fps=5, mood=(0,14), level=(1,30), weight=3)
def wreck(i):
    img = new(); q = i/20; snow(img, q, 11, 14); L = Layer(W, H); thr = np.tile(BAYER, (H//4, W//4))
    P = lambda p: L.mask(lambda d: d.polygon([(x*S, y*S) for x, y in p], fill=255))
    Ln = lambda p, w=1.2: L.mask(lambda d: d.line([(x*S, y*S) for x, y in p], fill=255, width=int(w*S)))
    hull = P([(54,38),(60,44),(98,48),(120,40),(124,43),(116,62),(62,62)])
    fx = 118-150*q if q < .5 else 118-150*q; fx = 140-q*170; fy = 24+sin(q*TAU*2)*2
    for m in (Ln([(78,47),(72,14)],1.5), Ln([(98,48),(101,22)],1.5), Ln([(64,24),(82,21)]), Ln([(93,30),(109,33)]), Ln([(72,14),(56,40)],.9), Ln([(101,22),(121,41)],.9)): img[m] = True
    sail = P([(66,26),(80,23),(82,36),(77,33),(74,38),(69,34)]); img[sail & (thr < .3)] = True; img[sail & ~shrink(sail)] = True
    near = np.clip(1-np.abs(np.arange(W)-fx+10)/46, .12, .75); img[hull] = False; img[hull & (thr < near[None,:])] = True; img[hull & ~shrink(hull)] = True
    for x in (70,82,94,106): img[P([(x,50),(x+5,50.5),(x+5,54.5),(x,54)])] = False
    for y in (52,57): img[Ln([(60,y-4),(118,y)],.8) & hull] = False
    for x, h in ((5,18),(16,11),(42,13),(124,9)): weed(img, x, h, q*TAU+x)
    bed(img, 3, 1.2, 60); glow(img, fx-15, fy-9, 17)
    angler(img, fx, fy, .52, .3, tail=sin(q*TAU*5), fin=sin(q*TAU*5)*1.5)
    return img
@scene('TB_Jellies', 16, 0, fps=5, mood=(0,10), weight=3)
def jellies(i):
    img = new(); q = i/16; snow(img, q, 21, 18)
    for x, y, s, k in ((18,40,0,1.2),(38,18,1.7,.8),(108,24,3,1.1),(122,50,4.4,.8),(8,14,5.2,.7)): jelly(img, x+sin(q*TAU+s)*2, y+sin(q*TAU+s+1)*3, q*TAU*2+s, k)
    b = sin(q*TAU)*1.6; glow(img, 47, 31+b, 20); angler(img, 70, 43+b, .8, .35, tail=sin(q*TAU*2), fin=sin(q*TAU*2)*1.5, eye='happy', lure=(sin(q*TAU),0))
    return img
@scene('TB_Kraken', 20, 0, fps=5, mood=(0,14), level=(1,30), weight=1)
def kraken(i):
    img = new(); q = i/20; thr = np.tile(BAYER, (H//4, W//4)); snow(img, q, 31, 14); X, Y = np.meshgrid(np.arange(W), np.arange(H))
    s = 26-abs(q-.5)*44 if True else 0; s = max(0, 24*sin(math.pi*q))
    d = np.hypot((X-92)/1.25, Y-30); body = d < 34; img[body & (thr < .10)] = True
    eye = np.hypot((X-92), (Y-30)*(26/max(s,.1))) < 26
    if s > 1.5:
        img[grow(eye)] = True; img[eye] = False; img[eye & (thr < .62)] = True
        px = 92-8*sin(q*TAU); pup = (np.abs(X-px)/9 + np.abs(Y-30)/max(s*.72,.1)) < 1; img[eye & grow(pup)] = True; img[eye & pup] = False
        img[eye & (np.hypot(X-px+7, Y-30+s*.4) < 2.6)] = True
    L = Layer(W, H)
    for n, (x0, amp, ph) in enumerate(((54,7,0),(66,5,2),(112,6,4),(125,5,1))):
        pts = [((x0+sin(q*TAU+ph+j/3)*amp*j/12)*S, (66-j*(3.1 if n != 1 else 2.2))*S) for j in range(13)]
        for j in range(12):
            r = (4.2-j*.3)*S; m = None
            img[L.mask(lambda dd: dd.ellipse([pts[j][0]-r-S, pts[j][1]-r-S, pts[j][0]+r+S, pts[j][1]+r+S], fill=255))] = False if j else False
        t = L.mask(lambda dd: [dd.ellipse([pts[j][0]-(4.2-j*.3)*S, pts[j][1]-(4.2-j*.3)*S, pts[j][0]+(4.2-j*.3)*S, pts[j][1]+(4.2-j*.3)*S], fill=255) for j in range(12)])
        img[t] = False; img[t & (thr < .28)] = True; img[t & ~shrink(t)] = True
    b = sin(q*TAU)*1.5; sc = .3 < q < .75; glow(img, 13, 26+b, 15); angler(img, 28, 34+b, .55, .9 if sc else .3, tail=sin(q*TAU*(6 if sc else 3)), fin=sin(q*TAU*4), look=(5,0) if sc else (0,0))
    return img

# ---- file formats ----
def bm(img):  # 1 = black, row by row, lowest bit first
    raw = np.packbits(~img, axis=1, bitorder='little').tobytes()
    c = heatshrink2.compress(raw, window_sz2=8, lookahead_sz2=4)
    return b'\x01\x00'+struct.pack('<H', len(c))+c if len(c)+4 < len(raw)+1 else b'\x00'+raw
bmx = lambda img: struct.pack('<II', img.shape[1], img.shape[0])+bm(img)
PACK = {}
def put(p, b): PACK['Tacklebox/'+p] = b if isinstance(b, bytes) else b.encode()
man = 'Filetype: Flipper Animation Manifest\nVersion: 1\n'
for n, s in SC.items():
    man += f"\nName: {n}\nMin butthurt: {s['mood'][0]}\nMax butthurt: {s['mood'][1]}\nMin level: {s['level'][0]}\nMax level: {s['level'][1]}\nWeight: {s['weight']}\n"
    act = len(s['order'])-s['p']; b = s['bubble']
    m = f"Filetype: Flipper Animation\nVersion: 1\n\nWidth: 128\nHeight: 64\nPassive frames: {s['p']}\nActive frames: {act}\nFrames order: {' '.join(map(str, s['order']))}\nActive cycles: {1 if act else 0}\nFrame rate: {s['fps']}\nDuration: {s['duration']}\nActive cooldown: {s['cd'] if act else 0}\n\nBubble slots: {1 if b else 0}\n"
    if b: m += f"\nSlot: 0\nX: {b[1]}\nY: {b[2]}\nText: {b[0]}\nAlignH: Left\nAlignV: Bottom\nStartFrame: {b[3]}\nEndFrame: {b[4]}\n"
    put(f'Anims/{n}/meta.txt', m)
    for i, f in enumerate(s['frames']): put(f'Anims/{n}/frame_{i}.bm', bm(f))
put('Anims/manifest.txt', man)

# ---- menu icons, 14 x 14 ----
ICON = {
'125khz_14':'..............|..##########..|.#..........#.|.#..#.......#.|.#.###..##..#.|.#..#..#..#.#.|.#.....#..#.#.|.#......##..#.|.#..........#.|.#.######...#.|.#..........#.|..##########..|..............|..............',
'BadUsb_14':'......##......|.....#..#.....|.....#..#.....|......##......|......##......|......##......|......##......|......##...#..|.#....##..##..|.##...##...#..|.#....##...#..|..#...##..#...|...#######....|.....####.....',
'GPIO_14':'...#.#..#.#...|...#.#..#.#...|..##########..|..#........#..|###.######.###|..#.#....#.#..|###.#.##.#.###|###.#.##.#.###|..#.#....#.#..|###.######.###|..#........#..|..##########..|...#.#..#.#...|...#.#..#.#...',
'Infrared_14':'......###.....|.....#####....|.....#####....|......###.....|..............|...#######....|..#.......#...|.#..#####..#..|...#.....#....|..#..###..#...|....#...#.....|......#.......|.....###......|......#.......',
'Momentum_14':'....##........|..##..##......|.#......#.....|###.....#..#..|###....######.|......#......#|.....#.##....#|.....#.##..#.#|...#.#......##|...##.#.#...#.|....######.##.|.....#......##|......######..|..............',
'NFC_14':'..........#...|.......#...#..|.....#..#...#.|......#..#..#.|.......#.#..#.|.####..#.#..#.|######.#.#..#.|#.####.#.#..#.|######.#.#..#.|.####..#.#..#.|......#..#..#.|.....#..#...#.|.......#...#..|..........#...',
'Plugins_14':'....######....|....#....#....|.############.|.#..........#.|.#..........#.|.#####..#####.|.#...####...#.|.#....##....#.|.#..........#.|.#..#.##.#..#.|.#..........#.|.############.|..............|..............',
'Settings_14':'.....####.....|.....#..#.....|......##......|.....####.....|....#.##.#....|...#..##..#...|..#...##...#..|..#..####..#..|..#...##...#..|...#..##..#...|....#.##.#....|.....####.....|......##......|......##......',
'Sub1ghz_14':'.......#......|.......##.....|......#.#.....|......#..#....|.....##..#....|.....#.#.##...|....#..#..#...|....#...#.##..|...##...#..#..|#..#..#..#.#.#|.##.##.##.##.#|..............|#.##.##.##.##.|.#..#..#..#..#',
'U2F_14':'......##......|....##..##....|..##......##..|.#..........#.|.#...####...#.|.#..#....#..#.|.#..######..#.|.#..##..##..#.|..#.##..##.#..|..#.######.#..|...#......#...|....#....#....|.....#..#.....|......##......',
'iButton_14':'.....####.....|...##....##...|..#..####..#..|.#..#....#..#.|.#.#......#.#.|#..#..##..#..#|#.#..#..#..#.#|#.#..#..#..#.#|#..#..##..#..#|.#.#......#.#.|.#..#....#..#.|..#..####..#..|...##....##...|.....####.....'}
IM = {}
for n, g in ICON.items():
    rows = g.split('|'); assert len(rows) == 14 and all(len(r) == 14 for r in rows), (n, [len(r) for r in rows])
    a = np.array([[c == '#' for c in r] for r in rows]); IM[n] = a; fr = [a, a, a]
    if n == 'Momentum_14':
        b = a.copy(); b[3:5,0:3] = False; b[4,1] = True; fr = [a, a, b, a]
    else:
        # a small bob, like floating in water
        b = np.zeros_like(a); b[:-1] = a[1:]; c = np.zeros_like(a); c[1:] = a[:-1]
        fr = [a, b, a, c] if not a[0].any() and not a[-1].any() else [a, a & ~np.roll(np.eye(14, dtype=bool), 4, 1), a & ~np.roll(np.eye(14, dtype=bool), 8, 1), a & ~np.roll(np.eye(14, dtype=bool), 12, 1)]
    for i, f in enumerate(fr): put(f'Icons/MainMenu/{n}/frame_{i:02d}.bm', bm(~f))
    put(f'Icons/MainMenu/{n}/meta', struct.pack('<IIII', 14, 14, 4, len(fr)))

# ---- pictures inside menus ----
PIC = {}
def pic(path, w, h, fn, light=True):
    img = new(light, w, h); fn(img); PIC[path] = img; put(f'Icons/{path}.bmx', bmx(img))
def waves(img, x, y, n=3, right=True, gap_=5):
    X, Y = np.meshgrid(np.arange(img.shape[1]), np.arange(img.shape[0])); d = np.hypot(X-x, Y-y); a = np.abs(Y-y) < np.abs(X-x)*.8
    side = X > x if right else X < x
    for i in range(n): img[(np.abs(d-(6+i*gap_)) < .6) & a & side] = False
def ring_ink(img, x, y, r):
    X, Y = np.meshgrid(np.arange(img.shape[1]), np.arange(img.shape[0])); img[np.abs(np.hypot(X-x, Y-y)-r) < .8] = False
def chip(img, x, y):
    img[y:y+11, x:x+11] = False; img[y+2:y+9, x+2:x+9] = True; img[y+4:y+7, x+4:x+7] = False
    for i in (1,4,7,9): img[y+i, x-3:x] = False; img[y+i, x+11:x+14] = False; img[y-3:y, x+i] = False; img[y+11:y+14, x+i] = False
def disk(img, x, y):
    img[y:y+16, x:x+16] = False; img[y+1:y+6, x+4:x+12] = True; img[y+2:y+5, x+9:x+11] = False; img[y+9:y+15, x+3:x+13] = True; img[y+11, x+5:x+11] = False; img[y+13, x+5:x+11] = False
A = lambda *a, **k: lambda img: angler(img, *a, ink=True, **k)
pic('Dolphin/DolphinDone_80x58', 80, 58, A(40,34,.98,.5,eye='happy'))
pic('Dolphin/DolphinSuccess_91x55', 91, 55, lambda i: (angler(i,56,33,.92,.6,ink=True,eye='happy',flip=False), waves(i,30,11,2,False,4)))
pic('Dolphin/DolphinSaved_92x58', 92, 58, lambda i: (angler(i,56,35,.95,.35,ink=True,eye='happy'), disk(i,1,38)))
pic('Dolphin/DolphinReadingSuccess_59x63', 59, 63, A(31,40,.78,.8,eye='happy'))
pic('Dolphin/DolphinWait_59x54', 59, 54, A(31,34,.78,0,eye='open',look=(2,-1)))
pic('Dolphin/DolphinMafia_119x62', 119, 62, lambda i: (angler(i,48,38,1.05,.05,ink=True,eye='mad'), ))
pic('Dolphin/WarningDolphin_45x42', 45, 42, A(21,27,.58,.9,eye='open',flip=True))
pic('Dolphin/WarningDolphinFlip_45x42', 45, 42, A(23,27,.58,.9,eye='open'))
pic('Settings/dolph_cry_49x54', 49, 54, lambda i: (angler(i,26,34,.64,0,ink=True,eye='shut'), [i.__setitem__((slice(y,y+3),x), False) for x, y in ((17,33),(17,39),(22,35))]))
pic('NFC/NFC_dolphin_emulation_51x64', 51, 64, lambda i: (angler(i,26,44,.68,.4,ink=True), waves(i,6,24,3,True,4)))
pic('RFID/RFIDDolphinReceive_97x61', 97, 61, lambda i: (angler(i,34,38,.88,.4,ink=True,flip=True), chip(i,80,8), waves(i,80,14,2,False,4)))
pic('RFID/RFIDDolphinSend_97x61', 97, 61, lambda i: (angler(i,34,38,.88,.7,ink=True,flip=True), chip(i,80,8), waves(i,58,18,2,True,4)))
pic('SubGhz/Scanning_123x52', 123, 52, lambda i: (angler(i,38,33,.88,.3,ink=True,flip=True), waves(i,66,13,6,True,6)))
pic('SubGhz/Fishing_123x52', 123, 52, lambda i: (angler(i,38,33,.88,.3,ink=True,flip=True), waves(i,66,13,6,True,6)))
pic('iButton/iButtonDolphinVerySuccess_92x55', 92, 55, lambda i: (angler(i,56,33,.92,.7,ink=True,eye='happy'), ring_ink(i,12,42,8), ring_ink(i,12,42,4)))
def frame(img):
    h, w = img.shape; img[0,:] = img[-1,:] = True; img[:,0] = img[:,-1] = True
    for y in (0,-1):
        for x in (0,-1): img[y,x] = False
for mood, kw in (('happy',dict(eye='happy',open_=.7)),('okay',dict(eye='open',open_=.2)),('bad',dict(eye='mad',open_=0))):
    def f(img, kw=kw): glow(img, 7, 9, 26); angler(img, 34, 32, .98, **kw); frame(img)
    pic(f'Passport/passport_{mood}_46x49', 46, 49, f, False)
def lock(img):
    q = .2; snow_n = 0; glow(img, 58, 25, 26); [weed(img, x, h, x) for x, h in ((5,16),(12,10),(118,18),(124,11))]; bed(img, 6, 1.5, 60); angler(img, 90, 42, 1, .3)
pic('Interface/Lockscreen', 128, 64, lock, False)

out = sys.argv[1] if len(sys.argv) > 1 else '.'
bio = io.BytesIO()
with tarfile.open(fileobj=bio, mode='w', format=tarfile.USTAR_FORMAT) as t:
    dirs = sorted({'/'.join(p.split('/')[:i]) for p in PACK for i in range(1, p.count('/')+1)})
    for d_ in dirs: ti = tarfile.TarInfo(d_); ti.type = tarfile.DIRTYPE; ti.mode = 0o755; t.addfile(ti)
    for p, b in PACK.items(): ti = tarfile.TarInfo(p); ti.size = len(b); t.addfile(ti, io.BytesIO(b))
gz = gzip.compress(bio.getvalue(), 9, mtime=0)
pre = {n: dict(fps=s['fps'], order=s['order'], p=s['p'], f=base64.b64encode(gzip.compress(b''.join(np.packbits(~f, axis=1, bitorder='little').tobytes() for f in s['frames']), 9, mtime=0)).decode()) for n, s in SC.items()}
os.makedirs(out, exist_ok=True)
open(f'{out}/theme.js', 'w').write('/* made by theme/build_theme.py */\nconst THEME='+json.dumps(dict(tar=base64.b64encode(gz).decode(), scenes=pre), separators=(',',':'))+';\n')
open(f'{out}/Tacklebox-theme.tar.gz', 'wb').write(gz)
print('files', len(PACK), 'tar.gz', len(gz), 'largest anim on device', max(sum(len(b) for p, b in PACK.items() if f'/{n}/' in p) for n in SC))
