"""Users, roles and permissions tutorial voiceover. Same method as scripts/pl_voice.py: one edge-tts call per
sentence (en-NG-AbeoNeural, word boundaries), lead/trail silence trimmed, 0.3s gap, never sped up.
Writes <out>/s{scene}_{k}.mp3 sentence clips and <out>/timings.json (sentence durations per scene).
usage: python3 -I users-roles/voice.py <scratch-dir>"""
import asyncio, json, subprocess, sys, pathlib, certifi
certifi.where = lambda: "/root/.ccr/ca-bundle.crt"  # verification stays ON
import edge_tts  # noqa: E402

VOICE = "en-NG-AbeoNeural"
GAP = 0.3
# (planned scene length in seconds, [(narration sentence, short on-screen caption), ...])
SCENES = [
    (8.0, [("Running your business from spreadsheets and notebooks?", "Spreadsheets and notebooks?"),
           ("Nothing in one place.", "Nothing in one place"),
           ("Here is how to get started with Mega-Net ERP Cloud.", "Getting started")]),
    (13.0, [("First, create your account.", "1. Create your account"),
            ("Enter your business name, your name, your email and a password.", "Business, name, email, password"),
            ("If sign-up is closed for you, Mega-Net sets the account up.", "Sign-up closed? Mega-Net sets it up")]),
    (10.0, [("You become the Owner, and your business gets its own private space.", "Your own private space"),
            ("It starts empty, with a cash account ready.", "Starts empty. Cash account ready"),
            ("The help button opens a Getting Started guide.", "Help button: Getting Started guide")]),
    (14.0, [("Next, fill in your business details, and add a logo if you like.", "2. Business details"),
            ("The preview shows how your invoices will look.", "Preview of the invoice header"),
            ("Choose your currency and financial year. Both lock after your first sale.", "Currency and financial year")]),
    (13.0, [("Now add your first customer.", "3. First customer"),
            ("Then add a product or service. A service sells straight away. A stocked product needs a purchase first.", "4. First product or service")]),
    (14.0, [("To create your first invoice, record a new sale and choose your customer.", "5. New sale: choose customer"),
            ("Pick what you sold. Leave Amount received empty if they have not paid.", "Product, price, amount received"),
            ("Record it, and the invoice is created for you.", "Invoice INV-000001 is created")]),
    (9.0, [("Open the invoice and choose Download PDF.", "6. Download PDF"),
           ("It carries your business name, logo and details.", "Your business on the invoice")]),
    (10.0, [("Next, watch our tutorials on users, expenses, inventory, and quotes and payments.", "Next: the other tutorials"),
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
