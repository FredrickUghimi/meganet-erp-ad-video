"""Quote, invoice, payment tutorial renderer (1280x720, 30 fps, libx264 crf 18, one encoded file per scene,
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
BOX = json.loads((S / "boxes.json").read_text()); LOG = json.loads((HERE / "evidence" / "capture_log.json").read_text())
NAMES = ["customer_before", "quote_form", "quote_draft", "quote_sent", "quote_accepted", "convert_filled", "invoice_partly", "customer_after_convert",
         "payment_form", "payments_list", "receipts_list", "receipt_detail", "customer_after_payment", "quotation_pdf"]
IMG = {n: Image.open(S / f"{n}.png").convert("RGB") for n in NAMES}
GREEN, GREENBG, RED, REDBG = "#14783C", "#E3F6EA", "#B42328", "#FDECEC"
def place(im, name, crop, x, y, width):
    """paste a crop of a real screenshot at (x,y) scaled to width; returns the mapping used by hl()"""
    src = IMG[name].crop(crop); sc = width / src.width; h = round(src.height * sc)
    im.paste(src.resize((width, h), Image.LANCZOS), (x, y)); d = ImageDraw.Draw(im); rr(d, (x, y, x + width, y + h), 0, None, "#BFD0F2", 2)
    return (crop[0], crop[1], sc, x, y, h)
def hl(d, m, k, pad=8):
    b = BOX[k]; x0, y0, sc, ox, oy = m[:5]
    d.rounded_rectangle((ox + (b["x"] - x0) * sc - pad, oy + (b["y"] - y0) * sc - pad, ox + (b["x"] + b["w"] - x0) * sc + pad, oy + (b["y"] + b["h"] - y0) * sc + pad), 8, outline=ORANGE, width=5)
def real_tag(d, t="Real screen"): pill(d, 24, 14, t, F(20, "SemiBold"), "#E3ECFF", NAVY, 14, 3)
X0, X1 = 560, 2960
CF = BOX["convert_form"]; CFC = (X0, int(CF["y"]) - 20, X1, int(CF["y"] + CF["h"]) + 20)
HDR = (X0, 220, X1, 360)

def title_scene(k):
    im, d = bg(NAVY); lg = logo.resize((102, 120), Image.LANCZOS); im.paste(lg, (W // 2 - 51, 100), lg)
    ctext(d, W // 2, 245, "Quote, Invoice, Payment", F(80, "ExtraBold"), "#FFFFFF")
    ctext(d, W // 2, 360, "in Mega-Net ERP Cloud", F(46, "SemiBold"), "#9EC1FF")
    ctext(d, W // 2, 435, "From quotation to money received, with nothing retyped.", F(32, "Medium"), "#C9D6F0")
    pill(d, W // 2 - 105, 515, "Quick tutorial", F(32, "Bold"), BLUE, "#FFFFFF", 26, 8); return im
def problem_scene(k):
    im, d = bg(PALE); ctext(d, W // 2, 40, "Sound familiar?", F(56, "ExtraBold"), NAVY)
    cards = [("Quotes in chat", "Prices buried in a thread", "#E7F0FF"), ("Invoices retyped", "Same lines, typed again", "#E7F0FF"), ("Who has paid?", "Nobody is sure", REDBG)]
    for i, (t, sub, c) in enumerate(cards):
        x = 60 + i * 400; hot = (i == 2 and k == 1)
        rr(d, (x, 150, x + 360, 440), 18, c if not hot else "#FBD5D5", "#C9DCF6" if not hot else "#E58A8A", 3); ctext(d, x + 180, 200, t, F(36, "ExtraBold"), INK if not hot else RED); ctext(d, x + 180, 262, sub, F(24, "Medium"), MUTED)
        if i == 0:
            for j, tx in enumerate(["Quote attached, see below", "ok send it again?"]): rr(d, (x + 30, 320 + j * 52, x + 330, 362 + j * 52), 16, "#FFFFFF", "#BFD0F2", 2); d.text((x + 44, 328 + j * 52), tx, font=F(20, "Medium"), fill=INK)
        elif i == 1:
            for j in range(3): rr(d, (x + 40, 320 + j * 36, x + 320, 346 + j * 36), 6, "#FFFFFF", "#BFD0F2", 2)
        else: ctext(d, x + 180, 305, "?" , F(120, "ExtraBold"), "#E58A8A")
    return im
def quote_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        m = place(im, "quote_form", (X0, 170, X1, 1290), 40, 12, 1200); d = ImageDraw.Draw(im); hl(d, m, "form_lines", 4); hl(d, m, "form_total", 6)
    else:
        m = place(im, "quote_draft", (X0, 200, X1, 1110), 40, 12, 1200); d = ImageDraw.Draw(im); hl(d, m, "draft_badge", 4)
        pill(d, 40, 560, "Saved as a draft with its own number", F(24, "SemiBold"), "#E3ECFF", NAVY, 16, 4)
    return im
def send_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        m = place(im, "quote_sent", HDR, 40, 12, 1200); d = ImageDraw.Draw(im); hl(d, m, "sent_badge", 4); hl(d, m, "pdf_button", 4)
        pdf = IMG["quotation_pdf"].crop((30, 50, 1050, 700)); pw = 560; ph = round(pdf.height * pw / pdf.width); im.paste(pdf.resize((pw, ph), Image.LANCZOS), (40, 150)); rr(d, (40, 150, 40 + pw, 150 + ph), 0, None, "#9FB6E3", 3)
        d.text((40, 150 + ph + 8), "The quotation PDF (the app's own file)", font=F(20, "SemiBold"), fill=MUTED)
        rr(d, (680, 170, 1240, 480), 18, CARD, "#C9DCF6", 3); d.text((706, 190), "Send to Customer", font=F(32, "ExtraBold"), fill=NAVY)
        for i, t in enumerate(["Marks the quotation as sent", "Download the PDF and share it", "yourself, by any channel.", "The app does not email it for you."]): d.text((706, 250 + i * 50), t, font=F(26, "SemiBold" if i < 3 else "ExtraBold"), fill=INK if i < 3 else RED)
    else:
        m = place(im, "quote_accepted", HDR, 40, 12, 1200); d = ImageDraw.Draw(im); hl(d, m, "accepted_badge", 4)
        m2 = place(im, "quote_accepted", CFC, 40, 110, 1200); d = ImageDraw.Draw(im); pill(d, 40, 110 + m2[5] + 14, "Only an accepted quotation can be converted", F(24, "SemiBold"), "#FFF4D6", "#7A4B00", 16, 4)
    return im
def convert_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        place(im, "convert_filled", HDR, 40, 12, 1200); m = place(im, "convert_filled", CFC, 40, 110, 1200); d = ImageDraw.Draw(im); hl(d, m, "convert_form", 4)
        pill(d, 40, 110 + m[5] + 14, "Due date and a deposit are optional", F(24, "SemiBold"), "#E3ECFF", NAVY, 16, 4)
    else:
        m = place(im, "invoice_partly", (X0, 200, X1, 1400), 80, 8, 1120); d = ImageDraw.Draw(im); hl(d, m, "invoice_cards", 4)
    return im
def pay_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        pf = BOX["payment_form"]; m = place(im, "payment_form", (X0, int(pf["y"]) - 20, X1, int(pf["y"] + pf["h"]) + 20), 140, 10, 1000); d = ImageDraw.Draw(im); hl(d, m, "payment_form", 4)
        g = BOX["payments_grid"]; place(im, "payments_list", (X0, int(g["y"]) - 20, X1, int(g["y"] + g["h"]) + 20), 140, 10 + m[5] + 14, 1000)
    else:
        rc = BOX["receipt_cards"]; m = place(im, "receipt_detail", (X0, 230, X1, int(rc["y"] + rc["h"]) + 20), 140, 10, 1000); d = ImageDraw.Draw(im); hl(d, m, "receipt_cards", 4)
        g = BOX["receipts_grid"]; place(im, "receipts_list", (X0, int(g["y"]) - 20, X1, int(g["y"] + g["h"]) + 20), 140, 10 + m[5] + 14, 1000)
    return im
def balance_scene(k):
    im, d = bg("#F4F7FD"); ctext(d, W // 2, 22, "Customer: Sample Customer A Ltd  (Balance Owed)", F(34, "ExtraBold"), NAVY)
    items = [("Before the invoice", "customer_before", "before_balance", None), ("After the invoice", "customer_after_convert", "mid_balance", ORANGE), ("After the payment", "customer_after_payment", "after_balance", GREEN)]
    for i, (label, name, key, col) in enumerate(items):
        if k == 0 and i == 2: continue
        b = BOX[key]; x = 40 + i * 410; w = 380
        d.text((x, 100), label, font=F(26, "ExtraBold"), fill=INK)
        place(im, name, (int(b["x"]), int(b["y"]), int(b["x"]) + 400, int(b["y"] + b["h"])), x, 150, w); d = ImageDraw.Draw(im)
        hot = (k == 0 and i == 1) or (k == 1 and i == 2)
        if hot: rr(d, (x - 6, 144, x + w + 6, 150 + round(b["h"] * w / 400) + 6), 8, None, ORANGE, 5)
    rows = ["Invoice 490.00  minus deposit 150.00  =  340.00 owed"] + (["340.00 owed  minus payment 340.00  =  0.00"] if k == 1 else [])
    for i, t in enumerate(rows): rr(d, (40, 400 + i * 80, 1240, 466 + i * 80), 16, CARD, "#C9DCF6", 3); ctext(d, W // 2, 414 + i * 80, t, F(34, "ExtraBold"), INK)
    return im
def close_scene(k):
    im, d = bg(NAVY); ctext(d, W // 2, 28, "Every step is logged", F(52, "ExtraBold"), "#FFFFFF")
    ev = [("Quotation created", "quotation.created"), ("Quotation sent", "quotation.send"), ("Quotation accepted", "quotation.accept"), ("Converted to invoice", "quotation.converted"), ("Payment recorded", "payment.created"), ("Receipt issued", "receipt.issued")]
    seen = {e.split(" by ")[0] for e in LOG["audit_via_api"]}
    for i, (t, a) in enumerate(ev):
        assert a in seen, a
        x = 90 + (i % 2) * 560; y = 130 + (i // 2) * 80; rr(d, (x, y, x + 520, y + 62), 16, "#16315F", "#2F4F86", 2); d.text((x + 20, y + 14), t, font=F(28, "SemiBold"), fill="#FFFFFF"); d.text((x + 490 - tw(d, "logged", F(20, "Medium")), y + 20), "logged", font=F(20, "Medium"), fill="#9EC1FF")
    rr(d, (W // 2 - 400, 420, W // 2 + 400, 530), 28, BLUE); ctext(d, W // 2, 446, "meganetsoftware.com.ng", F(54, "ExtraBold"), "#FFFFFF")
    ctext(d, W // 2, 560, "Quote. Invoice. Payment.", F(34, "SemiBold"), "#9EC1FF"); return im
BUILD = [title_scene, problem_scene, quote_scene, send_scene, convert_scene, pay_scene, balance_scene, close_scene]
REAL = {2, 3, 4, 5, 6}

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
outp = HERE / "quote_invoice_payment_tutorial_voiced.mp4"; tmpo = HERE / "out.tmp.mp4"
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", str(scratch / "silent.mp4"), "-i", str(scratch / "audio.m4a"), "-c:v", "copy", "-c:a", "copy", "-shortest", str(tmpo)]); os.replace(tmpo, outp)
print("done", outp)
