"""Expenses tutorial renderer (1280x720, 30 fps, libx264 crf 18, one encoded file per scene,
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
NAMES = ["expenses_list_before", "banking_before", "expense_form", "expense_recorded", "expenses_list_after", "banking_after", "expense_refused", "expense_report", "dashboard"]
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
X0, X1 = 396, 2964
def money(s): return s.split()[-1]
def bal(rows, name): return money([r for r in rows if r.startswith(name)][0])
def pillc(d, cx, y, t, kind="blue"):
    f = F(24, "SemiBold"); fill, fg = {"blue": ("#E3ECFF", NAVY), "amber": ("#FFF4D6", "#7A4B00"), "green": (GREENBG, GREEN), "red": (REDBG, RED)}[kind]
    pill(d, int(cx - (tw(d, t, f) + 32) / 2), y, t, f, fill, fg, 16, 4)

def title_scene(k):
    im, d = bg(NAVY); lg = logo.resize((102, 120), Image.LANCZOS); im.paste(lg, (W // 2 - 51, 100), lg)
    ctext(d, W // 2, 245, "Expenses", F(80, "ExtraBold"), "#FFFFFF")
    ctext(d, W // 2, 360, "in Mega-Net ERP Cloud", F(46, "SemiBold"), "#9EC1FF")
    ctext(d, W // 2, 435, "Record every expense, and see where the money goes.", F(32, "Medium"), "#C9D6F0")
    pill(d, W // 2 - 105, 515, "Quick tutorial", F(32, "Bold"), BLUE, "#FFFFFF", 26, 8); return im
def problem_scene(k):
    im, d = bg(PALE); ctext(d, W // 2, 40, "Sound familiar?", F(56, "ExtraBold"), NAVY)
    items = [("Rent", "#FFE3A3"), ("Fuel", "#FFE3A3"), ("Power", "#FFE3A3"), ("Supplies", "#FFE3A3"), ("Repairs", "#FFE3A3"), ("Transport", "#FFE3A3")]
    for i, (t, c) in enumerate(items):
        x = 110 + (i % 3) * 360; y = 150 + (i // 3) * 140
        rr(d, (x, y, x + 320, y + 110), 14, c, "#E0B34A", 3); ctext(d, x + 160, y + 30, t, F(40, "ExtraBold"), INK)
    if k == 0: ctext(d, W // 2, 470, "Money goes out, week after week...", F(38, "Bold"), NAVY)
    else:
        rr(d, (300, 440, 980, 560), 18, REDBG, "#E58A8A", 3); ctext(d, W // 2, 462, "\"Where did it all go?\"", F(46, "ExtraBold"), RED)
    return im
def record_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        m = place(im, "expenses_list_before", (X0, 90, X1, 1010), 40, 12, 1200); d = ImageDraw.Draw(im); hl(d, m, "new_btn", 6)
        pillc(d, 640, 12 + m[5] + 12, "Expenses > New Expense")
    else:
        fy = BOX["form"]["y"]; m = place(im, "expense_form", (X0, int(fy - 30), X1, int(fy + BOX["form"]["h"] + 30)), 40, 12, 1200); d = ImageDraw.Draw(im)
        if k == 1: hl(d, m, "form_category", 5); hl(d, m, "form_amount", 5)
        else: hl(d, m, "form_paidfrom", 5)
        m2 = place(im, "expense_form", (X0, 90, X1, 585), 40, 12 + m[5] + 40, 1200); d = ImageDraw.Draw(im)
        pillc(d, 640, 12 + m[5] + 8 - 2 if False else 12 + m[5] + 6, "Category, amount and date" if k == 1 else "Paid from: Cash in hand, or a bank account", "blue" if k == 1 else "amber")
    return im
def after_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        m = place(im, "expense_recorded", (X0, 90, X1, 1075), 40, 12, 1200); d = ImageDraw.Draw(im); hl(d, m, "new_row", 4)
        pillc(d, 640, 12 + m[5] + 12, "The new expense is at the top of the list", "green")
    else:
        b0, b1 = LOG["banking_before"], LOG["banking_after"]
        m1 = place(im, "banking_before", (X0, 215, X1, 790), 160, 12, 960); m2 = place(im, "banking_after", (X0, 215, X1, 790), 160, 12 + m1[5] + 44, 960)
        d = ImageDraw.Draw(im); pillc(d, 640, 12 + m1[5] + 6, "Before", "blue"); pillc(d, 640, 12 + m1[5] + 44 + m2[5] + 6, "After:  Cash in hand %s to %s,  Sample Bank Current %s to %s" % (bal(b0, "Cash in hand"), bal(b1, "Cash in hand"), bal(b0, "Sample Bank Current"), bal(b1, "Sample Bank Current")), "green")
    return im
def more_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        m = place(im, "expenses_list_after", (X0, 90, X1, 1140), 40, 12, 1200); d = ImageDraw.Draw(im)
        for n in ("row_a", "row_b", "row_c"): hl(d, m, n, 3)
        pillc(d, 640, 12 + m[5] + 12, "Three more: Supplies, Utilities, Transport", "green")
    elif k == 1:
        fy = BOX["refused_form"]["y"]; m = place(im, "expense_refused", (X0, int(fy - 10), X1, int(fy + BOX["refused_form"]["h"] + 20)), 40, 12, 1200); d = ImageDraw.Draw(im); hl(d, m, "refused_error", 6)
        pillc(d, 640, 12 + m[5] + 12, "An account can't go below zero", "red")
    else:
        m = place(im, "expenses_list_after", (X0, 90, X1, 1140), 40, 12, 1200)
        pillc(ImageDraw.Draw(im), 640, 12 + m[5] + 12, "Saved expenses have no edit or delete button", "amber")
    return im
def report_scene(k):
    im, d = bg("#F4F7FD"); m = place(im, "expense_report", (X0, 490, X1, 1070), 40, 12, 1200); m2 = place(im, "expense_report", (X0, 1170, X1, 1670), 40, 12 + m[5] + 10, 1200); d = ImageDraw.Draw(im)
    hl(d, m, "report_chart", 4) if k == 0 else hl(d, m2, "report_grid", 3)
    pillc(d, 640, 12 + m[5] + 10 + m2[5] + 8, "Biggest first, with a chart" if k == 0 else "Count, share of the total and amount", "blue"); return im
def dash_scene(k):
    im, d = bg("#F4F7FD"); m = place(im, "dashboard", (X0, 240, X1, 740), 140, 12, 1000); m2 = place(im, "dashboard", (X0, 745, X1, 1515), 140, 12 + m[5] + 10, 1000); d = ImageDraw.Draw(im)
    hl(d, m, "dash_profit", 5); hl(d, m2, "dash_recent", 3)
    pillc(d, 640, 12 + m[5] + 10 + m2[5] + 8, "Profit Summary: income and expenses. Below: the latest expenses", "blue"); return im
def close_scene(k):
    im, d = bg(NAVY); ctext(d, W // 2, 28, "What you get", F(52, "ExtraBold"), "#FFFFFF")
    items = ["Record an expense in seconds", "Category and payment account on every one", "The balance of that account goes down", "A report by category, with a chart", "Expenses beside income on the dashboard"]
    for i, t in enumerate(items):
        y = 120 + i * 62; rr(d, (150, y, 1130, y + 50), 14, "#16315F", "#2F4F86", 2); d.text((176, y + 7), "\u2713", font=FM(28), fill="#7FE3A6"); d.text((226, y + 8), t, font=F(27, "SemiBold"), fill="#FFFFFF")
    rr(d, (W // 2 - 400, 450, W // 2 + 400, 550), 28, BLUE); ctext(d, W // 2, 471, "meganetsoftware.com.ng", F(54, "ExtraBold"), "#FFFFFF"); return im
BUILD = [title_scene, problem_scene, record_scene, after_scene, more_scene, report_scene, dash_scene, close_scene]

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
outp = HERE / "expenses_tutorial_voiced.mp4"; tmpo = HERE / "out.tmp.mp4"
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", str(scratch / "silent.mp4"), "-i", str(scratch / "audio.m4a"), "-c:v", "copy", "-c:a", "copy", "-shortest", str(tmpo)]); os.replace(tmpo, outp)
print("done", outp)
t0 = 0.0; ch = []
for si, L in enumerate(scene_lens): ch.append((t0, L)); t0 += L
(scratch / "chapters.json").write_text(json.dumps([{"scene": i, "start": round(a, 2), "length": round(l, 2)} for i, (a, l) in enumerate(ch)], indent=1)); print("total %.2fs" % t0)
