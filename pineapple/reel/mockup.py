"""
Presentation mock-up, step 2: the take from presentation.cjs, inside a browser window on a dark studio backdrop. The
camera eases in on the cursor while the presenter is working on something and back out after, the window settles in
at the start and the picture fades at the end. No text besides the address bar.

    python3 mockup.py <take dir> <out.mp4> [--vertical] [--skip N] [--plain]
    # 1920×1080, or 1080×1920; --skip drops the take's first N frames; --plain drops the window and backdrop: the site
    # fills the frame (full width on black when vertical)
"""
import json, math, os, subprocess, sys
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, OUT = sys.argv[1], sys.argv[2]
VERT, PLAIN = '--vertical' in sys.argv, '--plain' in sys.argv
OW, OH = (1080, 1920) if VERT else (1920, 1080)
TAKE = json.load(open(f'{SRC}/take.json'))
SKIP = int(sys.argv[sys.argv.index('--skip') + 1]) if '--skip' in sys.argv else 0
TAKE['frames'] = TAKE['frames'][SKIP:]
SW, SH = TAKE['width'], TAKE['height']                     # the site, as recorded
S = OW / SW if PLAIN else (1000 if VERT else 1500) / SW   # site scale inside the window (or the frame)
BAR = 0 if PLAIN else round(SW * S * 0.027)                 # title bar height
R = 0 if PLAIN else round(BAR * 0.36)                       # corner radius
WW, WH = round(SW * S), round(SH * S) + BAR                 # window size
X0, Y0 = (OW - WW) // 2, (OH - WH) // 2 - (40 if VERT and not PLAIN else 0)
ZOOM = 1.7 if VERT else 1.45                                # how close the camera goes on a focus moment
PAD = 0 if PLAIN else 0.12                                 # backdrop margin, so the intro can start pulled back
TMP = SRC.rstrip('/') + ('-mock' if not PLAIN else '-plain') + ('-v' if VERT else '')
FONT = '/usr/share/fonts/opentype/inter/Inter-Medium.otf'
ease = lambda t: 1 - (1 - max(0.0, min(1.0, t))) ** 3


def backdrop():
    """Studio black with a warm pool of light behind the window and the window's shadow, larger than the frame."""
    if PLAIN: return Image.new('RGB', (OW, OH), (5, 5, 5)), (0, 0)
    bw, bh = round(OW * (1 + 2 * PAD)), round(OH * (1 + 2 * PAD)); ox, oy = round(OW * PAD), round(OH * PAD)
    im = Image.new('RGB', (bw, bh), (5, 5, 5))
    glow = Image.new('L', (bw, bh), 0); d = ImageDraw.Draw(glow)
    cx, cy = ox + OW / 2, oy + Y0 + WH * 0.62
    d.ellipse((cx - WW * 0.75, cy - WH * 0.55, cx + WW * 0.75, cy + WH * 0.55), fill=90)
    im.paste((58, 40, 12), (0, 0), glow.filter(ImageFilter.GaussianBlur(WW * 0.22)))
    cool = Image.new('L', (bw, bh), 0)
    ImageDraw.Draw(cool).ellipse((ox - OW * 0.2, oy - OH * 0.25, ox + OW * 0.45, oy + OH * 0.35), fill=40)
    im.paste((18, 24, 20), (0, 0), cool.filter(ImageFilter.GaussianBlur(OW * 0.12)))
    sh = Image.new('L', (bw, bh), 0)
    ImageDraw.Draw(sh).rounded_rectangle((ox + X0 + 10, oy + Y0 + 34, ox + X0 + WW - 10, oy + Y0 + WH + 46), R * 2, fill=235)
    im.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(46)))
    return im, (ox, oy)


def chrome(k):
    """The window at scale k: title bar with traffic lights and the address, a hairline border, a hole for the site."""
    w, h, bar, r = round(WW * k), round(WH * k), round(BAR * k), max(2, round(R * k))
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), r, fill=(18, 18, 17, 255))
    d.rectangle((0, bar, w, h), fill=(0, 0, 0, 0))
    for i, c in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):
        cx, cy, rr = bar * 0.62 + i * bar * 0.5, bar / 2, bar * 0.15
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=c + (255,))
    pw, ph = w * 0.3, bar * 0.62; px, py = (w - pw) / 2, (bar - ph) / 2
    d.rounded_rectangle((px, py, px + pw, py + ph), ph / 2, fill=(9, 9, 9, 255), outline=(255, 255, 255, 14))
    f = ImageFont.truetype(FONT, max(8, round(bar * 0.36))); text = 'pineappleconcept.com'
    tw = d.textlength(text, font=f); lx = px + (pw - tw) / 2 - bar * 0.16
    ls = bar * 0.1; ly = bar / 2                                                 # a small padlock
    d.rounded_rectangle((lx - ls * 1.6, ly - ls * 0.2, lx, ly + ls * 1.3), max(1, ls * 0.25), fill=(150, 150, 140, 255))
    d.arc((lx - ls * 1.45, ly - ls * 1.4, lx - ls * 0.15, ly + ls * 0.2), 180, 360, fill=(150, 150, 140, 255), width=max(1, round(ls * 0.3)))
    d.text((lx + bar * 0.2, bar / 2), text, font=f, fill=(206, 206, 196, 255), anchor='lm')
    d.rounded_rectangle((0, 0, w - 1, h - 1), r, outline=(255, 255, 255, 20), width=1)
    d.line((0, bar, w, bar), fill=(255, 255, 255, 10))
    return im


def site_mask(w, h, r):
    m = Image.new('L', (w, h), 0); d = ImageDraw.Draw(m)
    d.rounded_rectangle((0, -r * 2, w - 1, h - 1), r, fill=255)
    return m


def camera_path():
    """Zoom and centre per frame: in towards the cursor while `focus` is on, out to the whole window after. The
    window settles in from slightly pulled back over the first second."""
    z, fx, fy, out = 1.0, OW / 2, OH / 2, []
    n = len(TAKE['frames'])
    for i, f in enumerate(TAKE['frames']):
        cx, cy = X0 + f['x'] * S, Y0 + BAR + f['y'] * S
        zt, tx, ty = (ZOOM, cx, cy) if f['focus'] else (1.0, OW / 2, OH / 2)
        z += (zt - z) * 0.09; fx += (tx - fx) * 0.12; fy += (ty - fy) * 0.12
        intro = ease(i / 30)
        zz = z if PLAIN else z * (0.9 + 0.1 * intro)
        # never show past the backdrop
        hw, hh = OW / (2 * zz), OH / (2 * zz)
        mx, my = OW * PAD, OH * PAD
        cxx = min(max(fx, hw - mx), OW + mx - hw); cyy = min(max(fy, hh - my), OH + my - hh)
        fade = min(intro, ease((n - 1 - i) / 18))
        out.append((i, zz, cxx, cyy, fade))
    return out


BACK, (BOX, BOY) = None, (0, 0)
CHROME1 = None


def init():
    global BACK, BOX, BOY, CHROME1
    BACK, (BOX, BOY) = backdrop()
    CHROME1 = None if PLAIN else chrome(1.0)


def render(job):
    i, z, cx, cy, fade = job
    ox, oy = cx - OW / (2 * z), cy - OH / (2 * z)            # top-left of the view, in frame coordinates
    view = BACK.crop((round(BOX + ox), round(BOY + oy), round(BOX + ox + OW / z), round(BOY + oy + OH / z))).resize((OW, OH), Image.BILINEAR)
    wx, wy = round((X0 - ox) * z), round((Y0 - oy) * z)
    if not PLAIN:
        win = CHROME1 if abs(z - 1) < 0.004 else chrome(z)
        view.paste(win, (wx, wy), win)
    sw, sh = round(SW * S * z), round(SH * S * z); bar = round(BAR * z)
    site = Image.open(f"{SRC}/{i + 1 + SKIP:05d}.jpg").convert('RGB').resize((sw, sh), Image.LANCZOS)
    if PLAIN: view.paste(site, (wx, wy))
    else: view.paste(site, (wx, wy + bar), site_mask(sw, sh, max(2, round(R * z))))
    if fade < 1: view = Image.blend(Image.new('RGB', (OW, OH), (5, 5, 5)), view, fade)
    p = f'{TMP}/{i + 1:05d}.jpg'; view.save(p, quality=95); return p


if __name__ == '__main__':
    os.makedirs(TMP, exist_ok=True)
    jobs = camera_path()
    with Pool(os.cpu_count(), initializer=init) as pool:
        pool.map(render, jobs, chunksize=6)
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-framerate', str(TAKE['fps']), '-i', f'{TMP}/%05d.jpg',
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', OUT], check=True)
    print('mockup', OUT, f'{OW}x{OH}', round(len(jobs) / TAKE['fps'], 1), 's')
