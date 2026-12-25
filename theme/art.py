# Draws the Tacklebox anglerfish in 1-bit pixels. Light parts are lit pixels (screen color), dark parts are black.
import math, random
import numpy as np
from PIL import Image, ImageDraw
S = 8
BAYER = np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]]) / 16 + 1/32

def spline(p, closed=True, n=10):
    out = []; m = len(p)
    for i in range(m if closed else m-1):
        a,b,c,d = [p[(i+k) % m] if closed else p[min(max(i+k,0),m-1)] for k in (-1,0,1,2)]
        for j in range(n):
            t = j/n
            out.append(tuple(.5*((2*b[q])+(-a[q]+c[q])*t+(2*a[q]-5*b[q]+4*c[q]-d[q])*t*t+(-a[q]+3*b[q]-3*c[q]+d[q])*t**3) for q in (0,1)))
    if not closed: out.append(p[-1])
    return out

class Layer:
    def __init__(s, w, h): s.w, s.h = w, h
    def mask(s, fn):
        im = Image.new('L', (s.w*S, s.h*S), 0); fn(ImageDraw.Draw(im))
        return np.asarray(im.resize((s.w, s.h), Image.BOX)) > 127

def grow(m):
    r = m.copy(); r[1:] |= m[:-1]; r[:-1] |= m[1:]; r[:,1:] |= m[:,:-1]; r[:,:-1] |= m[:,1:]; return r
def shrink(m): return ~grow(~m)

def angler(img, cx, cy, k=1.0, open_=.3, tail=0., fin=0., lure=(0,0), lit=1., eye='open', flip=False, ink=False, look=(0,0), tilt=0., shade=True):
    """img: bool array, True = light. ink=True draws dark lines on a light page (menus); otherwise a lit fish in dark water."""
    h, w = img.shape; L = Layer(w, h); ca, sa = math.cos(tilt), math.sin(tilt)
    def T(p):
        out = []
        for x, y in p:
            x, y = x*ca-y*sa, x*sa+y*ca
            out.append((((-x if flip else x)*k+cx)*S, (y*k+cy)*S))
        return out
    poly = lambda p, sm=True: L.mask(lambda d: d.polygon(T(spline(p) if sm else p), fill=255))
    j = open_*9
    body = poly([(-23,-3),(-22,-10),(-15,-17),(-4,-20),(8,-16),(17,-9),(24,-3),(24,3),(16,11),(6,17),(-6,20),(-17,18+j*.3),(-26,12+j*.7),(-31,4+j),(-29,1+j),(-20,3+j*.5),(-9,1),(-15,-1)])
    tl = poly([(22,-2),(30,-6+tail*3),(39,-13+tail*6),(36,-3+tail*6),(34,1+tail*6),(37,6+tail*6),(39,14+tail*6),(30,7+tail*3),(22,3)])
    dors = poly([(-1,-18),(4,-26+fin),(8,-20),(12,-24+fin),(14,-16),(18,-17+fin),(17,-8),(6,-14)], False)
    pect = poly([(2,2),(9,-1+fin),(16,3+fin*2),(13,6+fin),(15,10+fin*2),(8,10+fin),(2,7)])
    mouth = poly([(-22,-3),(-15,-1),(-7,1),(-16,4+j*.5),(-28,2+j)])
    up = [[(x,y),(x+2.6,y+.4),(x+1.2,y+4+ln)] for x,y,ln in ((-22,-2.6,1),(-18.4,-1.6,2.4),(-14.6,-.6,.8))]
    lo = [[(x,y+j*f),(x+3,y+.6+j*(f-.12)),(x+.8,y-5-ln+j*f)] for x,y,ln,f in ((-29.5,3.5,2.2,1),(-25.4,4.2,.6,.85),(-21.2,4.4,1.8,.65),(-17,4,.2,.45))]
    teeth = np.zeros_like(img)
    for t in up+lo: teeth |= poly(t, False)
    stalk = spline([(-6,-19),(-9,-27),(-18+lure[0]*.5,-31+lure[1]*.5),(-28+lure[0],-26+lure[1])], False)
    st = L.mask(lambda d: d.line(T(stalk), fill=255, width=int(1.5*S)))
    lx, ly = [q/S for q in T([(-29+lure[0],-23+lure[1])])[0]]
    X, Y = np.meshgrid(np.arange(w)+.5, np.arange(h)+.5)
    d = np.hypot(X-lx, Y-ly); bulb = d < 3.1*max(k,.8)
    ex, ey = [q/S for q in T([(-9,-9)])[0]]; r = 5.2*k; de = np.hypot(X-ex, Y-ey)
    thr = np.tile(BAYER, (h//4+1, w//4+1))[:h,:w]
    whole = body | tl | dors | pect; rim = whole & ~shrink(whole)
    fold = (pect & ~shrink(pect)) | (tl & grow(body) & ~body) | (dors & grow(body) & ~body)
    if ink:
        img[grow(whole|st|bulb)] = True; img[whole] = True
        if shade:
            v = ((X-cx)/(k*(-1 if flip else 1))+(Y-cy)/k*1.2)/42
            img[body & (thr < np.clip(v-.12,0,.7))] = False
            img[(tl|dors) & (thr < .3)] = False
        img[rim | fold | st] = False; img[mouth] = False; img[teeth & grow(mouth)] = True
        img[teeth & ~mouth & ~shrink(teeth)] = False
        img[bulb] = True; img[grow(bulb) & ~bulb] = False
    else:
        img[grow(grow(whole))] = False
        v = np.clip(1.15-d/(44*max(k,.6)), .05, .82)*lit + .05
        img[whole & (thr < v)] = True
        img[rim | fold] = True; img[mouth] = False; img[grow(mouth) & body & ~mouth] = True; img[teeth] = True
        img[grow(st)&~whole] = False; img[st] = True
        if lit > .05: img[grow(bulb)] = False; img[bulb] = True
        else: img[bulb] = False; img[grow(bulb)&~bulb] = True
    ring = de < r+1
    if eye == 'open' or eye == 'mad' or eye == 'happy':
        img[ring] = False; img[de < r] = True
        px, py = ex+look[0]*k-(-1 if flip else 1)*1.2*k, ey+look[1]*k+.4
        img[np.hypot(X-px, Y-py) < 2.5*k] = False
        img[np.hypot(X-px+1*k, Y-py+1*k) < .95] = True
        if eye == 'mad':
            lid = L.mask(lambda q: q.polygon(T([(-17,-17),(-2,-17),(-2,-13),(-17,-7.4)]), fill=255)) & ring
            img[lid] = ink; img[L.mask(lambda q: q.line(T([(-17,-7.6),(-2,-13)]), fill=255, width=int(2*S)))] = not (not ink) if False else (False if ink else True)
        if eye == 'happy':
            img[L.mask(lambda q: q.line(T(spline([(-16,-14),(-9,-17.5),(-2,-14)], False)), fill=255, width=int(1.4*S)))] = not ink
    else:  # closed
        img[ring & body] = ink
        img[L.mask(lambda q: q.line(T(spline([(-14.5,-9),(-9,-5.6),(-3.5,-9)], False)), fill=255, width=int(1.7*S)))] = not ink
    return lx, ly

def glow(img, x, y, r, a=1.):
    h, w = img.shape; X, Y = np.meshgrid(np.arange(w)+.5, np.arange(h)+.5)
    thr = np.tile(BAYER, (h//4+1, w//4+1))[:h,:w]
    v = np.clip(1-np.hypot(X-x, (Y-y)*1.05)/r, 0, 1)**1.7*a*.55
    img[thr < v] = True

def text(img, s, x, y, light=True):
    F = {'Z':'1111 0010 0100 1111','z':'111 010 111','!':'1 1 1 0 1','?':'111 001 011 000 010'}
    for ch in s:
        rows = F[ch].split()
        for j, r in enumerate(rows):
            for i, c in enumerate(r):
                if c == '1' and 0 <= y+j < img.shape[0] and 0 <= x+i < img.shape[1]: img[y+j, x+i] = light
        x += len(rows[0])+1
