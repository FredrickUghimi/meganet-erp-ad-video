"""Purchases tutorial renderer (1280x720, 30 fps, libx264 crf 18, one encoded file per scene,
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
NAMES = ["supplier_form", "suppliers_after", "purchase_form", "products_after_purchase", "report_after", "dashboard_after_purchase", "payment_form",
         "payments_list", "dashboard_after_payment", "payables", "purchases_list", "return_form", "returns_list", "dashboard_after_return", "report_after_return"]
IMG = {n: Image.open(S / f"{n}.png").convert("RGB") for n in NAMES}
GREEN, GREENBG, RED, REDBG = "#14783C", "#E3F6EA", "#B42328", "#FDECEC"
def place(im, name, crop, x, y, width):
    """paste a crop of a real screenshot at (x,y) scaled to width; returns the mapping used by hl()"""
    src = IMG[name].crop(crop); sc = width / src.width; h = round(src.height * sc)
    im.paste(src.resize((width, h), Image.LANCZOS), (x, y)); d = ImageDraw.Draw(im); rr(d, (x, y, x + width, y + h), 0, None, "#BFD0F2", 2)
    return (crop[0], crop[1], sc, x, y, h)
def hlr(d, m, x, y, w, h, pad=8, col=ORANGE):
    x0, y0, sc, ox, oy = m[:5]
    d.rounded_rectangle((ox + (x - x0) * sc - pad, oy + (y - y0) * sc - pad, ox + (x + w - x0) * sc + pad, oy + (y + h - y0) * sc + pad), 8, outline=col, width=5)
def hl(d, m, k, pad=8, name=None): b = BOX[k]; hlr(d, m, b["x"], b["y"], b["w"], b["h"], pad)
X0, X1 = 528, 2330
def pl(d, y, t, kind="info", x=40):
    f = F(24, "SemiBold"); fill, fg = {"info": ("#E3ECFF", NAVY), "warn": ("#FFF4D6", "#7A4B00"), "good": (GREENBG, GREEN)}[kind]; pill(d, x, y, t, f, fill, fg, 16, 4)
def cardsrow(name, ox=40):  # dashboard cards crop
    return (X0, 330, X1, 950)

def title_scene(k):
    im, d = bg(NAVY); lg = logo.resize((102, 120), Image.LANCZOS); im.paste(lg, (W // 2 - 51, 100), lg)
    ctext(d, W // 2, 245, "Purchases & Supplier Payments", F(66, "ExtraBold"), "#FFFFFF")
    ctext(d, W // 2, 345, "in Mega-Net ERP Cloud", F(46, "SemiBold"), "#9EC1FF")
    ctext(d, W // 2, 425, "Buy from a supplier, raise your stock, and pay what you owe.", F(32, "Medium"), "#C9D6F0")
    pill(d, W // 2 - 105, 515, "Quick tutorial", F(32, "Bold"), BLUE, "#FFFFFF", 26, 8); return im
def problem_scene(k):
    im, d = bg(PALE); ctext(d, W // 2, 40, "Sound familiar?", F(56, "ExtraBold"), NAVY)
    rr(d, (90, 150, 590, 520), 18, "#E7F0FF", "#C9DCF6", 3); ctext(d, 340, 175, "Stock arrives", F(36, "ExtraBold"), INK)
    for i in range(3):
        for j in range(2):
            x = 130 + i * 150; y = 250 + j * 130; rr(d, (x, y, x + 120, y + 100), 10, "#FFE3A3", "#E0B34A", 3)
    ctext(d, 340, 480, "More boxes, more bills", F(28, "Bold"), INK)
    rr(d, (690, 150, 1190, 520), 18, REDBG, "#E58A8A", 3); ctext(d, 940, 175, "Your supplier", F(36, "ExtraBold"), RED)
    ctext(d, 940, 260, "\"What about the money?\"", F(38, "SemiBold"), INK); ctext(d, 940, 340, "...", F(70, "ExtraBold"), "#E58A8A")
    ctext(d, 940, 450, "How much do you owe?", F(30, "Bold"), RED); return im
def supplier_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        b = BOX["supplier_form"]; m = place(im, "supplier_form", (X0, int(b["y"]) - 30, X1, int(b["y"] + b["h"]) + 20), 40, 12, 1200); d = ImageDraw.Draw(im)
        pl(d, 12 + m[5] + 12, "Name is required. Phone, email and address are optional.")
    else:
        b = BOX["suppliers_grid"]; m = place(im, "suppliers_after", (X0, int(b["y"]) - 20, X1, int(b["y"] + b["h"] * 0.72)), 40, 12, 1200); d = ImageDraw.Draw(im); hl(d, m, "supplier_a_row", 4)
        pl(d, 12 + m[5] + 12, "Balance owed: one figure per supplier")
    return im
def purchase_scene(k):
    im, d = bg("#F4F7FD"); b = BOX["purchase_form"]
    m = place(im, "purchase_form", (X0, int(b["y"]) - 10, X1, int(b["y"] + b["h"]) + 10), 110, 8, 1060); d = ImageDraw.Draw(im)
    if k == 0: hl(d, m, "purchase_supplier", 4); hl(d, m, "purchase_lines", 4)
    else: hl(d, m, "purchase_paid", 6); hl(d, m, "purchase_total", 4)
    pl(d, 8 + m[5] + 8, "Pick the supplier, then each product, quantity and cost" if k == 0 else "Amount paid empty: the whole total is owed", x=110, kind="info" if k == 0 else "warn"); return im
def stockup_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        m = place(im, "report_after", (X0, 1050, X1, 1625), 40, 12, 1200); d = ImageDraw.Draw(im)
        hlr(d, m, 1414, 1324, 433, 154, 2); pl(d, 12 + m[5] + 10, "Demo Widget Small: 40 to 90 in stock, average cost 12.00 to 13.11", "good")
        pl(d, 12 + m[5] + 56, "Demo Widget Medium: 30 to 50 in stock, average cost 20.00 to 20.80", "good")
    else:
        m = place(im, "dashboard_after_purchase", (X0, 330, X1, 950), 40, 30, 1200); d = ImageDraw.Draw(im)
        hl(d, m, "dash_owe_1", 6) if k == 1 else hl(d, m, "dash_cash_1", 6)
        pl(d, 30 + m[5] + 14, "Money You Owe: 0.00 to 1,140.00" if k == 1 else "Cash & Bank: 3,320.00, unchanged", "warn" if k == 1 else "info")
    return im
def pay_scene(k):
    im, d = bg("#F4F7FD")
    if k in (0, 1):
        b = BOX["payment_form"]; m = place(im, "payment_form", (X0, int(b["y"]) - 10, X1, int(b["y"] + b["h"]) + 10), 110, 12, 1060); d = ImageDraw.Draw(im)
        if k == 0: hl(d, m, "payment_direction", 4)
        else: hl(d, m, "payment_amount", 4); hl(d, m, "payment_paidfrom", 4)
        pl(d, 12 + m[5] + 10, "Direction: Payment to a supplier" if k == 0 else "Amount 500 (of 1,140), paid from Cash in hand", x=110)
    elif k == 2:
        m = place(im, "dashboard_after_payment", (X0, 330, X1, 950), 40, 30, 1200); d = ImageDraw.Draw(im); hl(d, m, "dash_owe_2", 6); hl(d, m, "dash_cash_2", 6)
        pl(d, 30 + m[5] + 14, "Money You Owe 1,140 to 640. Cash 3,320 to 2,820.", "good")
    else:
        b = BOX["payables_grid"]; m = place(im, "payables", (X0, int(b["y"]) - 160, X1, int(b["y"] + b["h"] * 0.55)), 40, 12, 1200); d = ImageDraw.Draw(im)
        pl(d, 12 + m[5] + 12, "Payables report: 640 still owed to Sample Supplier A", "info")
        pl(d, 12 + m[5] + 62, "The web Payments form has no purchase picker", "warn")
    return im
def return_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        b = BOX["purchases_grid"]; cx1 = 2500; m = place(im, "purchases_list", (X0, int(b["y"]) - 250, cx1, int(b["y"] + b["h"] * 0.68)), 40, 12, 1200); d = ImageDraw.Draw(im)
        r = BOX["purchase_new_row"]; hlr(d, m, r["x"], r["y"], cx1 - r["x"] - 12, r["h"], 4)
        pl(d, 12 + m[5] + 12, "The Purchases list has no edit or delete", "warn")
    elif k in (1, 2):
        b = BOX["return_form"]; m = place(im, "return_form", (X0, int(BOX["return_meta"]["y"]) - 30, X1, int(b["y"] + b["h"]) + 10), 110, 12, 1060); d = ImageDraw.Draw(im)
        if k == 1: hl(d, m, "return_qty", 4)
        pl(d, 12 + m[5] + 10, "Purchase return: 5 Demo Widget Medium back to the supplier" if k == 1 else "Refund method: Credit note, or Cash refund", x=110)
    else:
        m = place(im, "dashboard_after_return", (X0, 330, X1, 950), 40, 30, 1200); d = ImageDraw.Draw(im); hl(d, m, "dash_owe_3", 6)
        pl(d, 30 + m[5] + 14, "Money You Owe 640 to 530. Medium stock 50 to 45.", "good")
        pl(d, 30 + m[5] + 64, "Average cost is not changed by a return (Medium stays 20.80)", "warn")
    return im
def close_scene(k):
    im, d = bg(NAVY); ctext(d, W // 2, 28, "What you get", F(52, "ExtraBold"), "#FFFFFF")
    items = ["Suppliers, each with the balance you owe", "A purchase raises stock and average cost", "Pay now or later: the amount owed is tracked", "Pay a supplier from the account you choose", "Purchase returns to send goods back"]
    for i, t in enumerate(items):
        y = 120 + i * 62; rr(d, (150, y, 1130, y + 50), 14, "#16315F", "#2F4F86", 2); d.text((176, y + 7), "\u2713", font=FM(28), fill="#7FE3A6"); d.text((226, y + 8), t, font=F(27, "SemiBold"), fill="#FFFFFF")
    rr(d, (W // 2 - 400, 450, W // 2 + 400, 550), 28, BLUE); ctext(d, W // 2, 471, "meganetsoftware.com.ng", F(54, "ExtraBold"), "#FFFFFF"); return im
BUILD = [title_scene, problem_scene, supplier_scene, purchase_scene, stockup_scene, pay_scene, return_scene, close_scene]

def state_frames(si):
    sents = T[si]["sentences"]; starts, t = [], LEAD
    for s in sents: starts.append(t); t += s["dur"] + GAP
    return starts, sents, t - GAP
def base_for(si, k, text):
    im = BUILD[si](k)
    if 2 <= si <= 6: demo_chip(ImageDraw.Draw(im))
    caption(im, text); return im

if STILLS:
    out = scratch / "stills"; out.mkdir(exist_ok=True)
    for si in range(8):
        _, sents, _ = state_frames(si)
        for k, s in enumerate(sents): base_for(si, k, s["caption"]).save(out / f"scene{si}_s{k}.png")
    print("stills in", out); sys.exit()

segdir = scratch / "segs"; segdir.mkdir(exist_ok=True); scene_lens = []
for si in range(8):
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

(segdir / "list.txt").write_text("".join(f"file '{segdir / f'scene{i}.mp4'}'\n" for i in range(8)))
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(segdir / "list.txt"), "-c", "copy", str(scratch / "silent.tmp.mp4")]); os.replace(scratch / "silent.tmp.mp4", scratch / "silent.mp4")
# audio: each scene = its sentences placed at their start times, padded to scene length
parts = []
for si in range(8):
    starts, sents, _ = state_frames(si); ins, fl = [], []
    for k in range(len(sents)):
        ins += ["-i", str(scratch / "voice" / f"s{si}_{k}.mp3")]; fl.append(f"[{k}:a]adelay={int(starts[k]*1000)}:all=1[a{k}]")
    mix = "".join(f"[a{k}]" for k in range(len(sents))) + f"amix=inputs={len(sents)}:normalize=0,apad=whole_dur={scene_lens[si]}[o]" if len(sents) > 1 else f"[a0]apad=whole_dur={scene_lens[si]}[o]"
    wav = scratch / f"aud{si}.wav"
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(fl + [mix]), "-map", "[o]", "-ar", "48000", "-ac", "1", str(wav)]); parts.append(wav)
(scratch / "alist.txt").write_text("".join(f"file '{w}'\n" for w in parts))
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(scratch / "alist.txt"), "-c:a", "aac", "-b:a", "128k", str(scratch / "audio.tmp.m4a")]); os.replace(scratch / "audio.tmp.m4a", scratch / "audio.m4a")
outp = HERE / "purchases_tutorial_voiced.mp4"; tmpo = HERE / "out.tmp.mp4"
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", str(scratch / "silent.mp4"), "-i", str(scratch / "audio.m4a"), "-c:v", "copy", "-c:a", "copy", "-shortest", str(tmpo)]); os.replace(tmpo, outp)
print("done", outp)
t0 = 0.0; ch = []
for si, L in enumerate(scene_lens): ch.append((t0, L)); t0 += L
(scratch / "chapters.json").write_text(json.dumps([{"scene": i, "start": round(a, 2), "length": round(l, 2)} for i, (a, l) in enumerate(ch)], indent=1)); print("total %.2fs" % t0)
