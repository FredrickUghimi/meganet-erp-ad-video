"""Getting Started tutorial renderer (1280x720, 30 fps, libx264 crf 18, one encoded file per scene,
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



BOX = json.loads((S / "boxes.json").read_text()); LOG = json.loads((HERE / "evidence" / "capture_log.json").read_text())
NAMES = ["register_filled", "dashboard_new", "guide", "settings_details", "settings_filled", "settings_money", "customer_form", "customer_added", "service_form", "service_added", "sale_form", "invoices_list", "invoice_detail", "invoice_pdf"]
IMG = {n: Image.open(S / f"{n}.png").convert("RGB") for n in NAMES}
GREEN, GREENBG, RED, REDBG = "#14783C", "#E3F6EA", "#B42328", "#FDECEC"
from PIL import ImageFilter
def place(im, name, crop, x, y, width, blur=None):
    """paste a crop of a real screenshot at (x,y) scaled to width; returns the mapping used by hl(). blur = list of boxes (full-res coords) to blur."""
    src = IMG[name].copy()
    for b in blur or []:
        bb = (int(b["x"]) - 4, int(b["y"]) - 4, int(b["x"] + b["w"]) + 4, int(b["y"] + b["h"]) + 4); src.paste(src.crop(bb).filter(ImageFilter.GaussianBlur(16)), bb)
    src = src.crop(crop); sc = width / src.width; h = round(src.height * sc)
    im.paste(src.resize((width, h), Image.LANCZOS), (x, y)); d = ImageDraw.Draw(im); rr(d, (x, y, x + width, y + h), 0, None, "#BFD0F2", 2)
    return (crop[0], crop[1], sc, x, y, h, width)
def hlb(d, m, b, pad=8, color=ORANGE):
    x0, y0, sc, ox, oy = m[:5]; xr = ox + m[6] - 3
    d.rounded_rectangle((max(ox + (b["x"] - x0) * sc - pad, ox + 3), oy + (b["y"] - y0) * sc - pad, min(ox + (b["x"] + b["w"] - x0) * sc + pad, xr), oy + (b["y"] + b["h"] - y0) * sc + pad), 8, outline=color, width=5)
def hl(d, m, k, pad=8): hlb(d, m, BOX[k], pad)
def pillc(d, cx, y, t, kind="blue"):
    f = F(28, "SemiBold"); fill, fg = {"blue": ("#E3ECFF", NAVY), "amber": ("#FFF4D6", "#7A4B00"), "green": (GREENBG, GREEN), "red": (REDBG, RED)}[kind]
    pill(d, int(cx - (tw(d, t, f) + 32) / 2), y, t, f, fill, fg, 16, 5)
def cbox(k, **kw): b = dict(BOX[k]); b.update(kw); return b

def hook_scene(k):
    im, d = bg(PALE)
    if k == 0:
        ctext(d, W // 2, 40, "Spreadsheets and notebooks?", F(58, "ExtraBold"), NAVY)
        rr(d, (130, 150, 600, 470), 14, "#FFFFFF", "#9FB6E3", 3)
        for r in range(7):
            for c in range(4): d.rectangle((150 + c * 110, 170 + r * 40, 250 + c * 110, 204 + r * 40), outline="#BFD0F2", fill="#F4F7FD" if r else "#CFE0FF")
        ctext(d, 365, 478, "Sales.xlsx", F(30, "SemiBold"), MUTED)
        rr(d, (700, 150, 1150, 470), 14, "#FFE9A8", "#E0B34A", 3)
        for r in range(8): d.line((730, 200 + r * 32, 1120, 200 + r * 32), fill="#C9A24A", width=2)
        d.text((730, 160), "Who owes me?", font=F(30, "Bold"), fill=INK); ctext(d, 925, 478, "Notebook", F(30, "SemiBold"), MUTED)
    elif k == 1:
        ctext(d, W // 2, 40, "Nothing in one place", F(60, "ExtraBold"), NAVY)
        import random; rnd = random.Random(4)
        for i, t in enumerate(["Customers", "Prices", "Invoices", "Who paid?", "Stock", "Phone numbers", "Receipts", "Totals?"]):
            x = 90 + (i % 4) * 285 + rnd.randint(-20, 20); y = 160 + (i // 4) * 170 + rnd.randint(-15, 15); rr(d, (x, y, x + 250, y + 110), 14, "#FFE3A3", "#E0B34A", 3); ctext(d, x + 125, y + 34, t, F(32, "ExtraBold"), INK)
    else:
        lg = logo.resize((102, 120), Image.LANCZOS); im.paste(lg, (W // 2 - 51, 60), lg)
        ctext(d, W // 2, 205, "Getting started", F(76, "ExtraBold"), NAVY); ctext(d, W // 2, 300, "in Mega-Net ERP Cloud", F(46, "SemiBold"), BLUE)
        for i, t in enumerate(["Sign up", "Set up your business", "Send your first invoice"]):
            x = 150 + i * 350; rr(d, (x - 10, 420, x + 340, 500), 40, "#FFFFFF", "#9FB6E3", 3); ctext(d, x + 165, 443, f"{i + 1}  {t}", F(25, "Bold"), INK)
    return im
def signup_scene(k):
    im, d = bg("#F4F7FD")
    if k <= 1:
        c = BOX["reg_card"]; pw = BOX["reg_password"]
        mL = place(im, "register_filled", (int(c["x"]) + 10, int(BOX["reg_org"]["y"]) - 50, int(c["x"] + c["w"]) - 10, int(BOX["reg_last"]["y"] + BOX["reg_last"]["h"]) + 30), 50, 20, 560)
        mR = place(im, "register_filled", (int(c["x"]) + 10, int(BOX["reg_email"]["y"]) - 50, int(c["x"] + c["w"]) - 10, int(BOX["reg_button"]["y"] + BOX["reg_button"]["h"]) + 30), 670, 20, 560, blur=[pw]); d = ImageDraw.Draw(im)

        if k == 1:
            for key in ("reg_org", "reg_business", "reg_first", "reg_last"): hl(d, mL, key, 6) if False else hlb(d, mL, BOX[key], 5)
            for key in ("reg_email", "reg_password"): hlb(d, mR, BOX[key], 5)

    else:
        rr(d, (200, 90, 1080, 420), 22, "#FFFFFF", "#9FB6E3", 3)
        d.text((240, 120), "Registration is closed", font=F(48, "ExtraBold"), fill=NAVY)
        for i, t in enumerate(wrap(d, "New accounts are set up by Mega-Net Software.", F(36, "Medium"), 780)): d.text((240, 205 + i * 50), t, font=F(36, "Medium"), fill=INK)
        d.text((240, 330), "Back to login", font=F(32, "SemiBold"), fill=BLUE)
        pillc(d, 640, 450, "Message the app shows when sign-up is not open", "amber")
    return im
def space_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        m = place(im, "dashboard_new", (576, 150, 2192, 940), 90, 8, 1100); d = ImageDraw.Draw(im); hl(d, m, "dash_welcome", 8)
        pillc(d, 640, 10 + m[5] + 14, "Starts empty: everything at zero", "blue")
    elif k == 1:
        m = place(im, "dashboard_new", (576, 690, 2192, 1180), 20, 20, 1240); d = ImageDraw.Draw(im); hlb(d, m, cbox("dash_cash", y=BOX["dash_cash"]["y"] + 78, h=108), 6)
        pillc(d, 640, 20 + m[5] + 16, "A cash account called Cash in hand is ready", "green")
    else:
        g = BOX["guide_dialog"]; m = place(im, "guide", (int(g["x"]) + 20, 60, int(g["x"] + g["w"]) - 20, 760), 190, 10, 900); d = ImageDraw.Draw(im); hlb(d, m, BOX["guide_download"], 6)
        pillc(d, 640, 10 + m[5] + 14, "Help button (top bar): steps, plus a PDF of the guide", "blue")
    return im
def business_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        m = place(im, "settings_details", (576, 300, 2192, 1010), 20, 8, 1240); d = ImageDraw.Draw(im)
        for key in ("set_name", "set_address", "set_phone", "set_email"): hl(d, m, key, 5)
        pillc(d, 640, 8 + m[5] + 12, "Business name, address, phone, email", "blue")
    elif k == 1:
        mL = place(im, "settings_filled", (576, int(BOX["set_logo_h2"]["y"]) - 20, 1530, int(BOX["set_logo_input"]["y"] + BOX["set_logo_input"]["h"]) + 30), 30, 70, 640); d = ImageDraw.Draw(im); hl(d, mL, "set_logo_input", 5)
        mR = place(im, "settings_filled", (1565, 280, 2192, 1095), 790, 6, 440); d = ImageDraw.Draw(im); hl(d, mR, "set_preview_logo", 6)
        pillc(d, 350, 330, "Logo is optional", "blue"); pillc(d, 350, 390, "The preview updates as you type", "blue")
    else:
        m = place(im, "settings_money", (576, int(BOX["mon_h2"]["y"]) - 40, 1530, int(BOX["mon_fy"]["y"] + BOX["mon_fy"]["h"]) + 40), 160, 30, 960); d = ImageDraw.Draw(im)
        hl(d, m, "mon_currency", 6); hl(d, m, "mon_fy", 6)
        pillc(d, 640, 30 + m[5] + 24, "Locked once the business records transactions", "amber")
    return im
def firsts_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        crop = (576, int(BOX["cust_name"]["y"]) - 80, 2192, int(BOX["cust_address"]["y"] + BOX["cust_address"]["h"]) + 20); m = place(im, "customer_form", crop, 140, 6, 1000); d = ImageDraw.Draw(im)
        for key in ("cust_name", "cust_phone", "cust_email", "cust_address"): hl(d, m, key, 4)
        y2 = 6 + m[5] + 10; crop2 = (576, int(BOX["cust_grid"]["y"]), 1900, int(BOX["cust_row"]["y"] + BOX["cust_row"]["h"]) + 6); m2 = place(im, "customer_added", crop2, 140, y2, 1000); d = ImageDraw.Draw(im); hl(d, m2, "cust_row", 3)
    else:
        crop = (576, int(BOX["svc_name"]["y"]) - 80, 2192, int(BOX["svc_price"]["y"] + BOX["svc_price"]["h"]) + 20); m = place(im, "service_form", crop, 140, 6, 1000); d = ImageDraw.Draw(im)
        hl(d, m, "svc_name", 4); hl(d, m, "svc_price", 4)
        y2 = 6 + m[5] + 10; crop2 = (576, int(BOX["svc_grid"]["y"]), 2752, int(BOX["svc_row"]["y"] + BOX["svc_row"]["h"]) + 6); m2 = place(im, "service_added", crop2, 20, y2, 1240); d = ImageDraw.Draw(im); hl(d, m2, "svc_row", 3)
    return im
def invoice_scene(k):
    im, d = bg("#F4F7FD")
    if k <= 1:
        crop = (576, 250, 2192, 1030); m = place(im, "sale_form", crop, 100, 8, 1080); d = ImageDraw.Draw(im)
        if k == 0: hl(d, m, "sale_customer", 6); pillc(d, 640, 8 + m[5] + 12, "New Sale: choose the customer", "blue")
        else:
            for key in ("sale_product", "sale_price", "sale_received"): hl(d, m, key, 5)
            pillc(d, 640, 8 + m[5] + 12, "Empty amount received = not paid yet", "amber")
    else:
        crop = (576, int(BOX["inv_grid"]["y"]) - 100, 2432, int(BOX["inv_row"]["y"] + BOX["inv_row"]["h"]) + 10); m = place(im, "invoices_list", crop, 20, 60, 1240); d = ImageDraw.Draw(im); hl(d, m, "inv_row", 3)
        pillc(d, 640, 60 + m[5] + 24, "Created automatically, numbered from INV-000001", "green")
    return im
def pdf_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        crop = (576, 230, 2192, 900); m = place(im, "invoice_detail", crop, 20, 40, 1240); d = ImageDraw.Draw(im); hl(d, m, "invd_pdf_btn", 8)
        pillc(d, 640, 40 + m[5] + 20, "Download PDF on the invoice page", "blue")
    else:
        src = IMG["invoice_pdf"]; crop = (40, 50, 1380, 880); sc = 0.6; c = src.crop(crop); c = c.resize((round(c.width * sc), round(c.height * sc)), Image.LANCZOS)
        im.paste(c, (30, 40)); rr(d, (30, 40, 30 + c.width, 40 + c.height), 0, None, "#9FB6E3", 3)
        rr(d, (880, 60, 1260, 420), 18, "#FFFFFF", "#9FB6E3", 3); d.text((905, 75), "On the PDF", font=F(34, "ExtraBold"), fill=NAVY)
        for i, t in enumerate(["Business name", "Logo", "Address, phone, email", "Invoice number", "Customer, lines, total"]): d.text((905, 135 + i * 54), "\u2713", font=FM(28), fill=GREEN); d.text((950, 134 + i * 54), t, font=F(25, "SemiBold"), fill=INK)
    return im
def close_scene(k):
    im, d = bg(NAVY); ctext(d, W // 2, 30, "Your next steps", F(54, "ExtraBold"), "#FFFFFF")
    items = ["Users and roles", "Expenses", "Inventory", "Quotes, invoices and payments", "Importing and exporting your data"]
    for i, t in enumerate(items):
        y = 120 + i * 62; rr(d, (240, y, 1040, y + 52), 14, "#16315F", "#2F4F86", 2); d.text((270, y + 7), "\u25B6", font=FM(24), fill="#7FB0FF"); d.text((330, y + 8), t, font=F(30, "SemiBold"), fill="#FFFFFF")
    rr(d, (W // 2 - 400, 460, W // 2 + 400, 560), 28, BLUE); ctext(d, W // 2, 481, "meganetsoftware.com.ng", F(54, "ExtraBold"), "#FFFFFF"); return im
BUILD = [hook_scene, signup_scene, space_scene, business_scene, firsts_scene, invoice_scene, pdf_scene, close_scene]

def state_frames(si):
    sents = T[si]["sentences"]; starts, t = [], LEAD
    for s in sents: starts.append(t); t += s["dur"] + GAP
    return starts, sents, t - GAP
def base_for(si, k, text):
    im = BUILD[si](k)
    if 1 <= si <= 6: demo_chip(ImageDraw.Draw(im))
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
outp = HERE / "getting_started_tutorial_voiced.mp4"; tmpo = HERE / "out.tmp.mp4"
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", str(scratch / "silent.mp4"), "-i", str(scratch / "audio.m4a"), "-c:v", "copy", "-c:a", "copy", "-shortest", str(tmpo)]); os.replace(tmpo, outp)
print("done", outp)
t0 = 0.0; ch = []
for si, L in enumerate(scene_lens): ch.append((t0, L)); t0 += L
(scratch / "chapters.json").write_text(json.dumps([{"scene": i, "start": round(a, 2), "length": round(l, 2)} for i, (a, l) in enumerate(ch)], indent=1)); print("total %.2fs" % t0)
