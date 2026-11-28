"""Data Import & Export tutorial renderer (1280x720, 30 fps, libx264 crf 18, one encoded file per scene,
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
def demo_chip(d): pill(d, 1110, 14, "Demo data", F(20, "SemiBold"), "#FFF4D6", "#7A4B00", 12, 4)

def caption(im, text):
    d = ImageDraw.Draw(im); f = F(40, "Bold")
    while tw(d, text, f) > 1120: f = F(f.size - 2, "Bold")
    w = tw(d, text, f) + 64; x = (W - w) / 2; y0 = 626
    rr(d, (x, y0, x + w, y0 + 70), 18, "#FFFFFF", "#9FB6E3", 3); d.text((x + 32, y0 + 10), text, font=f, fill=INK)



import csv, io
BOX = json.loads((S / "boxes.json").read_text())
IMG = {n: Image.open(S / f"{n}.png").convert("RGB") for n in ["customers_empty", "import_errors", "import_preview", "import_done", "customers_list", "products_list"]}
EVD = HERE / "evidence"; FILES = HERE / "files"
def hl(d, m, k, pad=8):
    b = BOX[k]; x0, y0, sc, ox, oy = m
    d.rounded_rectangle((ox + (b["x"] - x0) * sc - pad, oy + (b["y"] - y0) * sc - pad, ox + (b["x"] + b["w"] - x0) * sc + pad, oy + (b["y"] + b["h"] - y0) * sc + pad), 8, outline=ORANGE, width=5)
def shot(im, name, crop, region=(0, 0, 1280, 618)):
    src = IMG[name].crop(crop); rx, ry, rw, rh = region
    sc = min(rw / src.width, rh / src.height); w, h = round(src.width * sc), round(src.height * sc)
    ox, oy = rx + (rw - w) // 2, ry + (rh - h) // 2 + 4
    im.paste(src.resize((w, h), Image.LANCZOS), (ox, oy)); d = ImageDraw.Draw(im); rr(d, (ox, oy, ox + w, oy + h), 0, None, "#BFD0F2", 2)
    return (crop[0], crop[1], sc, ox, oy)
def read_csv(p): return list(csv.reader(io.StringIO((p).read_text(encoding="utf-8-sig"))))
def title_scene(k):
    im, d = bg(NAVY); lg = logo.resize((102, 120), Image.LANCZOS); im.paste(lg, (W // 2 - 51, 100), lg)
    ctext(d, W // 2, 245, "Data Import & Export", F(86, "ExtraBold"), "#FFFFFF")
    ctext(d, W // 2, 365, "in Mega-Net ERP Cloud", F(46, "SemiBold"), "#9EC1FF")
    ctext(d, W // 2, 440, "Bring your data in from Excel. Take your lists out.", F(34, "Medium"), "#C9D6F0")
    pill(d, W // 2 - 105, 515, "Quick tutorial", F(32, "Bold"), BLUE, "#FFFFFF", 26, 8); return im
def problem_scene(k):
    im, d = bg(PALE); ctext(d, W // 2, 40, "Your data lives in Excel", F(56, "ExtraBold"), NAVY)
    for i, (t, sub) in enumerate([("Customers", "names, phones, emails"), ("Suppliers", "contacts and addresses"), ("Products", "items and prices")]):
        x = 60 + i * 400; rr(d, (x, 140, x + 360, 440), 18, CARD, "#C9DCF6", 3)
        rr(d, (x, 140, x + 360, 190), 18, "#1F7A44"); d.text((x + 20, 148), t + ".xlsx", font=F(28, "Bold"), fill="#FFFFFF")
        for r in range(5):
            for c in range(3): d.rectangle((x + 20 + c * 106, 205 + r * 36, x + 20 + (c + 1) * 106, 205 + (r + 1) * 36), outline="#CFE3D6", fill="#F6FBF8" if r else "#E3F2E8")
        d.text((x + 20, 392), sub, font=F(22, "Medium"), fill=MUTED)
    if k == 1:
        rr(d, (200, 480, 1080, 570), 20, "#FDECEC", "#EBB0B0", 3); ctext(d, W // 2, 497, "Starting again by hand: weeks of typing", F(38, "ExtraBold"), "#B42328")
    return im
def prepare_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        m = shot(im, "customers_empty", (528, 90, 3000, 700), (0, 0, 1280, 330)); d = ImageDraw.Draw(im); hl(d, m, "download_template")
        pill(d, 24, 14, "Real screen: Customers page", F(20, "SemiBold"), "#E3ECFF", NAVY, 14, 3)
        d.text((60, 352), "The template's columns (from the downloaded file):", font=F(26, "ExtraBold"), fill=NAVY)
        hdr = (EVD / "customers-template-downloaded.csv").read_text(encoding="utf-8-sig").splitlines()[0].split(",")
        x, y = 60, 400
        for h in hdr:
            f3 = FM(24); w = tw(d, h, f3) + 36
            if x + w > 1230: x, y = 60, y + 62
            rr(d, (x, y, x + w, y + 48), 12, CARD, "#9FB6E3", 2); d.text((x + 18, y + 9), h, font=f3, fill=INK); x += w + 14
        d.text((60, y + 70), "name is required. Every other column is optional.", font=F(24, "SemiBold"), fill=MUTED)
    else:
        ctext(d, W // 2, 14, "A CSV file: one row per customer", F(38, "ExtraBold"), NAVY)
        rows = read_csv(FILES / "customers_fixed.csv")[:6]; f = 19
        while True:
            fn = F(f, "Medium"); cw = [max(tw(d, r[i], F(f, "Bold") if j == 0 else fn) for j, r in enumerate(rows)) + 24 for i in range(len(rows[0]))]
            if sum(cw) <= 1190: break
            f -= 1
        x0 = (W - sum(cw)) // 2; y = 70
        for j, r in enumerate(rows):
            x = x0
            for i, c in enumerate(r):
                d.rectangle((x, y, x + cw[i], y + 38), fill="#E3F2E8" if j == 0 else CARD, outline="#CFE3D6"); d.text((x + 12, y + 8), c, font=F(f, "Bold") if j == 0 else fn, fill=INK); x += cw[i]
            y += 38
        d.text((x0, y + 8), "customers.csv: save your Excel sheet as CSV", font=F(22, "SemiBold"), fill=MUTED)
        for i, (t, ok_) in enumerate([("Customers", True), ("Suppliers", True), ("Products & Services", True), ("Sales and other transactions", False)]):
            xx = 60 + i * 300; yy = 400; rr(d, (xx, yy, xx + 280, yy + 110), 16, "#E3F6EA" if ok_ else "#FDECEC", "#9BD3AE" if ok_ else "#EBB0B0", 3)
            f2 = F(26, "ExtraBold")
            while tw(d, t, f2) > 250: f2 = F(f2.size - 1, "ExtraBold")
            d.text((xx + 16, yy + 16), t, font=f2, fill=INK); d.text((xx + 16, yy + 62), "Can import" if ok_ else "Not importable", font=F(24, "Bold"), fill="#14783C" if ok_ else "#B42328")
    return im
def check_scene(k):
    im, d = bg("#F4F7FD")
    m = shot(im, "import_errors", (560, 440, 2960, 1300)); d = ImageDraw.Draw(im)
    if k == 0: hl(d, m, "panel_intro")
    else: hl(d, m, "errors_summary"); hl(d, m, "errors_list")
    return im
def fix_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        m = shot(im, "import_preview", (560, 440, 2960, 1740)); d = ImageDraw.Draw(im); hl(d, m, "preview_table", 4)
    else:
        m = shot(im, "import_done", (528, 100, 3000, 960)); d = ImageDraw.Draw(im); hl(d, m, "imported_msg")
    return im
def list_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0: shot(im, "customers_list", (0, 0, 3000, 1460))
    else: shot(im, "products_list", (528, 0, 3000, 1250))
    return im
def export_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        ctext(d, W // 2, 14, "Export CSV: the file you get", F(38, "ExtraBold"), NAVY)
        lines = (EVD / "customers-export-downloaded.csv").read_text(encoding="utf-8-sig").splitlines()[:7]
        rr(d, (50, 70, 1230, 540), 16, "#0F1B33"); rr(d, (50, 70, 1230, 112), 16, "#24365A")
        d.text((72, 78), "customers-2026-11-28.csv  (real file, downloaded from the Customers page)", font=F(21, "SemiBold"), fill="#C9D6F0")
        fm = FM(17)
        for j, ln in enumerate(lines):
            assert tw(d, ln, fm) <= 1140, (ln, tw(d, ln, fm))
            d.text((72, 128 + j * 40), ln, font=fm, fill="#9EC1FF" if j == 0 else "#FFFFFF")
        d.text((72, 128 + 7 * 40 + 10), "... all 8 customers, UTF-8 with a byte-order mark so Excel reads it correctly", font=F(21, "Medium"), fill="#C9D6F0")
    else:
        ctext(d, W // 2, 22, "What can be taken out", F(42, "ExtraBold"), NAVY)
        cards = [("CSV list export", "Customers, Suppliers, Products & Services", "Export CSV button on each list page", "#E3F6EA", "#9BD3AE", "#14783C"),
                 ("PDF download", "Invoices, Quotations, Receipts", "Download PDF button on each document", "#E3F6EA", "#9BD3AE", "#14783C"),
                 ("Reports", "Profit & Loss, Sales, Inventory and others", "No file export today: view on screen", "#FFF4D6", "#F0D28A", "#7A4B00")]
        for i, (t, sub, btn, bgc, oc, fc) in enumerate(cards):
            y = 95 + i * 150; rr(d, (80, y, 1200, y + 130), 18, bgc, oc, 3)
            d.text((110, y + 14), t, font=F(34, "ExtraBold"), fill=fc); d.text((110, y + 62), sub, font=F(26, "SemiBold"), fill=INK); d.text((110, y + 96), btn, font=F(22, "Medium"), fill=MUTED)
    return im
def close_scene(k):
    if k == 0:
        im, d = bg(PALE); ctext(d, W // 2, 40, "Who sees Import and Export", F(48, "ExtraBold"), NAVY)
        for i, (t, flag) in enumerate([("Customers", "can_manage_customers"), ("Suppliers", "can_manage_suppliers"), ("Products & Services", "can_manage_inventory")]):
            y = 140 + i * 110; rr(d, (130, y, 1150, y + 92), 16, CARD, "#C9DCF6", 3); d.text((160, y + 24), t, font=F(34, "ExtraBold"), fill=INK); d.text((560, y + 28), "needs role setting:", font=F(24, "Medium"), fill=MUTED); d.text((800, y + 28), flag, font=FM(24), fill=NAVY)
        d.text((130, 490), "Other roles do not see the buttons, and the system refuses their requests.", font=F(26, "SemiBold"), fill=INK)
        return im
    im, d = bg(NAVY); lg = logo.resize((85, 100), Image.LANCZOS); im.paste(lg, (W // 2 - 42, 90), lg)
    ctext(d, W // 2, 215, "Data Import & Export", F(80, "ExtraBold"), "#FFFFFF"); ctext(d, W // 2, 320, "Bring your data in. Take your lists out.", F(42, "SemiBold"), "#9EC1FF")
    rr(d, (W // 2 - 400, 420, W // 2 + 400, 530), 28, BLUE); ctext(d, W // 2, 446, "meganetsoftware.com.ng", F(54, "ExtraBold"), "#FFFFFF"); return im
BUILD = [title_scene, problem_scene, prepare_scene, check_scene, fix_scene, list_scene, export_scene, close_scene]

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
outp = HERE / "data_import_export_tutorial_voiced.mp4"; tmpo = HERE / "out.tmp.mp4"
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", str(scratch / "silent.mp4"), "-i", str(scratch / "audio.m4a"), "-c:v", "copy", "-c:a", "copy", "-shortest", str(tmpo)]); os.replace(tmpo, outp)
print("done", outp)
