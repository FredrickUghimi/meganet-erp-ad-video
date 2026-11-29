"""Supplier Statements tutorial renderer (1280x720, 30 fps, libx264 crf 18, one encoded file per scene,
joined with the concat demuxer -c copy, audio added with -c:v copy).
usage: python3 render.py <scratch> [--stills]   (--stills only writes the busiest frames as PNG)"""
import json, os, subprocess, sys, pathlib
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
W, H, FPS, GAP, LEAD = 1280, 720, 30, 0.3, 0.4
BLUE, NAVY, INK, MUTED, PALE, CARD = "#2563EB", "#0F2346", "#16223B", "#44506A", "#EAF1FF", "#FFFFFF"
ORANGE = "#F59E0B"
FD = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
def F(sz, w="Bold"): return ImageFont.truetype(FD % w, sz)
scratch = pathlib.Path(sys.argv[1]); STILLS = "--stills" in sys.argv
T = json.loads((scratch / "voice" / "timings.json").read_text())
S = HERE / "screens"

MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
def FM(sz): return ImageFont.truetype(MONO, sz)
logo = Image.open(HERE.parent / "logo-mark.png").convert("RGBA")
def rr(d, box, r, fill, outline=None, width=0): d.rounded_rectangle(box, r, fill=fill, outline=outline, width=width)
def tw(d, t, f): return d.textlength(t, font=f)
def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if tw(d, t, f) <= maxw: cur = t
        else: lines.append(cur); cur = w
    return lines + [cur]
def ctext(d, cx, y, t, f, fill): d.text((cx - tw(d, t, f) / 2, y), t, font=f, fill=fill)
def pill(d, x, y, t, f, fill, fg, padx=18, pady=8):
    w = tw(d, t, f); rr(d, (x, y, x + w + 2 * padx, y + f.size + 2 * pady), 999, fill); d.text((x + padx, y + pady - 1), t, font=f, fill=fg)
def bg(color): im = Image.new("RGB", (W, H), color); return im, ImageDraw.Draw(im)
def paste_crop(im, src, box, x, y, width, outline=None):
    c = src.crop(box); h = round(c.height * width / c.width); c = c.resize((width, h), Image.LANCZOS)
    im.paste(c, (x, y)); d = ImageDraw.Draw(im); rr(d, (x, y, x + width, y + h), 6, None, "#BFD0F2", 2); return (x, y, width, h)
def demo_chip(d): pill(d, 1110, 582, "Demo data", F(20, "SemiBold"), "#FFF4D6", "#7A4B00", 12, 4)

def caption(im, text):
    d = ImageDraw.Draw(im); f = F(40, "Bold")
    while tw(d, text, f) > 1120: f = F(f.size - 2, "Bold")
    w = tw(d, text, f) + 64; x = (W - w) / 2; y0 = 626
    rr(d, (x, y0, x + w, y0 + 70), 18, "#FFFFFF", "#9FB6E3", 3); d.text((x + 32, y0 + 10), text, font=f, fill=INK)



import re
BOX = json.loads((S / "boxes.json").read_text())
NAMES = ["suppliers_list", "supplier_page", "statement_full", "statement_period", "dashboard"]
IMG = {n: Image.open(S / f"{n}.png").convert("RGB") for n in NAMES}
GREEN, GREENBG, RED, REDBG = "#14783C", "#E3F6EA", "#B42328", "#FDECEC"
def B(k): b = BOX[k]; return b["x"], b["y"], b["w"], b["h"]
def put(im, img, x, y, width, border="#BFD0F2"):
    """paste a PIL crop scaled to width at (x,y); returns scale"""
    sc = width / img.width; h = round(img.height * sc)
    im.paste(img.resize((width, h), Image.LANCZOS), (x, y)); rr(ImageDraw.Draw(im), (x, y, x + width, y + h), 0, None, border, 2); return sc, h
def stitched(name, x0, x1, segs):
    """real pixels of one screenshot: the horizontal band x0..x1 of several vertical segments (y0,y1) stacked with no gap.
    Returns (image, ymap) where ymap(y) is the y of source row y inside the stitched image."""
    src = IMG[name]; parts, off = [], []; tot = 0
    for y0, y1 in segs: parts.append(src.crop((x0, int(y0), x1, int(y1)))); off.append((y0, y1, tot)); tot += int(y1) - int(y0)
    out = Image.new("RGB", (x1 - x0, tot), "#FFFFFF"); t = 0
    for p in parts: out.paste(p, (0, t)); t += p.height
    def ymap(y):
        for y0, y1, o in off:
            if y0 - 1 <= y <= y1 + 1: return o + (y - y0)
        raise ValueError(y)
    return out, ymap
def hbox(d, ox, oy, sc, x, y, w, h, col=ORANGE, pad=5, width=5):
    d.rounded_rectangle((ox + x * sc - pad, oy + y * sc - pad, ox + (x + w) * sc + pad, oy + (y + h) * sc + pad), 8, outline=col, width=width)
def pl(d, y, t, kind="info", x=40):
    f = F(26, "SemiBold"); fill, fg = {"info": ("#E3ECFF", NAVY), "warn": ("#FFF4D6", "#7A4B00"), "good": (GREENBG, GREEN), "bad": (REDBG, RED)}[kind]; pill(d, x, y, t, f, fill, fg, 16, 4)
def ctr_pill(d, y, t, kind="info"):
    f = F(26, "SemiBold"); w = tw(d, t, f) + 32; pl(d, y, t, kind, x=int((W - w) / 2))

HDR_Y = BOX["st_grid"]["y"] + 2            # header text row of the statement grid (88 px high)
ROWS = [("row_p1", "Bought", ORANGE, "#FFF4D6", "#7A4B00"), ("row_pay1", "Paid", GREEN, GREENBG, GREEN), ("row_p2", "Bought", ORANGE, "#FFF4D6", "#7A4B00"),
        ("row_ret", "Returned", RED, REDBG, RED), ("row_pay2", "Paid", GREEN, GREENBG, GREEN)]
LX0, LX1 = 578, 2162       # Date, Reference, Description
RX0, RX1 = 2162, 3352      # Debit, Credit, Running balance
def full_segs(): return [(HDR_Y, HDR_Y + 88), (BOX["row_open"]["y"], BOX["row_close"]["y"] + BOX["row_close"]["h"])]

def title_scene(k):
    im, d = bg(NAVY); lg = logo.resize((102, 120), Image.LANCZOS); im.paste(lg, (W // 2 - 51, 100), lg)
    ctext(d, W // 2, 245, "Supplier Statements", F(66, "ExtraBold"), "#FFFFFF")
    ctext(d, W // 2, 345, "in Mega-Net ERP Cloud", F(46, "SemiBold"), "#9EC1FF")
    ctext(d, W // 2, 425, "See exactly what you owe each supplier.", F(32, "Medium"), "#C9D6F0")
    pill(d, W // 2 - 105, 515, "Quick tutorial", F(32, "Bold"), BLUE, "#FFFFFF", 26, 8); return im
def problem_scene(k):
    im, d = bg(PALE); ctext(d, W // 2, 40, "Sound familiar?", F(56, "ExtraBold"), NAVY)
    rr(d, (90, 150, 590, 520), 18, REDBG, "#E58A8A", 3); ctext(d, 340, 175, "Your supplier", F(36, "ExtraBold"), RED)
    ctext(d, 340, 260, "\"You owe me more.\"", F(40, "SemiBold"), INK)
    if k == 0: ctext(d, 340, 400, "Is that right?", F(32, "Bold"), RED)
    rr(d, (690, 150, 1190, 520), 18, "#E7F0FF", "#C9DCF6", 3); ctext(d, 940, 175, "You", F(36, "ExtraBold"), INK)
    ctext(d, 940, 260, "\"That does not look right.\"" if k == 1 else "\"I am not sure...\"", F(34, "SemiBold"), INK)
    if k == 1: ctext(d, 940, 400, "Nobody can prove it.", F(32, "Bold"), RED)
    return im
def supplier_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        x, y, w, h = B("balance_card"); crop = IMG["supplier_page"].crop((576, 230, 1900, 580)); sc, hh = put(im, crop, 140, 90, 1000)
        d = ImageDraw.Draw(im); hbox(d, 140, 90, sc, x - 576, y - 230, 1324, h, ORANGE, 4)
        pl(d, 90 + hh + 12, "Balance Owed: what you owe this supplier today", "info", 140)
    else:
        lx, ly, lw, lh = B("statement_link"); crop = IMG["supplier_page"].crop((2700, int(ly) - 40, 3352, int(ly) + 100)); sc, hh = put(im, crop, 290, 150, 700)
        d = ImageDraw.Draw(im); hbox(d, 290, 150, sc, lx - 2700, 40, lw, lh, ORANGE, 8)
        pl(d, 150 + hh + 14, "On the supplier page: the Statement link", "info", 290)
    return im
def statement_left(k):
    im, d = bg("#F4F7FD"); comp, ym = stitched("statement_full", LX0, LX1, full_segs()); sc, hh = put(im, comp, 40, 12, 1200)
    d = ImageDraw.Draw(im)
    if k == 0:
        y0 = BOX["row_p1"]["y"]; y1 = BOX["row_pay2"]["y"] + 78; hbox(d, 40, 12, sc, 4, ym(y0) - 2, LX1 - LX0 - 8, y1 - y0 + 4, ORANGE, 2)
        pl(d, 12 + hh + 12, "Five lines, oldest first", "info")
    else:
        for key, label, col, *_ in ROWS: hbox(d, 40, 12, sc, 4, ym(BOX[key]["y"]) + 3, LX1 - LX0 - 8, 74, col, 0, 4)
        x = 40
        for label, col, bgc, fg in (("Bought", ORANGE, "#FFF4D6", "#7A4B00"), ("Paid", GREEN, GREENBG, GREEN), ("Returned", RED, REDBG, RED)):
            f = F(26, "SemiBold"); pill(d, x, 12 + hh + 12, label, f, bgc, fg, 16, 4); x += tw(d, label, f) + 52
    return im
def statement_right(k):
    im, d = bg("#F4F7FD"); comp, ym = stitched("statement_full", RX0, RX1, full_segs()); width = 900; ox = 330
    sc, hh = put(im, comp, ox, 12, width); d = ImageDraw.Draw(im)
    for key, label, col, bgc, fg in ROWS:
        yy = 12 + ym(BOX[key]["y"]) * sc; f = F(24, "SemiBold"); pill(d, 40, int(yy + 78 * sc / 2 - 20), label, f, bgc, fg, 14, 3)
    for key, label in (("row_open", "Opening balance"), ("row_close", "Closing balance")):
        yy = 12 + ym(BOX[key]["y"]) * sc; pill(d, 40, int(yy + 78 * sc / 2 - 20), label, F(24, "SemiBold"), "#E3ECFF", NAVY, 14, 3)
    if k == 0:
        b = BOX["col_bal"]; hbox(d, ox, 12, sc, RX1 - RX0 - 396 + 6, 0, 392, hh / sc - 4, ORANGE, 2)
        pl(d, 12 + hh + 12, "Running balance: owed goes up with a purchase, down with a payment or return", "info", 40)
    else:
        r = BOX["row_close"]; hbox(d, ox, 12, sc, 4, ym(r["y"]) - 1, RX1 - RX0 - 8, 80, ORANGE, 2)
        pl(d, 12 + hh + 12, "Closing balance: 330.00", "good", 40)
    return im
def tie_scene(k):
    im, d = bg("#F4F7FD")
    st = IMG["statement_full"]; r = BOX["row_close"]; ry = int(r["y"]) - 4; rh = int(r["h"]) + 8
    a = Image.new("RGB", (422 + 252, rh), "#FFFFFF"); a.paste(st.crop((578, ry, 1000, ry + rh)), (0, 0)); a.paste(st.crop((3100, ry, 3352, ry + rh)), (422, 0))
    sc, hh = put(im, a, 40, 40, 660); d = ImageDraw.Draw(im); pl(d, 40 + hh + 10, "Statement: closing balance", "info")
    sc2, h2 = put(im, IMG["supplier_page"].crop((576, 376, 1100, 567)), 40, 220, 660)
    d = ImageDraw.Draw(im); pl(d, 220 + h2 + 10, "Supplier page: Balance Owed", "info")
    dx, dy, dw, dh = B("dash_owe"); sc3, h3 = put(im, IMG["dashboard"].crop((int(dx) - 8, int(dy) - 8, int(dx + dw) + 8, int(dy + dh) + 8)), 790, 90, 440)
    d = ImageDraw.Draw(im); pl(d, 90 + h3 + 10, "Dashboard: Money You Owe", "info", 790)
    ctr_pill(d, 520, "All three: 330.00", "good")
    return im
def period_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        crop = IMG["statement_period"].crop((576, 370, 1700, 890)); sc, hh = put(im, crop, 140, 12, 1000)
        d = ImageDraw.Draw(im); pl(d, 12 + hh + 12, "Today, This week, This month, This financial year, Custom range...", "info", 40)
    elif k == 1:
        segs = [(BOX["c_grid"]["y"] + 2, BOX["c_grid"]["y"] + 90), (BOX["c_open"]["y"], BOX["c_pay2"]["y"] + 78), (BOX["c_close"]["y"], BOX["c_close"]["y"] + 78)]
        comp, ym = stitched("statement_period", RX0, RX1, segs); sc, hh = put(im, comp, 330, 40, 900); d = ImageDraw.Draw(im)
        for key, label, bgc, fg in (("c_open", "Opening balance", "#E3ECFF", NAVY), ("c_ret", "Returned", REDBG, RED), ("c_pay2", "Paid", GREENBG, GREEN), ("c_close", "Closing balance", "#E3ECFF", NAVY)):
            yy = 40 + ym(BOX[key]["y"]) * sc; pill(d, 20, int(yy + 78 * sc / 2 - 20), label, F(22, "SemiBold"), bgc, fg, 12, 3)
        hbox(d, 330, 40, sc, 4, ym(BOX["c_open"]["y"]) - 1, RX1 - RX0 - 8, 80, ORANGE, 2)
        pl(d, 40 + hh + 14, "Period 15 Nov to 29 Nov: 840.00 owed before it, carried in", "warn", 40)
    elif k == 2:
        comp, ym = stitched("statement_full", LX0, LX1, full_segs()); sc, hh = put(im, comp, 40, 12, 1200)
        ctr_pill(ImageDraw.Draw(im), 12 + hh + 14, "Read the lines out, or take a screenshot", "info")
    else:
        d.rounded_rectangle((220, 70, 1060, 540), 24, fill="#FFFFFF", outline="#C9DCF6", width=3); ctext(d, W // 2, 95, "Who can open a statement", F(40, "ExtraBold"), NAVY)
        for i, (t, ok_) in enumerate((("Owner", True), ("Admin", True), ("Accountant", True))):
            y = 190 + i * 70; rr(d, (300, y, 980, y + 56), 14, GREENBG, "#9FD7B4", 2); d.text((330, y + 8), "\u2713", font=FM(30), fill=GREEN); d.text((390, y + 9), t, font=F(30, "SemiBold"), fill=INK)
        ctext(d, W // 2, 420, "Other default roles (such as Staff or Purchasing Staff)", F(26, "Medium"), MUTED); ctext(d, W // 2, 456, "cannot open it, unless the owner changes their access", F(26, "Medium"), MUTED)
    return im
def close_scene(k):
    im, d = bg(NAVY); ctext(d, W // 2, 28, "What you get", F(52, "ExtraBold"), "#FFFFFF")
    items = ["A statement for each supplier", "Every purchase, payment and return, in date order", "A running balance and a closing balance", "Closing balance = Balance Owed (to date)", "Choose the period you need"]
    for i, t in enumerate(items):
        y = 120 + i * 62; rr(d, (150, y, 1130, y + 50), 14, "#16315F", "#2F4F86", 2); d.text((176, y + 7), "\u2713", font=FM(28), fill="#7FE3A6"); d.text((226, y + 8), t, font=F(27, "SemiBold"), fill="#FFFFFF")
    rr(d, (W // 2 - 400, 450, W // 2 + 400, 550), 28, BLUE); ctext(d, W // 2, 471, "meganetsoftware.com.ng", F(54, "ExtraBold"), "#FFFFFF"); return im
def statement_scene(k): return statement_left(k)
def runbal_scene(k): return statement_right(k) if k < 2 else tie_scene(k)
BUILD = [title_scene, problem_scene, supplier_scene, statement_scene, runbal_scene, period_scene, close_scene]

def state_frames(si):
    sents = T[si]["sentences"]; starts, t = [], LEAD
    for s in sents: starts.append(t); t += s["dur"] + GAP
    return starts, sents, t - GAP
def base_for(si, k, text):
    im = BUILD[si](k)
    if 2 <= si <= 5: demo_chip(ImageDraw.Draw(im))
    caption(im, text); return im

if STILLS:
    out = scratch / "stills"; out.mkdir(exist_ok=True)
    for si in range(7):
        _, sents, _ = state_frames(si)
        for k, s in enumerate(sents): base_for(si, k, s["caption"]).save(out / f"scene{si}_s{k}.png")
    print("stills in", out); sys.exit()

segdir = scratch / "segs"; segdir.mkdir(exist_ok=True); scene_lens = []
for si in range(7):
    starts, sents, narr_end = state_frames(si); length = max(T[si]["planned"], narr_end + 1.0)
    scene_lens.append(length); n = round(length * FPS); cache = {}
    final = segdir / f"scene{si}.mp4"; tmp = segdir / f"scene{si}.tmp.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), "-an", str(tmp)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(n):
        t = fi / FPS; k = max([i for i, s0 in enumerate(starts) if t >= s0 - 0.05] or [0])
        if k not in cache: cache[k] = base_for(si, k, sents[k]["caption"])
        im = cache[k]
        if t < 0.3: im = Image.blend(Image.new("RGB", (W, H), NAVY), im, t / 0.3)
        p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, final)
    else: sys.exit(f"ffmpeg failed on scene {si}")
    print("scene", si, "%.2fs" % length)

(segdir / "list.txt").write_text("".join(f"file '{segdir / f'scene{i}.mp4'}'\n" for i in range(7)))
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(segdir / "list.txt"), "-c", "copy", str(scratch / "silent.tmp.mp4")]); os.replace(scratch / "silent.tmp.mp4", scratch / "silent.mp4")
# audio: each scene = its sentences placed at their start times, padded to scene length
parts = []
for si in range(7):
    starts, sents, _ = state_frames(si); ins, fl = [], []
    for k in range(len(sents)):
        ins += ["-i", str(scratch / "voice" / f"s{si}_{k}.mp3")]; fl.append(f"[{k}:a]adelay={int(starts[k]*1000)}:all=1[a{k}]")
    mix = "".join(f"[a{k}]" for k in range(len(sents))) + f"amix=inputs={len(sents)}:normalize=0,apad=whole_dur={scene_lens[si]}[o]" if len(sents) > 1 else f"[a0]apad=whole_dur={scene_lens[si]}[o]"
    wav = scratch / f"aud{si}.wav"
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(fl + [mix]), "-map", "[o]", "-ar", "48000", "-ac", "1", str(wav)]); parts.append(wav)
(scratch / "alist.txt").write_text("".join(f"file '{w}'\n" for w in parts))
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(scratch / "alist.txt"), "-c:a", "aac", "-b:a", "128k", str(scratch / "audio.tmp.m4a")]); os.replace(scratch / "audio.tmp.m4a", scratch / "audio.m4a")
outp = HERE / "supplier_statements_tutorial_voiced.mp4"; tmpo = HERE / "out.tmp.mp4"
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", str(scratch / "silent.mp4"), "-i", str(scratch / "audio.m4a"), "-c:v", "copy", "-c:a", "copy", "-shortest", str(tmpo)]); os.replace(tmpo, outp)
print("done", outp)
t0 = 0.0; ch = []
for si, L in enumerate(scene_lens): ch.append((t0, L)); t0 += L
(scratch / "chapters.json").write_text(json.dumps([{"scene": i, "start": round(a, 2), "length": round(l, 2)} for i, (a, l) in enumerate(ch)], indent=1)); print("total %.2fs" % t0)
