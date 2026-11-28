"""Inventory tutorial voiceover. Same method as scripts/pl_voice.py: one edge-tts call per
sentence (en-NG-AbeoNeural, word boundaries), lead/trail silence trimmed, 0.3s gap, never sped up.
Writes <out>/s{scene}_{k}.mp3 sentence clips and <out>/timings.json (sentence durations per scene).
usage: python3 -I inventory/voice.py <scratch-dir>"""
import asyncio, json, subprocess, sys, pathlib, certifi
certifi.where = lambda: "/root/.ccr/ca-bundle.crt"  # verification stays ON
import edge_tts  # noqa: E402

VOICE = "en-NG-AbeoNeural"
GAP = 0.3
# (planned scene length in seconds, [(narration sentence, short on-screen caption), ...])
SCENES = [
    (5.0, [("Inventory, in Mega-Net ERP Cloud.", "Know what you have. Get warned first.")]),
    (7.0, [("You find out you are out of stock when a customer is already waiting.", "Out of stock, customer waiting")]),
    (10.0, [("Your product list shows how much of each item is in stock.", "Stock level for every product"),
            ("A Low Stock badge marks anything at or below its reorder level.", "Low Stock badge")]),
    (15.0, [("To add a product, type the level where you want a warning.", "Set a reorder level"),
            ("It starts with zero in stock, until you record a purchase from your supplier.", "A purchase puts stock up"),
            ("Leave the level at zero, and that product never raises a warning.", "Level 0 means no warning")]),
    (14.0, [("Each sale takes stock down.", "Each sale takes stock down"),
            ("The app refuses a sale for more than you have.", "No selling what you don't have"),
            ("And when a sale brings a product to its reorder level, the warning is raised.", "Warning at the reorder level")]),
    (13.0, [("The dashboard lists every product that is low, and repeats it in the business alerts.", "Dashboard and Business Alerts"),
            ("Owners and stock managers also get a notification, in the bell at the top.", "A notification in the bell")]),
    (11.0, [("The inventory report shows what is low, how much stock you hold, and its value at average cost.", "Inventory report"),
            ("The app warns you. Ordering more is still up to you.", "It warns. You reorder.")]),
    (7.0, [("Set your levels once, and let the app watch your stock.", "Set levels once"),
           ("Learn more at meganet software dot com dot N G.", "meganetsoftware.com.ng")]),
]
work = pathlib.Path(sys.argv[1]); work.mkdir(parents=True, exist_ok=True)

async def synth(name, text):
    comm = edge_tts.Communicate(text, VOICE, boundary="WordBoundary")
    words, audio = [], bytearray()
    async for ch in comm.stream():
        if ch["type"] == "audio": audio += ch["data"]
        elif ch["type"] == "WordBoundary": words.append((ch["offset"] / 1e7, ch["duration"] / 1e7))
    raw = work / f"{name}_raw.mp3"; raw.write_bytes(audio)
    total = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(raw)]))
    lead = max(words[0][0] - 0.03, 0); end = min(words[-1][0] + words[-1][1] + 0.06, total)
    out = work / f"{name}.mp3"
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", f"atrim=start={lead:.4f}:end={end:.4f},asetpts=PTS-STARTPTS", "-ar", "24000", str(out)])
    return end - lead

async def main():
    res = []
    for si, (planned, sents) in enumerate(SCENES):
        durs = [await synth(f"s{si}_{ki}", t) for ki, (t, _) in enumerate(sents)]
        res.append({"planned": planned, "sentences": [{"text": t, "caption": c, "dur": d} for (t, c), d in zip(sents, durs)]})
    (work / "timings.json").write_text(json.dumps(res, indent=1))
    print("words:", sum(len(t.split()) for _, ss in SCENES for t, _ in ss))
    for si, s in enumerate(res):
        n = sum(x["dur"] for x in s["sentences"]) + GAP * (len(s["sentences"]) - 1)
        print(si, "narration %.2fs" % n, "scene %.2fs" % max(s["planned"], n + 1))
asyncio.run(main())
