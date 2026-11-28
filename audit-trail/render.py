"""Audit Trail tutorial renderer (1280x720, 30 fps, libx264 crf 18, one encoded file per scene,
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

import datetime as dt
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
def FM(sz): return ImageFont.truetype(MONO, sz)
users2x = Image.open(S / "users.png").convert("RGB")
EV = json.loads((S / "api_evidence.json").read_text())
ROWS = list(EV["owner_list"]["results"])  # newest first, exactly as the API returns them
LABEL = {"organization.created": "Business account created", "user.added": "User added", "login": "Signed in", "login.failed": "Failed sign-in",
         "settings.updated": "Settings changed", "user.updated": "User role or status changed", "customer.created": "Customer added",
         "customer.updated": "Customer changed", "employee.created": "Employee added", "pay_setup.created": "Pay set up for an employee",
         "payroll_rule_set.updated": "Payroll rules changed", "settings.time_owner_self_approval_changed": "Owner self-approval changed"}
def when(iso): d = dt.datetime.fromisoformat(iso.replace("Z", "+00:00")); return d.strftime("%b %d, %H:%M")
def who(r): return r["actor_email"] or "Not signed in"
def rec(r): return (r["object_type"] + " #" + r["object_id"]) if r["object_type"] else "-"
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


def table(im, d, rows, x, y, hl=None, rowh=50, fs=24):
    cols = [("When", 0, 190), ("Who", 190, 330), ("What", 520, 380), ("Record", 900, 270)]
    w = 1170; rr(d, (x, y, x + w, y + 46), 10, NAVY)
    for n, off, cw in cols: d.text((x + off + 16, y + 8), n, font=F(24, "Bold"), fill="#FFFFFF")
    for i, r in enumerate(rows):
        yy = y + 46 + i * rowh; on = (hl == i)
        d.rectangle((x, yy, x + w, yy + rowh), fill="#FFF4D6" if on else (CARD if i % 2 == 0 else "#F3F7FE"), outline="#D5E2F7")
        vals = [when(r["created_at"]), who(r), LABEL.get(r["action"], r["action"]), rec(r)]
        for (n, off, cw), v in zip(cols, vals):
            f = F(22, "SemiBold" if n == "What" else "Medium")
            assert tw(d, v, f) <= cw - 20, (v, tw(d, v, f), cw)
            d.text((x + off + 16, yy + (rowh - f.size) // 2 - 2), v, font=f, fill=INK)
    if hl is not None: rr(d, (x - 3, y + 46 + hl * rowh - 3, x + w + 3, y + 46 + (hl + 1) * rowh + 3), 6, None, ORANGE, 4)
    return y + 46 + len(rows) * rowh
def title_scene(k):
    im, d = bg(NAVY); lg = logo.resize((102, 120), Image.LANCZOS); im.paste(lg, (W // 2 - 51, 120), lg)
    ctext(d, W // 2, 270, "Audit Trail", F(100, "ExtraBold"), "#FFFFFF")
    ctext(d, W // 2, 400, "in Mega-Net ERP Cloud", F(46, "SemiBold"), "#9EC1FF")
    pill(d, W // 2 - 105, 485, "Quick tutorial", F(32, "Bold"), BLUE, "#FFFFFF", 26, 8); return im
def problem_scene(k):
    im, d = bg(PALE); ctext(d, W // 2, 50, "Something changed. Who did it?", F(56, "ExtraBold"), NAVY)
    items = [("A price changed", "1"), ("A user's role changed", "2"), ("Nobody knows who", "?")]
    for i, (t, g) in enumerate(items):
        x = 60 + i * 400; rr(d, (x, 170, x + 360, 500), 22, CARD, "#C9DCF6", 3)
        d.ellipse((x + 130, 205, x + 230, 305), fill=BLUE if i != 2 else "#B42328"); ctext(d, x + 180, 214, g, F(76, "ExtraBold"), "#FFFFFF")
        for j, ln in enumerate(wrap(d, t, F(38, "ExtraBold"), 310)): ctext(d, x + 180, 340 + j * 50, ln, F(38, "ExtraBold"), INK)
    return im
def where_scene(k):
    im, d = bg("#F4F7FD"); demo_chip(d)
    if k == 0:
        ctext(d, W // 2, 26, "The Audit Trail: key actions, kept on record", F(40, "ExtraBold"), NAVY)
        table(im, d, ROWS[:8], 55, 90, None, 56, 24)
    elif k == 1:
        ctext(d, W // 2, 26, "Who can open the Audit Trail", F(44, "ExtraBold"), NAVY)
        roles = [("Owner", True), ("Admin", True), ("Staff", False), ("Accountant", False), ("Sales, Purchasing, Inventory, HR roles", False)]
        for i, (n, ok_) in enumerate(roles):
            y = 100 + i * 78; rr(d, (90, y, 700, y + 66), 14, "#E3F6EA" if ok_ else "#FDECEC", "#9BD3AE" if ok_ else "#EBB0B0", 3)
            f = F(30, "Bold")
            while tw(d, n, f) > 440: f = F(f.size - 1, "Bold")
            d.text((116, y + 14), n, font=f, fill=INK); d.text((560, y + 12), "Can open" if ok_ else "Refused", font=F(28, "ExtraBold"), fill="#14783C" if ok_ else "#B42328")
        rr(d, (740, 100, 1200, 330), 18, "#0F1B33"); d.text((764, 118), "What a refused role gets", font=F(24, "Bold"), fill="#9EC1FF")
        msg = EV["staff_list_body"]["error"]["message"]
        d.text((764, 168), "Status 403", font=FM(30), fill="#FFB4B4")
        for j, ln in enumerate(wrap(d, '"' + msg + '"', F(26, "Medium"), 410)): d.text((764, 228 + j * 38), ln, font=F(26, "Medium"), fill="#FFFFFF")
    else:
        ctext(d, W // 2, 22, "Today: read through the API, not an app menu", F(40, "ExtraBold"), NAVY)
        sb = users2x.crop((0, int(790 * 1.44), int(366 * 1.44), int(970 * 1.44))); sb = sb.resize((int(sb.width * 1.0), int(sb.height * 1.0)), Image.LANCZOS)
        im.paste(sb, (70, 130)); rr(d, (70, 130, 70 + sb.width, 130 + sb.height), 8, None, "#BFD0F2", 2)
        d.text((70, 135 + sb.height), "The real Administration menu in the app:", font=F(24, "SemiBold"), fill=MUTED)
        d.text((70, 170 + sb.height), "Users and Business Settings. No Audit Trail entry yet.", font=F(24, "SemiBold"), fill=MUTED)
        rr(d, (640, 130, 1210, 400), 18, "#0F1B33"); d.text((666, 150), "Where the trail is read today", font=F(24, "Bold"), fill="#9EC1FF")
        d.text((666, 210), "GET /api/v1/audit-logs/", font=FM(28), fill="#FFFFFF")
        d.text((666, 262), "GET /api/v1/audit-logs/<id>/", font=FM(28), fill="#FFFFFF")
        d.text((666, 330), "Read-only. Owner or Admin sign-in needed.", font=F(24, "Medium"), fill="#C9D6F0")
    return im
def entry_scene(k):
    im, d = bg("#F4F7FD"); demo_chip(d)
    if k == 0:
        r = [x for x in ROWS if x["action"] == "user.updated"][0]
        ctext(d, W // 2, 24, "One entry, four answers", F(44, "ExtraBold"), NAVY)
        ans = [("Who", who(r)), ("What", LABEL[r["action"]] + " (now: " + r["metadata"]["role"].capitalize() + ")"), ("When", when(r["created_at"]) + ", 2026"), ("Which record", rec(r) + " (a user's membership)")]
        for i, (a, v) in enumerate(ans):
            y = 100 + i * 108; rr(d, (90, y, 1190, y + 92), 18, CARD, "#C9DCF6", 3)
            pill(d, 112, y + 20, a, F(28, "ExtraBold"), BLUE, "#FFFFFF", 20, 6)
            f = F(34, "Bold")
            while tw(d, v, f) > 780: f = F(f.size - 1, "Bold")
            d.text((400, y + 22), v, font=f, fill=INK)
    else:
        ctext(d, W // 2, 26, "What is recorded", F(44, "ExtraBold"), NAVY)
        chips = ["Sign-ins and failed sign-ins", "New users and role changes", "Business settings", "Customers", "Invoices and quotations", "Payroll"]
        for i, t in enumerate(chips):
            x = 90 + (i % 2) * 560; y = 120 + (i // 2) * 130; rr(d, (x, y, x + 520, y + 100), 20, CARD, "#C9DCF6", 3)
            f = F(32, "Bold")
            while tw(d, t, f) > 470: f = F(f.size - 1, "Bold")
            d.text((x + 28, y + 30), t, font=f, fill=INK)
        d.text((90, 520), "Not every action in the app is logged: only the key ones.", font=F(26, "SemiBold"), fill=MUTED)
    return im
def detail_scene(k):
    im, d = bg("#F4F7FD"); demo_chip(d)
    if k == 0:
        ctext(d, W // 2, 24, "Newest entries come first", F(44, "ExtraBold"), NAVY)
        table(im, d, ROWS[:8], 55, 96, 0, 56, 24)
    elif k == 1:
        ctext(d, W // 2, 24, "Some changes keep the before and after", F(42, "ExtraBold"), NAVY)
        rs = [x for x in ROWS if x["action"] == "payroll_rule_set.updated"][0]; ch = rs["metadata"]["changes"]["employee_pension_percent"]
        so = [x for x in ROWS if x["action"] == "settings.time_owner_self_approval_changed"][0]["metadata"]
        cards = [("Payroll rules changed", "Employee pension percent", ch[0], ch[1], when(rs["created_at"])),
                 ("Owner self-approval setting changed", "Owner may approve own time", str(so["from"]).lower(), str(so["to"]).lower(), when([x for x in ROWS if x["action"] == "settings.time_owner_self_approval_changed"][0]["created_at"]))]
        for i, (t, fld, a, b, tm) in enumerate(cards):
            y = 100 + i * 210; rr(d, (90, y, 1190, y + 190), 20, CARD, "#C9DCF6", 3)
            d.text((120, y + 16), t, font=F(32, "ExtraBold"), fill=NAVY); d.text((120, y + 62), fld + "  -  " + tm + ", " + EV["owner_list"]["results"][0]["created_at"][:4], font=F(24, "Medium"), fill=MUTED)
            rr(d, (120, y + 108, 420, y + 172), 12, "#FDECEC", "#EBB0B0", 2); d.text((140, y + 120), "Before: " + a, font=F(30, "Bold"), fill="#B42328")
            d.text((450, y + 116), "->", font=F(40, "ExtraBold"), fill=BLUE)
            rr(d, (520, y + 108, 820, y + 172), 12, "#E3F6EA", "#9BD3AE", 2); d.text((540, y + 120), "After: " + b, font=F(30, "Bold"), fill="#14783C")
        d.text((90, 535), "Other settings entries list which fields changed, not the values.", font=F(24, "SemiBold"), fill=MUTED)
    else:
        ctext(d, W // 2, 24, "Payroll entries: the person, never the salary", F(40, "ExtraBold"), NAVY)
        pr = [x for x in ROWS if x["action"] == "pay_setup.created"][0]
        rr(d, (140, 120, 1140, 420), 20, "#0F1B33")
        d.text((176, 142), "A real Audit Trail entry (demo data)", font=F(24, "Bold"), fill="#9EC1FF")
        lines = [f'"action":      "{pr["action"]}"', f'"actor_email": "{pr["actor_email"]}"', f'"object_type": "{pr["object_type"]}"', f'"created_at":   "{pr["created_at"]}"', f'"metadata":    {json.dumps(pr["metadata"])}']
        for j, ln in enumerate(lines): d.text((176, 196 + j * 42), ln, font=FM(25), fill="#FFFFFF")
        d.text((176, 440), "No salary amount appears anywhere in the entry.", font=F(28, "Bold"), fill=INK)
    return im
def protect_scene(k):
    im, d = bg(PALE)
    if k == 0:
        ctext(d, W // 2, 60, "No quiet rewrites", F(72, "ExtraBold"), NAVY)
        rr(d, (200, 230, 1080, 440), 24, CARD, "#C9DCF6", 3)
        for j, ln in enumerate(["Entries are added by the system as actions happen.", "The app lets you read them. Nothing more."]): ctext(d, W // 2, 270 + j * 62, ln, F(36, "Bold"), INK)
    else:
        d = ImageDraw.Draw(im); demo_chip(d); ctext(d, W // 2, 22, "We tried to change a real entry (as the Owner)", F(40, "ExtraBold"), NAVY)
        tries = [("Edit part of an entry", "PATCH", EV["owner_patch"][0]), ("Replace an entry", "PUT", EV["owner_put"][0]), ("Delete an entry", "DELETE", EV["owner_delete"][0]), ("Add a forged entry", "POST", EV["owner_post"][0])]
        for i, (t, m, c) in enumerate(tries):
            y = 100 + i * 84; rr(d, (110, y, 1170, y + 72), 14, CARD, "#C9DCF6", 3)
            d.text((136, y + 16), t, font=F(30, "Bold"), fill=INK); d.text((620, y + 18), m, font=FM(28), fill=MUTED)
            pill(d, 800, y + 10, f"{c} Not allowed", F(28, "ExtraBold"), "#B42328", "#FFFFFF", 18, 6)
        d.text((110, 450), f"Entries before and after the attempts: {EV['owner_list']['count']} and {EV['after_attempts_count']}.", font=F(26, "SemiBold"), fill=INK)
        d.text((110, 490), "Protection is in the app and its API. Not a claim about direct database access.", font=F(24, "SemiBold"), fill=MUTED)
    return im
def close_scene(k):
    im, d = bg(NAVY); lg = logo.resize((85, 100), Image.LANCZOS); im.paste(lg, (W // 2 - 42, 90), lg)
    ctext(d, W // 2, 215, "Audit Trail", F(88, "ExtraBold"), "#FFFFFF")
    ctext(d, W // 2, 330, "One record everyone can trust", F(44, "SemiBold"), "#9EC1FF")
    rr(d, (W // 2 - 400, 420, W // 2 + 400, 530), 28, BLUE); ctext(d, W // 2, 446, "meganetsoftware.com.ng", F(54, "ExtraBold"), "#FFFFFF"); return im
BUILD = [title_scene, problem_scene, where_scene, entry_scene, detail_scene, protect_scene, close_scene]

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
outp = HERE / "audit_trail_tutorial_voiced.mp4"; tmpo = HERE / "out.tmp.mp4"
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", str(scratch / "silent.mp4"), "-i", str(scratch / "audio.m4a"), "-c:v", "copy", "-c:a", "copy", "-shortest", str(tmpo)]); os.replace(tmpo, outp)
print("done", outp)
