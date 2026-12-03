# Draw the link-preview image (1200x630) and icons for berkeleytalks.com, matching the site header.
import math, sys
from PIL import Image, ImageDraw, ImageFont
CAL, OUT = sys.argv[1], sys.argv[2]
INTER = "/usr/share/fonts/opentype/inter/Inter-Regular.otf"
INTER_M = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
S = 3  # supersample
W, H = 1200, 630
BG, FG, MUTED, SKY = (255, 255, 255), (26, 29, 35), (93, 101, 115), (31, 75, 138)
def mix(c, a, bg=BG): return tuple(round(bg[i] + (c[i] - bg[i]) * a) for i in range(3))
GRID, BORDER = mix((16, 24, 40), 0.06), mix((16, 24, 40), 0.10)

img = Image.new("RGB", (W * S, H * S), BG)
d = ImageDraw.Draw(img)
# Grid, fading toward the bottom.
step = 36
for y in range(0, H, step):
    a = max(0.0, 1 - y / (H * 0.95))
    d.line([(0, y * S), (W * S, y * S)], fill=mix(GRID, a, BG) if a < 1 else GRID, width=S)
for x in range(0, W, step):
    for y0 in range(0, H, 6):
        a = max(0.0, 1 - y0 / (H * 0.95))
        d.line([(x * S, y0 * S), (x * S, (y0 + 6) * S)], fill=mix(GRID, a), width=S)
# Header bar.
bar = 84
d.rectangle([0, 0, W * S, bar * S], fill=BG)
d.line([(0, bar * S), (W * S, bar * S)], fill=BORDER, width=S)

def tower_lines(ox, oy, sc, w, col, sky, hands=(4, 10)):
    """Small logo tower (viewBox 24x40) at (ox,oy), scale sc (px per unit)."""
    P = lambda x, y: ((ox + x * sc) * S, (oy + y * sc) * S)
    lw = max(1, round(w * S))
    for seg in [[(12, 1), (12, 4)], [(7, 13), (12, 4), (17, 13)], [(5.5, 13), (18.5, 13)],
                [(7, 13), (7, 39)], [(17, 13), (17, 39)], [(4, 39), (20, 39)]]:
        d.line([P(*p) for p in seg], fill=col, width=lw, joint="curve")
    cx, cy, r = 12, 19.5, 4.2
    d.ellipse([P(cx - r, cy - r), P(cx + r, cy + r)], outline=col, width=lw)
    for seg in [[(10, 26), (10, 35)], [(14, 26), (14, 35)]]:
        d.line([P(*p) for p in seg], fill=mix(col, 0.45), width=lw)
    h, m = hands
    for ang, ln in [((h % 12 + m / 60) * 30, 2.2), (m * 6, 3.3)]:
        a = math.radians(ang)
        d.line([P(cx, cy), P(cx + ln * math.sin(a), cy - ln * math.cos(a))], fill=sky, width=lw)

# Logo + wordmark.
tower_lines(48, 21, 1.05, 1.6 * 1.05, FG, SKY)
fw = ImageFont.truetype(CAL, 34 * S)
d.text((84 * S, 42 * S), "Berkeley ", font=fw, fill=FG, anchor="lm")
bw = d.textlength("Berkeley ", font=fw)
d.text((84 * S + bw, 42 * S), "Talks", font=fw, fill=MUTED, anchor="lm")
fu = ImageFont.truetype(INTER_M, 22 * S)
d.text(((W - 56) * S, 42 * S), "berkeleytalks.com", font=fu, fill=MUTED, anchor="rm")

# Eyebrow pill.
fe = ImageFont.truetype(INTER_M, 21 * S)
txt = "Refreshed every morning"
tw = d.textlength(txt, font=fe) / S
x0, y0 = 72, 140
d.rounded_rectangle([x0 * S, y0 * S, (x0 + tw + 40) * S, (y0 + 42) * S], radius=21 * S, fill=BG, outline=BORDER, width=S)
d.ellipse([(x0 + 18) * S, (y0 + 17) * S, (x0 + 26) * S, (y0 + 25) * S], fill=SKY)
d.text(((x0 + 34) * S, (y0 + 21) * S), txt, font=fe, fill=MUTED, anchor="lm")
# Headline.
fh = ImageFont.truetype(CAL, 96 * S)
d.text((68 * S, 212 * S), "Every public talk", font=fh, fill=FG)
d.text((68 * S, 310 * S), "at Berkeley.", font=fh, fill=FG)
# Subtitle.
fs = ImageFont.truetype(INTER, 29 * S)
for i, line in enumerate(["Lectures, seminars and colloquia from across", "campus, on one page, refreshed every morning."]):
    d.text((72 * S, (448 + i * 40) * S), line, font=fs, fill=MUTED)

# Big drafting-style Sather Tower (viewBox 240x440), right side.
sc = 1.18
ox, oy = 1010 - 120 * sc, 92
Q = lambda x, y: ((ox + x * sc) * S, (oy + y * sc) * S)
lw = max(1, round(1.4 * S))
TC = mix(FG, 0.75)
def L(pts, col=TC, w=lw): d.line([Q(*p) for p in pts], fill=col, width=w, joint="curve")
def R(x, y, w, h, col=TC): d.rectangle([Q(x, y), Q(x + w, y + h)], outline=col, width=lw)
# dashed axes
for yy in range(0, 440, 6):
    L([(120, yy), (120, yy + 2)], mix(FG, 0.22))
for xx in range(0, 240, 6):
    L([(xx, 198), (xx + 2, 198)], mix(FG, 0.22))
L([(120, 6), (120, 24)]); R(114, 24, 12, 16)
L([(90, 108), (120, 40), (150, 108)])
L([(84, 108), (156, 108)]); L([(82, 114), (158, 114)])
L([(84, 108), (80, 98), (86, 98)]); L([(156, 108), (160, 98), (154, 98)])
R(88, 114, 64, 56)
for ax in (95, 113, 131):
    L([(ax, 164), (ax, 134)]); L([(ax + 14, 134), (ax + 14, 164)])
    d.arc([Q(ax, 127), Q(ax + 14, 141)], 180, 360, fill=TC, width=lw)
L([(82, 170), (158, 170)]); L([(84, 175), (156, 175)])
R(92, 175, 56, 245)
d.ellipse([Q(105, 183), Q(135, 213)], outline=TC, width=lw)
for xx in (108, 120, 132):
    L([(xx, 236), (xx, 296)], mix(FG, 0.42)); L([(xx, 316), (xx, 396)], mix(FG, 0.42))
L([(86, 420), (154, 420)])
L([(14, 420), (226, 420)], mix(FG, 0.5))
G = mix(FG, 0.45)
L([(204, 6), (204, 420)], G); L([(199, 6), (209, 6)], G); L([(199, 420), (209, 420)], G)
L([(30, 405), (30, 415)], G); L([(25, 410), (35, 410)], G); L([(222, 60), (222, 70)], G); L([(217, 65), (227, 65)], G)
# clock hands at 4:10 (Berkeley time)
hw = max(1, round(2.2 * S))
for ang, ln in [((4 + 10 / 60) * 30, 8), (10 * 6, 12)]:
    a = math.radians(ang)
    d.line([Q(120, 198), Q(120 + ln * math.sin(a), 198 - ln * math.cos(a))], fill=SKY, width=hw)
d.ellipse([Q(118.2, 196.2), Q(121.8, 199.8)], fill=SKY)
# rotated label
fm = ImageFont.truetype(MONO, round(10 * sc * S))
lab = Image.new("RGBA", (int(d.textlength("307 ft · Sather Tower", font=fm)) + 4, int(14 * sc * S)), (0, 0, 0, 0))
ImageDraw.Draw(lab).text((2, 0), "307 ft · Sather Tower", font=fm, fill=mix(FG, 0.55) + (255,))
lab = lab.rotate(-90, expand=True)
cxl, cyl = Q(214, 216)
img.paste(lab, (int(cxl - lab.width / 2), int(cyl - lab.height / 2)), lab)

img.resize((W, H), Image.LANCZOS).save(OUT + "/og.png", optimize=True)

# Icons: the logo tower on the site background, rounded square for apple-touch.
def icon(size, pad, rounded):
    global d
    im = Image.new("RGB", (size * S, size * S), BG)
    d = ImageDraw.Draw(im)
    sc2 = (size - 2 * pad) / 40
    ox2 = (size - 24 * sc2) / 2
    tower_lines(ox2, pad, sc2, max(1.6 * sc2, 1.2), FG, SKY)
    return im.resize((size, size), Image.LANCZOS)
icon(180, 22, True).save(OUT + "/apple-touch-icon.png", optimize=True)
icon(64, 6, False).save(OUT + "/favicon-64.png", optimize=True)
print("ok")
