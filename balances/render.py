"""Customer and Supplier Balances tutorial renderer (1280x720, 30 fps, libx264 crf 18, one encoded file per scene,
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
def demo_chip(d): pill(d, 1100, 18, "Demo data", F(22, "SemiBold"), "#FFF4D6", "#7A4B00", 12, 4)

def caption(im, text):
    d = ImageDraw.Draw(im); f = F(40, "Bold")
    while tw(d, text, f) > 1120: f = F(f.size - 2, "Bold")
    w = tw(d, text, f) + 64; x = (W - w) / 2; y0 = 626
    rr(d, (x, y0, x + w, y0 + 70), 18, "#FFFFFF", "#9FB6E3", 3); d.text((x + 32, y0 + 10), text, font=f, fill=INK)



import re
BOX = json.loads((S / "boxes.json").read_text())
LOG = json.loads((HERE / "evidence" / "capture_log.json").read_text())
NAMES = ["customers_list", "customer_page", "suppliers_list", "dashboard", "receivables", "payables"]
IMG = {n: Image.open(S / f"{n}.png").convert("RGB") for n in NAMES}
GREEN, GREENBG, RED, REDBG = "#14783C", "#E3F6EA", "#B42328", "#FDECEC"
GRID = "#C9D3E8"
def B(k): b = BOX[k]; return b["x"], b["y"], b["w"], b["h"]
def money(v): return f"{v:,.2f}"
CUST, SUP = LOG["customer_balances"], LOG["supplier_balances"]
RT, PT = LOG["ties"]["receivables_total"], LOG["ties"]["payables_total"]

class Strip:
    """Real pixels of ONE screenshot: the chosen column ranges (x0,x1) side by side and the chosen row bands (y0,y1) stacked,
    so a wide table can be shown big enough to read (e.g. the Name column next to the Balance owed column). No pixel is redrawn."""
    GAP = 14
    def __init__(self, name, cols, bands):
        src = IMG[name]; cols = [(int(a), int(b)) for a, b in cols]; bands = [(int(a), int(b)) for a, b in bands]; self.cols, self.bands = cols, bands
        self.w = sum(x1 - x0 for x0, x1 in cols) + self.GAP * (len(cols) - 1); self.h = sum(y1 - y0 for y0, y1 in bands) + self.GAP * (len(bands) - 1)
        self.im = Image.new("RGB", (self.w, self.h), "#FFFFFF"); self.xo, self.yo = [], []; x = 0
        for x0, x1 in cols: self.xo.append(x); x += x1 - x0 + self.GAP
        y = 0
        for y0, y1 in bands: self.yo.append(y); y += y1 - y0 + self.GAP
        for (y0, y1), yo in zip(bands, self.yo):
            for (x0, x1), xo in zip(cols, self.xo): self.im.paste(src.crop((int(x0), int(y0), int(x1), int(y1))), (xo, yo))
        d = ImageDraw.Draw(self.im)
        for xo in self.xo[1:]: d.rectangle((xo - self.GAP, 0, xo - 1, self.h), fill="#E8EDF7")      # visible seam: columns were joined
        for yo in self.yo[1:]: d.rectangle((0, yo - self.GAP, self.w, yo - 1), fill="#E8EDF7")
    def rect(self, ci, bi, y_in=0, h=None, x_in=0, w=None):
        """rectangle (in strip pixels) of column ci / band bi (optionally a sub-range)"""
        x0, x1 = self.cols[ci]; y0, y1 = self.bands[bi]
        return (self.xo[ci] + x_in, self.yo[bi] + y_in, w if w is not None else (x1 - x0) - x_in, h if h is not None else (y1 - y0) - y_in)
    def full(self, bi): return (0, self.yo[bi], self.w, self.bands[bi][1] - self.bands[bi][0])
def put(im, img, x, y, width, border="#BFD0F2"):
    sc = width / img.width; h = round(img.height * sc)
    im.paste(img.resize((width, h), Image.LANCZOS), (x, y)); rr(ImageDraw.Draw(im), (x, y, x + width, y + h), 0, None, border, 2); return sc, h
def hbox(d, ox, oy, sc, r, col=ORANGE, pad=5, width=5):
    x, y, w, h = r; d.rounded_rectangle((ox + x * sc - pad, oy + y * sc - pad, ox + (x + w) * sc + pad, oy + (y + h) * sc + pad), 8, outline=col, width=width)
def pl(d, y, t, kind="info", x=40):
    f = F(26, "SemiBold"); fill, fg = {"info": ("#E3ECFF", NAVY), "warn": ("#FFF4D6", "#7A4B00"), "good": (GREENBG, GREEN), "bad": (REDBG, RED)}[kind]; pill(d, x, y, t, f, fill, fg, 16, 4)
def ctr_pill(d, y, t, kind="info"):
    f = F(26, "SemiBold"); w = tw(d, t, f) + 32; pl(d, y, t, kind, x=int((W - w) / 2))
def tag(d, x, y, t, fill, fg): pill(d, x, y, t, F(22, "SemiBold"), fill, fg, 12, 3)

def title_card():
    im, d = bg(NAVY); lg = logo.resize((102, 120), Image.LANCZOS); im.paste(lg, (W // 2 - 51, 70), lg)
    ctext(d, W // 2, 215, "Customer and Supplier Balances", F(60, "ExtraBold"), "#FFFFFF")
    ctext(d, W // 2, 305, "in Mega-Net ERP Cloud", F(44, "SemiBold"), "#9EC1FF")
    ctext(d, W // 2, 385, "Know who owes you and who you owe.", F(32, "Medium"), "#C9D6F0")
    pill(d, W // 2 - 105, 465, "Quick tutorial", F(32, "Bold"), BLUE, "#FFFFFF", 26, 8); return im
def problem_scene(k):
    if k == 0: return title_card()
    im, d = bg(PALE); ctext(d, W // 2, 36, "Sound familiar?", F(54, "ExtraBold"), NAVY)
    rr(d, (90, 130, 590, 520), 18, "#E7F0FF", "#C9DCF6", 3); ctext(d, 340, 155, "Your customers", F(36, "ExtraBold"), INK)
    if k >= 1: ctext(d, 340, 250, "\"We will pay soon.\"", F(38, "SemiBold"), INK); ctext(d, 340, 330, "...but when?", F(32, "Bold"), MUTED)
    rr(d, (690, 130, 1190, 520), 18, "#FFF4D6", "#E6C77A", 3); ctext(d, 940, 155, "Your suppliers", F(36, "ExtraBold"), "#7A4B00")
    if k >= 2: ctext(d, 940, 250, "\"Still waiting for payment.\"", F(36, "SemiBold"), INK); ctext(d, 940, 330, "...how much, exactly?", F(32, "Bold"), MUTED)
    if k >= 3: ctr_pill(d, 545, "Nobody sees the full picture", "bad")
    return im

def list_strip(name, pre, name_w, bal_x0, bal_x1):
    y0, h = BOX[pre + "_col_0"]["y"], BOX[pre + "_col_0"]["h"]; ry0 = BOX[pre + "_row_A"]["y"]; ry1 = BOX[pre + "_row_C"]["y"] + BOX[pre + "_row_C"]["h"]
    return Strip(name, [(578, 578 + name_w), (bal_x0, bal_x1)], [(y0, y0 + h), (ry0, ry1)])
def list_scene(k, kind):
    im, d = bg("#F4F7FD"); pre = "cust" if kind == "c" else "sup"
    st = list_strip("customers_list" if kind == "c" else "suppliers_list", pre, 462 if kind == "c" else 540, 2888, 3350)
    X0, Y0, WID = 40, 40, 900
    sc, hh = put(im, st.im, X0, Y0, WID); d = ImageDraw.Draw(im); rowh = 78
    labels = [("Owes a lot", REDBG, RED), ("Owes a little", "#FFF4D6", "#7A4B00"), ("Paid in full", GREENBG, GREEN)]
    if kind == "s": labels = [("Owed a lot", REDBG, RED), ("Owed a little", "#FFF4D6", "#7A4B00"), ("Settled", GREENBG, GREEN)]
    for i, (t_, bgc, fg) in enumerate(labels):       # drawn tags beside each real row
        yy = Y0 + (st.yo[1] + i * rowh + rowh / 2) * sc; tag(d, X0 + WID + 18, int(yy - 17), t_, bgc, fg)
    if k == 0:
        hbox(d, X0, Y0, sc, st.rect(1, 0), ORANGE, 4, 5); hbox(d, X0, Y0, sc, st.rect(1, 1), ORANGE, 4, 5)
        pl(d, Y0 + hh + 16, "Balance owed: who owes you" if kind == "c" else "Balance owed: what you owe each supplier", "info", X0)
    else:
        hbox(d, X0, Y0, sc, (0, st.yo[1] + 2 * rowh + 2, st.w, rowh - 4), GREEN, 3, 5)
        pl(d, Y0 + hh + 16, "Customer C: paid in full, balance 0.00" if kind == "c" else "Supplier C: settled, balance 0.00", "good", X0)
    return im
def customer_scene(k):
    im, d = bg("#F4F7FD")
    t0, t1 = BOX["cp_title"], BOX["cp_balance_card"]
    st = Strip("customer_page", [(576, 1676)], [(t0["y"] - 12, t0["y"] + t0["h"] + 12), (t1["y"], t1["y"] + t1["h"])])
    sc, hh = put(im, st.im, 140, 60, 1000); d = ImageDraw.Draw(im)
    if k == 0: hbox(d, 140, 60, sc, st.full(0), ORANGE, 4, 5); pl(d, 60 + hh + 16, "The biggest one: Sample Customer A Ltd", "info", 140)
    else: hbox(d, 140, 60, sc, st.full(1), ORANGE, 4, 5); pl(d, 60 + hh + 16, "Balance Owed: what this customer still owes today", "info", 140)
    return im
def dashboard_scene(k):
    im, d = bg("#F4F7FD"); x0, y0, _, _ = B("dash_owed_to_you"); x1 = B("dash_you_owe")[0] + B("dash_you_owe")[2]; y1 = y0 + B("dash_you_owe")[3]
    st = Strip("dashboard", [(x0 - 10, x1 + 10)], [(y0 - 10, y1 + 10)]); sc, hh = put(im, st.im, 140, 80, 1000); d = ImageDraw.Draw(im)
    a = (10, 10, B("dash_owed_to_you")[2], B("dash_owed_to_you")[3]); b = (10 + B("dash_you_owe")[0] - x0, 10, B("dash_you_owe")[2], B("dash_you_owe")[3])
    if k == 0: hbox(d, 140, 80, sc, a, ORANGE, 4, 5); hbox(d, 140, 80, sc, b, ORANGE, 4, 5); pl(d, 80 + hh + 16, "The dashboard: two totals at a glance", "info", 140)
    else:
        hbox(d, 140, 80, sc, a, GREEN, 4, 5); hbox(d, 140, 80, sc, b, "#D9822B", 4, 5)
        pl(d, 80 + hh + 16, "Customers owe you", "good", 140); pl(d, 80 + hh + 16, "You owe suppliers", "warn", 140 + 330)
    return im
def reports_scene(k):
    im, d = bg("#F4F7FD")
    if k in (0, 1):
        pre, name, grid_ = ("rec", "receivables", "Receivables") if k == 0 else ("pay", "payables", "Payables")
        t = BOX[pre + "_title"]; h0 = BOX[pre + "_col_0"]
        st = Strip(name, [(576, 576 + 560), (BOX[pre + "_col_1"]["x"], BOX[pre + "_col_1"]["x"] + BOX[pre + "_col_1"]["w"])],
                   [(t["y"] - 6, t["y"] + t["h"] + 6), (h0["y"], h0["y"] + h0["h"]), (BOX[pre + "_row_A"]["y"], BOX[pre + "_row_B"]["y"] + BOX[pre + "_row_B"]["h"]), (BOX[pre + "_total"]["y"], BOX[pre + "_total"]["y"] + BOX[pre + "_total"]["h"])])
        sc, hh = put(im, st.im, 150, 40, 980); d = ImageDraw.Draw(im)
        hbox(d, 150, 40, sc, st.rect(1, 2), ORANGE, 4, 5); hbox(d, 150, 40, sc, st.full(3), GREEN, 3, 4)
        pl(d, 40 + hh + 14, "Biggest first, with the total at the bottom", "info", 150)
    else:
        h0 = BOX["rec_col_0"]; t = BOX["rec_title"]
        c2, c3 = BOX["rec_col_2"], BOX["rec_col_3"]
        st = Strip("receivables", [(576, 576 + 520), (c2["x"], c2["x"] + c2["w"]), (c3["x"], c3["x"] + c3["w"])],
                   [(h0["y"], h0["y"] + h0["h"]), (BOX["rec_row_A"]["y"], BOX["rec_row_B"]["y"] + BOX["rec_row_B"]["h"]), (BOX["rec_total"]["y"], BOX["rec_total"]["y"] + BOX["rec_total"]["h"])])
        sc, hh = put(im, st.im, 100, 70, 1080); d = ImageDraw.Draw(im)
        hbox(d, 100, 70, sc, st.rect(1, 0), ORANGE, 4, 5); hbox(d, 100, 70, sc, st.rect(2, 0), ORANGE, 4, 5)
        pl(d, 70 + hh + 14, "Customers owing you, by how long each amount has waited", "info", 100)
        pl(d, 70 + hh + 64, "61-90 and 90+ days: nothing here (0.00)", "warn", 100)
    return im
def panel(d, x, y, w, h, title, vals, total, card_key, hot, kind):
    rr(d, (x, y, x + w, y + h), 20, "#FFFFFF", ORANGE if hot else "#C9DCF6", 5 if hot else 3)
    d.text((x + 28, y + 18), title, font=F(32, "ExtraBold"), fill=NAVY)
    yy = y + 76
    for n, v in vals.items():
        d.text((x + 28, yy), n.replace(" Ltd", ""), font=F(26, "Medium"), fill=INK); s = money(v); d.text((x + w - 28 - tw(d, s, F(26, "SemiBold")), yy), s, font=F(26, "SemiBold"), fill=INK); yy += 44
    d.line((x + 28, yy + 4, x + w - 28, yy + 4), fill="#9FB6E3", width=3); yy += 14
    d.text((x + 28, yy), "Add them up", font=F(26, "Bold"), fill=NAVY); s = money(total); d.text((x + w - 28 - tw(d, s, F(30, "ExtraBold")), yy - 3), s, font=F(30, "ExtraBold"), fill=NAVY)
    # the real dashboard card for this total
    bx_ = BOX[card_key]; card = IMG["dashboard"].crop((int(bx_["x"]) - 6, int(bx_["y"]) - 6, int(bx_["x"] + bx_["w"]) + 6, int(bx_["y"] + bx_["h"]) + 6)); cw = 250
    ch = round(card.height * cw / card.width); im_ = d._image; im_.paste(card.resize((cw, ch), Image.LANCZOS), (x + (w - cw) // 2, yy + 62)); rr(d, (x + (w - cw) // 2, yy + 62, x + (w - cw) // 2 + cw, yy + 62 + ch), 0, None, "#BFD0F2", 2)
    return yy + 62 + ch
def totals_scene(k):
    im, d = bg("#F4F7FD"); pw = 540
    e1 = panel(d, 50, 66, pw, 480, "Customers", CUST, sum(CUST.values()), "dash_owed_to_you", k == 1, "c")
    e2 = panel(d, 690, 66, pw, 480, "Suppliers", SUP, sum(SUP.values()), "dash_you_owe", k == 2, "s")
    d = ImageDraw.Draw(im)
    if k == 0: ctr_pill(d, 590, "Both sides match the dashboard and the reports", "good") if False else None
    if k == 1: pl(d, 556, "Same as Money Owed to You", "good", 50)
    if k == 2: pl(d, 556, "Same as Money You Owe", "good", 690)
    return im
def close_scene(k):
    im, d = bg(NAVY); ctext(d, W // 2, 28, "What to do next", F(52, "ExtraBold"), "#FFFFFF")
    top_c = max(CUST, key=CUST.get); top_s = max(SUP, key=SUP.get)
    for i, (head, who, amt, col) in enumerate((("Follow up first", top_c, CUST[top_c], "#7FE3A6"), ("Plan payments around", top_s, SUP[top_s], "#FFD27A"))):
        x = 90 + i * 560; rr(d, (x, 120, x + 520, 330), 22, "#16315F", "#2F4F86", 3); d.text((x + 30, 140), head, font=F(30, "SemiBold"), fill=col)
        d.text((x + 30, 195), who.replace(" Ltd", ""), font=F(30, "ExtraBold"), fill="#FFFFFF"); d.text((x + 30, 250), money(amt), font=F(48, "ExtraBold"), fill="#FFFFFF")
    ctext(d, W // 2, 370, "Know who owes you, and who you owe.", F(40, "Bold"), "#C9D6F0")
    rr(d, (W // 2 - 400, 450, W // 2 + 400, 550), 28, BLUE); ctext(d, W // 2, 471, "meganetsoftware.com.ng", F(54, "ExtraBold"), "#FFFFFF"); return im
BUILD = [problem_scene, lambda k: list_scene(k, "c"), customer_scene, lambda k: list_scene(k, "s"), dashboard_scene, reports_scene, totals_scene, close_scene]
SCENE_COUNT = len(BUILD)

def state_frames(si):
    sents = T[si]["sentences"]; starts, t = [], LEAD
    for s in sents: starts.append(t); t += s["dur"] + GAP
    return starts, sents, t - GAP
def base_for(si, k, text):
    im = BUILD[si](k)
    if 1 <= si <= 7 and not (si == 0): demo_chip(ImageDraw.Draw(im))
    caption(im, text); return im

if STILLS:
    out = scratch / "stills"; out.mkdir(exist_ok=True)
    for si in range(SCENE_COUNT):
        _, sents, _ = state_frames(si)
        for k, s in enumerate(sents): base_for(si, k, s["caption"]).save(out / f"scene{si}_s{k}.png")
    print("stills in", out); sys.exit()

segdir = scratch / "segs"; segdir.mkdir(exist_ok=True); scene_lens = []
for si in range(SCENE_COUNT):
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

(segdir / "list.txt").write_text("".join(f"file '{segdir / f'scene{i}.mp4'}'\n" for i in range(SCENE_COUNT)))
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(segdir / "list.txt"), "-c", "copy", str(scratch / "silent.tmp.mp4")]); os.replace(scratch / "silent.tmp.mp4", scratch / "silent.mp4")
# audio: each scene = its sentences placed at their start times, padded to scene length
parts = []
for si in range(SCENE_COUNT):
    starts, sents, _ = state_frames(si); ins, fl = [], []
    for k in range(len(sents)):
        ins += ["-i", str(scratch / "voice" / f"s{si}_{k}.mp3")]; fl.append(f"[{k}:a]adelay={int(starts[k]*1000)}:all=1[a{k}]")
    mix = "".join(f"[a{k}]" for k in range(len(sents))) + f"amix=inputs={len(sents)}:normalize=0,apad=whole_dur={scene_lens[si]}[o]" if len(sents) > 1 else f"[a0]apad=whole_dur={scene_lens[si]}[o]"
    wav = scratch / f"aud{si}.wav"
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(fl + [mix]), "-map", "[o]", "-ar", "48000", "-ac", "1", str(wav)]); parts.append(wav)
(scratch / "alist.txt").write_text("".join(f"file '{w}'\n" for w in parts))
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(scratch / "alist.txt"), "-c:a", "aac", "-b:a", "128k", str(scratch / "audio.tmp.m4a")]); os.replace(scratch / "audio.tmp.m4a", scratch / "audio.m4a")
outp = HERE / "balances_tutorial_voiced.mp4"; tmpo = HERE / "out.tmp.mp4"
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", str(scratch / "silent.mp4"), "-i", str(scratch / "audio.m4a"), "-c:v", "copy", "-c:a", "copy", "-shortest", str(tmpo)]); os.replace(tmpo, outp)
print("done", outp)
t0 = 0.0; ch = []
for si, L in enumerate(scene_lens): ch.append((t0, L)); t0 += L
(scratch / "chapters.json").write_text(json.dumps([{"scene": i, "start": round(a, 2), "length": round(l, 2)} for i, (a, l) in enumerate(ch)], indent=1)); print("total %.2fs" % t0)
