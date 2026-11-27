"""Business Sentinel tutorial renderer (1280x720, 30 fps, libx264 crf 18, one encoded file per scene,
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
sent2x = Image.open(S / "sentinel.png").convert("RGB"); dash2x = Image.open(S / "dashboard.png").convert("RGB"); asst2x = Image.open(S / "assistant.png").convert("RGB")
BOX = json.loads((S / 'boxes.json').read_text())
def cb(k, l=8, t=6, r=8, b=6, ph=None):
    q = BOX[k]; return (int((q['x'] - l) * 2), int((q['y'] - t) * 2), int((q['x'] + q['width'] + r) * 2), int((q['y'] + q['height'] + b) * 2))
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
def demo_chip(d): pill(d, 1110, 14, "Demo data", F(20, "SemiBold"), "#FFF4D6", "#7A4B00", 12, 4)

def caption(im, text):
    d = ImageDraw.Draw(im); f = F(40, "Bold")
    while tw(d, text, f) > 1120: f = F(f.size - 2, "Bold")
    w = tw(d, text, f) + 64; x = (W - w) / 2; y0 = 626
    rr(d, (x, y0, x + w, y0 + 70), 18, "#FFFFFF", "#9FB6E3", 3); d.text((x + 32, y0 + 10), text, font=f, fill=INK)

def title_scene(k):
    im, d = bg(NAVY); lg = logo.resize((102, 120), Image.LANCZOS); im.paste(lg, (W // 2 - 51, 120), lg)
    ctext(d, W // 2, 270, "Business Sentinel", F(92, "ExtraBold"), "#FFFFFF")
    ctext(d, W // 2, 395, "in Mega-Net ERP Cloud", F(46, "SemiBold"), "#9EC1FF")
    pill(d, W // 2 - 105, 480, "Quick tutorial", F(32, "Bold"), BLUE, "#FFFFFF", 26, 8); return im
def problem_scene(k):
    im, d = bg(PALE); ctext(d, W // 2, 50, "Problems found too late", F(60, "ExtraBold"), NAVY)
    items = [("A payment nobody chased", "$"), ("Cash with no record", "?"), ("Stock quietly gone", "!")]
    for i, (t, g) in enumerate(items):
        x = 60 + i * 400; rr(d, (x, 170, x + 360, 500), 22, CARD, "#C9DCF6", 3)
        d.ellipse((x + 130, 205, x + 230, 305), fill=BLUE if i != 2 else "#B42328")
        if g == "$": d.ellipse((x + 148, 223, x + 212, 287), outline="#FFFFFF", width=7); d.line((x + 180, 255, x + 180, 233), fill="#FFFFFF", width=7); d.line((x + 180, 255, x + 198, 266), fill="#FFFFFF", width=7)
        else: ctext(d, x + 180, 214, g, F(76, "ExtraBold"), "#FFFFFF")
        for j, ln in enumerate(wrap(d, t, F(38, "ExtraBold"), 310)): ctext(d, x + 180, 340 + j * 50, ln, F(38, "ExtraBold"), INK)
    return im
CHECKS = ["Cash or bank movement with no matching record", "Credit sale with no invoice or receipt",
          "Unusually large or rare entries in your books", "Overdue customer who has never paid", "Stock that dropped with no record"]
def watch_scene(k):
    im, d = bg(PALE); ctext(d, W // 2, 22, "What Business Sentinel checks", F(52, "ExtraBold"), NAVY)
    for i, t in enumerate(CHECKS):
        y = 110 + i * 100; on = (k == i + 1)
        rr(d, (80, y, 1200, y + 84), 18, BLUE if on else CARD, "#C9DCF6" if not on else BLUE, 3)
        d.ellipse((100, y + 14, 156, y + 70), fill="#FFFFFF" if on else BLUE); ctext(d, 128, y + 20, str(i + 1), F(36, "ExtraBold"), BLUE if on else "#FFFFFF")
        d.text((184, y + 20), t, font=F(38, "Bold"), fill="#FFFFFF" if on else INK)
    return im
def alert_scene(k):
    im, d = bg("#F4F7FD"); demo_chip(d)
    if k == 0:
        hb = cb("header"); x, y, w, h = paste_crop(im, sent2x, hb, 90, 20, 1000); d = ImageDraw.Draw(im); s = w / (hb[2] - hb[0])
        q = BOX["runScan"]; rr(d, (x + (q["x"] * 2 - hb[0]) * s - 8, y + (q["y"] * 2 - hb[1]) * s - 8, x + ((q["x"] + q["width"]) * 2 - hb[0]) * s + 8, y + ((q["y"] + q["height"]) * 2 - hb[1]) * s + 8), 10, None, ORANGE, 5)
        g = BOX["grid"]; paste_crop(im, sent2x, (hb[0], int((g["y"] - 4) * 2), hb[2], int((g["y"] + 238) * 2)), 90, 20 + h + 12, 1000)
    else:
        ctext(d, W // 2, 110, "On your dashboard", F(44, "ExtraBold"), NAVY)
        ab = cb("alertsCard"); x, y, w, h = paste_crop(im, dash2x, ab, 50, 200, 1180); d = ImageDraw.Draw(im); s = w / (ab[2] - ab[0])
        q = BOX["sentinelAlert"]; rr(d, (x + (q["x"] * 2 - ab[0]) * s - 4, y + (q["y"] * 2 - ab[1]) * s - 4, x + ((q["x"] + q["width"]) * 2 - ab[0]) * s + 4, y + ((q["y"] + q["height"]) * 2 - ab[1]) * s + 4), 8, None, ORANGE, 5)
    return im
def assist_scene(k):
    im, d = bg("#F4F7FD"); demo_chip(d)
    fb = cb("form"); x, y, w, h = paste_crop(im, asst2x, fb, 90, 20, 1000)
    ab = cb("answer"); x2, y2, w2, h2 = paste_crop(im, asst2x, ab, 90, 20 + h + 12, 1000); d = ImageDraw.Draw(im)
    rr(d, (x2 - 6, y2 - 6, x2 + w2 + 6, y2 + h2 + 6), 10, None, ORANGE, 5); return im
def act_scene(k):
    im, d = bg(PALE); demo_chip(d); ctext(d, W // 2, 36, "How to act on an alert", F(54, "ExtraBold"), NAVY)
    titles = ["1  Read the alert", "2  Chase it or fix it", "3  Dismiss it"]
    for i, t in enumerate(titles):
        x = 50 + i * 410; on = (k == 0 and i < 2) or (k == 1 and i == 2)
        rr(d, (x, 130, x + 380, 530), 22, CARD, BLUE if on else "#C9DCF6", 6 if on else 3); d.text((x + 24, 150), t, font=F(36, "ExtraBold"), fill=BLUE)
        if i == 0:
            pill(d, x + 24, 215, "Critical", F(26, "Bold"), "#B42328", "#FFFFFF", 16, 5)
            for j, ln in enumerate(wrap(d, "Sample Customer A Ltd owes 480000.00, overdue 74 days, with no payment ever recorded.", F(27, "SemiBold"), 330)): d.text((x + 24, 275 + j * 38), ln, font=F(27, "SemiBold"), fill=INK)
        if i == 1:
            for j, ln in enumerate(["Call the customer", "or", "correct the record"]): d.text((x + 24, 230 + j * 60), ln, font=F(38, "Bold"), fill=INK if ln != "or" else MUTED)
        if i == 2:
            c = sent2x.crop(cb('dismiss', 6, 6, 6, 6)); c = c.resize((int(c.width * 2.2), int(c.height * 2.2)), Image.LANCZOS); im.paste(c, (x + (380 - c.width) // 2, 235))
            for j, ln in enumerate(["It stays dismissed", "on the next scan."]): d.text((x + 24, 380 + j * 42), ln, font=F(30, "Bold"), fill=INK)
    return im
def close_scene(k):
    im, d = bg(NAVY); lg = logo.resize((85, 100), Image.LANCZOS); im.paste(lg, (W // 2 - 42, 90), lg)
    ctext(d, W // 2, 215, "Business Sentinel", F(80, "ExtraBold"), "#FFFFFF")
    ctext(d, W // 2, 320, "Spot problems sooner", F(46, "SemiBold"), "#9EC1FF")
    rr(d, (W // 2 - 400, 410, W // 2 + 400, 520), 28, BLUE); ctext(d, W // 2, 436, "meganetsoftware.com.ng", F(54, "ExtraBold"), "#FFFFFF"); return im
BUILD = [title_scene, problem_scene, watch_scene, alert_scene, assist_scene, act_scene, close_scene]

def state_frames(si):
    sents = T[si]["sentences"]; starts, t = [], LEAD
    for s in sents: starts.append(t); t += s["dur"] + GAP
    return starts, sents, t - GAP
def base_for(si, k, text):
    im = BUILD[si](k); caption(im, text); return im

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
outp = HERE / "business_sentinel_tutorial_voiced.mp4"; tmpo = HERE / "out.tmp.mp4"
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", str(scratch / "silent.mp4"), "-i", str(scratch / "audio.m4a"), "-c:v", "copy", "-c:a", "copy", "-shortest", str(tmpo)]); os.replace(tmpo, outp)
print("done", outp)
