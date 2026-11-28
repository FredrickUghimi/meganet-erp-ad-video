"""Users, roles and permissions tutorial renderer (1280x720, 30 fps, libx264 crf 18, one encoded file per scene,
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
PROBE = json.loads((HERE / "evidence" / "api_probe.json").read_text())
NAMES = ["users_list", "new_user_form", "new_user_roles", "user_added", "cashier_dashboard", "cashier_menu_collapsed", "owner_menu_collapsed", "cashier_forbidden", "user_deactivated", "admin_users"]
IMG = {n: Image.open(S / f"{n}.png").convert("RGB") for n in NAMES}
GREEN, GREENBG, RED, REDBG = "#14783C", "#E3F6EA", "#B42328", "#FDECEC"
from PIL import ImageFilter
def place(im, name, crop, x, y, width, blur=None):
    """paste a crop of a real screenshot at (x,y) scaled to width; returns the mapping used by hl(). blur = list of boxes (full-res coords) to blur."""
    src = IMG[name].copy()
    for b in blur or []:
        bb = (int(b["x"]) - 4, int(b["y"]) - 4, int(b["x"] + b["w"]) + 4, int(b["y"] + b["h"]) + 4); src.paste(src.crop(bb).filter(ImageFilter.GaussianBlur(14)), bb)
    src = src.crop(crop); sc = width / src.width; h = round(src.height * sc)
    im.paste(src.resize((width, h), Image.LANCZOS), (x, y)); d = ImageDraw.Draw(im); rr(d, (x, y, x + width, y + h), 0, None, "#BFD0F2", 2)
    return (crop[0], crop[1], sc, x, y, h, width)
def hlb(d, m, b, pad=8, color=ORANGE):
    x0, y0, sc, ox, oy = m[:5]; xr = ox + m[6] - 3
    d.rounded_rectangle((ox + (b["x"] - x0) * sc - pad, oy + (b["y"] - y0) * sc - pad, min(ox + (b["x"] + b["w"] - x0) * sc + pad, xr), oy + (b["y"] + b["h"] - y0) * sc + pad), 8, outline=color, width=5)
def hl(d, m, k, pad=8): hlb(d, m, BOX[k], pad)
G = BOX["users_grid"]; GX0, GX1 = int(G["x"]) - 20, int(G["x"] + G["w"]) + 20      # the grid, full width
def pillc(d, cx, y, t, kind="blue"):
    f = F(26, "SemiBold"); fill, fg = {"blue": ("#E3ECFF", NAVY), "amber": ("#FFF4D6", "#7A4B00"), "green": (GREENBG, GREEN), "red": (REDBG, RED)}[kind]
    pill(d, int(cx - (tw(d, t, f) + 32) / 2), y, t, f, fill, fg, 16, 5)

def stitch(im, name, y0, y1, x, y, width=1240, left_w=1000):
    """Name..Role columns + the Actions column of the real Users grid, side by side (the columns in between are left out)."""
    src = IMG[name]; right0 = GX1 - 520
    L = src.crop((GX0, y0, GX0 + left_w, y1)); R = src.crop((right0, y0, GX1, y1)); cw = left_w + (GX1 - right0)
    c = Image.new("RGB", (cw, y1 - y0)); c.paste(L, (0, 0)); c.paste(R, (left_w, 0)); sc = width / cw; h = round(c.height * sc)
    im.paste(c.resize((width, h), Image.LANCZOS), (x, y)); d = ImageDraw.Draw(im); rr(d, (x, y, x + width, y + h), 0, None, "#BFD0F2", 2)
    d.line((x + left_w * sc, y, x + left_w * sc, y + h), fill="#9FB6E3", width=3)
    return (y0, sc, x, y, h, width)
def hlrow(d, m, b, pad=3):
    y0, sc, x, y, h, width = m; d.rounded_rectangle((x - 2, y + (b["y"] - y0) * sc - pad, x + width + 2, y + (b["y"] + b["h"] - y0) * sc + pad), 8, outline=ORANGE, width=5)
def title_scene(k):
    im, d = bg(NAVY); lg = logo.resize((102, 120), Image.LANCZOS); im.paste(lg, (W // 2 - 51, 90), lg)
    ctext(d, W // 2, 225, "Users, roles", F(76, "ExtraBold"), "#FFFFFF"); ctext(d, W // 2, 315, "and permissions", F(76, "ExtraBold"), "#FFFFFF")
    ctext(d, W // 2, 430, "in Mega-Net ERP Cloud", F(44, "SemiBold"), "#9EC1FF")
    ctext(d, W // 2, 495, "Give a cashier only what they need.", F(32, "Medium"), "#C9D6F0")
    pill(d, W // 2 - 105, 570, "Quick tutorial", F(32, "Bold"), BLUE, "#FFFFFF", 26, 8); return im
def problem_scene(k):
    im, d = bg(PALE)
    if k == 0:
        ctext(d, W // 2, 36, "One login for everyone?", F(58, "ExtraBold"), NAVY)
        rr(d, (330, 130, 950, 260), 18, "#FFFFFF", "#9FB6E3", 3); ctext(d, W // 2, 150, "Login: shop@company", F(38, "Bold"), INK); ctext(d, W // 2, 205, "Password: shared by all", F(30, "Medium"), MUTED)
        for i, n in enumerate(["Owner", "Cashier", "Cleaner", "Driver", "Buyer"]):
            x = 120 + i * 220; d.ellipse((x + 20, 330, x + 120, 430), fill="#FFE3A3", outline="#E0B34A", width=3); ctext(d, x + 70, 447, n, F(28, "SemiBold"), INK)
            d.line((x + 70, 330, W // 2, 262), fill="#9FB6E3", width=3)
    elif k == 1:
        ctext(d, W // 2, 30, "Everyone sees everything?", F(58, "ExtraBold"), NAVY)
        for i, t in enumerate(["Bank balances", "Salaries", "Supplier prices", "Business settings", "All customers", "Profit"]):
            x = 110 + (i % 3) * 360; y = 140 + (i // 3) * 140; rr(d, (x, y, x + 320, y + 110), 14, "#FFE3A3", "#E0B34A", 3); ctext(d, x + 160, y + 32, t, F(34, "ExtraBold"), INK)
        ctext(d, W // 2, 440, "...open to every employee", F(38, "Bold"), NAVY)
    else:
        ctext(d, W // 2, 70, "Then nobody knows", F(56, "ExtraBold"), NAVY)
        rr(d, (300, 190, 980, 340), 18, REDBG, "#E58A8A", 3); ctext(d, W // 2, 220, "\"Who did what?\"", F(64, "ExtraBold"), RED)
        ctext(d, W // 2, 400, "Give each person their own login, and only what their job needs.", F(32, "Medium"), MUTED)
    return im
def users_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        hb = IMG["users_list"].crop((GX0, 100, GX1, 200)); sc0 = 1240 / (GX1 - GX0); hb = hb.resize((1240, round(hb.height * sc0)), Image.LANCZOS); im.paste(hb, (20, 8)); d = ImageDraw.Draw(im)
        rr(d, (20, 8, 1260, 8 + hb.height), 0, None, "#BFD0F2", 2); nb = BOX["new_user_btn"]
        d.rounded_rectangle((20 + (nb["x"] - GX0) * sc0 - 6, 8 + (nb["y"] - 100) * sc0 - 6, 20 + (nb["x"] + nb["w"] - GX0) * sc0 + 6, 8 + (nb["y"] + nb["h"] - 100) * sc0 + 6), 8, outline=ORANGE, width=5)
        crop = (GX0, int(G["y"]) - 5, GX0 + 1240, int(G["y"]) + 420); m = place(im, "users_list", crop, 20, 8 + hb.height + 8, 1240)
    elif k == 1:
        F0 = BOX["form"]; crop = (GX0, int(F0["y"]) - 10, GX0 + 1230, int(BOX["form_password"]["y"] + BOX["form_password"]["h"]) + 120); m = place(im, "new_user_form", crop, 20, 10, 1240, blur=[BOX["form_password"]]); d = ImageDraw.Draw(im)
        hl(d, m, "form_email", 5); hl(d, m, "form_password", 5)
        pillc(d, 640, 10 + m[5] + 14, "Name, email, first password (hidden here)", "amber")
    elif k == 2:
        crop = (GX0, int(BOX["form_roles_open"]["y"]) - 70, GX0 + 1230, 1650); m = place(im, "new_user_roles", crop, 20, 10, 1240); d = ImageDraw.Draw(im); hl(d, m, "form_roles_open", 4)
        pillc(d, 640, 10 + m[5] + 14, "The role list is a fixed set", "blue")
    else:
        crop = (GX0, int(BOX["users_grid2"]["y"]) - 10, GX0 + 1230, int(BOX["users_grid2"]["y"] + BOX["users_grid2"]["h"]) + 10); m = place(im, "user_added", crop, 90, 8, 1100); d = ImageDraw.Draw(im); hl(d, m, "row_new", 3)
    return im
def compare(im, cx, label, name, crops, scale, y0=58):
    """crops: list of (y0,y1) bands of the sidebar from the real screenshot, stacked; returns mapping list"""
    d = ImageDraw.Draw(im); pillc(d, cx, 12, label, "blue"); out = []; y = y0
    for (a, b) in crops:
        src = IMG[name].crop((0, a, 396, b)); w = round(396 * scale); h = round((b - a) * scale); im.paste(src.resize((w, h), Image.LANCZOS), (cx - w // 2, y)); rr(d, (cx - w // 2, y, cx + w // 2, y + h), 0, None, "#BFD0F2", 2)
        out.append((a, y, scale, cx - w // 2)); y += h + 10
    return out
def menu_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        sc = 0.85; m1 = compare(im, 330, "Cashier's menu", "cashier_dashboard", [(94, int(BOX["cash_ann"]["y"] + 66)), (int(BOX["cash_saleshead"]["y"] - 22), int(BOX["cash_salesret"]["y"] + 64))], sc); d = ImageDraw.Draw(im)
        items = ["Customers", "Sales", "Quotations", "Invoices", "Receipts", "Sales Returns"]
        rr(d, (620, 70, 1240, 500), 18, "#FFFFFF", "#9FB6E3", 3); d.text((650, 88), "The cashier can open", font=F(34, "ExtraBold"), fill=NAVY)
        for i, t in enumerate(items): d.text((650, 150 + i * 56), "✓", font=FM(30), fill=GREEN); d.text((700, 148 + i * 56), t, font=F(32, "SemiBold"), fill=INK)
    elif k == 1:
        sc = 0.9; top = (94, int(BOX["ownc_newann"]["y"] + 66))
        m1 = compare(im, 260, "Cashier", "cashier_menu_collapsed", [(94, int(BOX["cashc_ann"]["y"] + 66))], sc); m2 = compare(im, 650, "Owner", "owner_menu_collapsed", [top], sc); d = ImageDraw.Draw(im)
        for key in ("ownc_ps", "ownc_bank"):
            b = BOX[key]; y = 58 + (b["y"] - 94) * sc; d.rounded_rectangle((650 - 198 * sc - 4, y - 4, 650 + 198 * sc + 4, y + b["h"] * sc + 4), 8, outline=ORANGE, width=5)
        rr(d, (880, 120, 1262, 400), 18, "#FFFFFF", "#9FB6E3", 3); d.text((905, 135), "Missing for", font=F(30, "ExtraBold"), fill=NAVY); d.text((905, 172), "the cashier:", font=F(30, "ExtraBold"), fill=NAVY)
        for i, t in enumerate(["Products & Services", "Banking"]): d.text((905, 240 + i * 56), "\u2717 " + t, font=F(28, "SemiBold"), fill=RED)
    else:
        sc = 0.9
        m1 = compare(im, 300, "Cashier", "cashier_menu_collapsed", [(int(BOX["cashc_hr"]["y"] - 10), int(BOX["cashc_support"]["y"] + 66))], sc)
        m2 = compare(im, 760, "Owner", "owner_menu_collapsed", [(int(BOX["ownc_hr"]["y"] - 10), int(BOX["ownc_admin"]["y"] + 66))], sc); d = ImageDraw.Draw(im)
        for key in ("ownc_payroll", "ownc_admin"):
            b = BOX[key]; y = 58 + (b["y"] - (BOX["ownc_hr"]["y"] - 10)) * sc; d.rounded_rectangle((760 - 198 * sc - 4, y - 4, 760 + 198 * sc + 4, y + b["h"] * sc + 4), 8, outline=ORANGE, width=5)
        rr(d, (1000, 120, 1260, 440), 18, "#FFFFFF", "#9FB6E3", 3); d.text((1020, 135), "Owner only:", font=F(30, "ExtraBold"), fill=NAVY)
        for i, t in enumerate(["Payroll", "Administration", "(Users, Business", "Settings)"]): d.text((1020, 200 + i * 52), ("✓ " if i < 2 else "   ") + t, font=F(27 if i < 2 else 24, "SemiBold"), fill=GREEN if i < 2 else MUTED)
    return im
def forbidden_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        rr(d, (60, 14, 1220, 84), 14, "#FFFFFF", "#9FB6E3", 3); d.text((84, 28), "Cashier types the address:", font=F(26, "SemiBold"), fill=MUTED); d.text((470, 22), "/users", font=FM(36), fill=INK)
        d.text((640, 28), "→  lands on:  Dashboard", font=F(30, "ExtraBold"), fill=GREEN)
        crop = (396, 90, 2250, 520); m = place(im, "cashier_forbidden", crop, 20, 104, 1240); d = ImageDraw.Draw(im)
        pillc(d, 640, 104 + m[5] + 14, "No error page: back to the dashboard", "green")
    else:
        d.text((40, 14), "What the server answers a cashier", font=F(42, "ExtraBold"), fill=NAVY)
        rows = [("Users list", "cashier_get_users"), ("Audit trail", "cashier_get_audit_logs"), ("Expenses", "cashier_get_expenses"), ("Journal entries", "cashier_get_journal"), ("Employees", "cashier_get_employees"), ("Sales", "cashier_get_sales")]
        for i, (t, key) in enumerate(rows):
            y = 86 + i * 76; r = PROBE[key]; okk = r["status"] == 200
            rr(d, (40, y, 1240, y + 66), 14, GREENBG if okk else REDBG, "#8FD0A8" if okk else "#E58A8A", 2); d.text((64, y + 14), t, font=F(30, "ExtraBold"), fill=INK)
            d.text((330, y + 14), "Allowed" if okk else "Refused  (403)", font=F(30, "ExtraBold"), fill=GREEN if okk else RED)
            if not okk: d.text((640, y + 19), "Your role does not grant access", font=F(24, "Medium"), fill=INK)
            else: d.text((640, y + 19), "The cashier's own work", font=F(24, "Medium"), fill=INK)
        d.text((40, 548), "Real answers from the app's server on a demo setup", font=F(22, "Medium"), fill=MUTED)
    return im
def leave_scene(k):
    im, d = bg("#F4F7FD")
    if k == 0:
        y0 = int(G["y"]) + 5; y1 = int(BOX["users_grid3"]["y"] + BOX["users_grid3"]["h"]) - 70; m = stitch(im, "user_deactivated", y0, y1, 20, 8); d = ImageDraw.Draw(im); hlrow(d, m, BOX["row_leaver"])
        pillc(d, 640, 8 + m[4] + 14, "Deactivate > Inactive, with a Reactivate button", "amber")
    else:
        y0 = int(G["y"]) + 5; y1 = int(BOX["admin_grid"]["y"] + BOX["admin_grid"]["h"]) - 70; m = stitch(im, "admin_users", y0, y1, 20, 8); d = ImageDraw.Draw(im); hlrow(d, m, BOX["admin_owner_row"]); hlrow(d, m, BOX["admin_self_row"])
        pillc(d, 640, 8 + m[4] + 14, "Admin's view: nothing to click on the Owner; own row locked", "blue")
    return im
ACTION_TXT = {"user.added": "User added", "user.updated": "User changed", "login": "Signed in", "user.removed": "User removed", "password.reset": "Password reset"}
def audit_scene(k):
    im, d = bg("#F4F7FD"); d.text((40, 14), "Audit trail", font=F(42, "ExtraBold"), fill=NAVY); d.text((260, 28), "real entries from this demo, newest first", font=F(24, "Medium"), fill=MUTED)
    ents = [e for e in LOG["audit"] if e["action"] in ACTION_TXT][::-1][:6]
    for i, e in enumerate(ents):
        y = 86 + i * 78; rr(d, (40, y, 1240, y + 68), 14, "#FFFFFF", "#BFD0F2", 2)
        md = e.get("metadata") or {}
        if e["action"] == "user.added": det = f"{md.get('email')} as {md.get('role')}"
        elif e["action"] == "user.updated": det = f"role {md.get('role')}, " + ("active" if md.get("is_active") else "deactivated")
        else: det = f"as {md.get('role', '')}"
        hot = e["action"] in ("user.updated", "user.added")
        d.text((60, y + 16), ACTION_TXT[e["action"]], font=F(30, "ExtraBold"), fill=BLUE if hot else NAVY); d.text((330, y + 16), e["actor"], font=F(26, "SemiBold"), fill=INK); d.text((700, y + 18), det, font=F(26, "Medium"), fill=MUTED)
    if k == 1: pillc(d, 640, 86 + 6 * 78 + 4, "Read through the data link today; no Audit Trail screen in the app", "amber")
    return im
def close_scene(k):
    im, d = bg(NAVY); ctext(d, W // 2, 24, "What you get", F(52, "ExtraBold"), "#FFFFFF")
    items = ["Each person gets their own login", "Fixed roles, each with set permissions", "The menu hides what a role cannot use", "The server says no as well", "Deactivate when someone leaves", "New users and role changes are recorded"]
    for i, t in enumerate(items):
        y = 100 + i * 56; rr(d, (150, y, 1130, y + 46), 14, "#16315F", "#2F4F86", 2); d.text((176, y + 5), "✓", font=FM(28), fill="#7FE3A6"); d.text((226, y + 6), t, font=F(27, "SemiBold"), fill="#FFFFFF")
    rr(d, (W // 2 - 400, 470, W // 2 + 400, 570), 28, BLUE); ctext(d, W // 2, 491, "meganetsoftware.com.ng", F(54, "ExtraBold"), "#FFFFFF"); return im
BUILD = [title_scene, problem_scene, users_scene, menu_scene, forbidden_scene, leave_scene, audit_scene, close_scene]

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
outp = HERE / "users_roles_tutorial_voiced.mp4"; tmpo = HERE / "out.tmp.mp4"
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", str(scratch / "silent.mp4"), "-i", str(scratch / "audio.m4a"), "-c:v", "copy", "-c:a", "copy", "-shortest", str(tmpo)]); os.replace(tmpo, outp)
print("done", outp)
t0 = 0.0; ch = []
for si, L in enumerate(scene_lens): ch.append((t0, L)); t0 += L
(scratch / "chapters.json").write_text(json.dumps([{"scene": i, "start": round(a, 2), "length": round(l, 2)} for i, (a, l) in enumerate(ch)], indent=1)); print("total %.2fs" % t0)
