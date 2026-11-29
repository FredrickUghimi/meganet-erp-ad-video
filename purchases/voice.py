"""Purchases and supplier payments tutorial voiceover. Same method as scripts/pl_voice.py: one edge-tts call per
sentence (en-NG-AbeoNeural, word boundaries), lead/trail silence trimmed, 0.3s gap, never sped up.
Writes <out>/s{scene}_{k}.mp3 sentence clips and <out>/timings.json (sentence durations per scene).
usage: python3 -I purchases/voice.py <scratch-dir>"""
import asyncio, json, subprocess, sys, pathlib, certifi
certifi.where = lambda: "/root/.ccr/ca-bundle.crt"  # verification stays ON
import edge_tts  # noqa: E402

VOICE = "en-NG-AbeoNeural"
GAP = 0.3
# (planned scene length in seconds, [(narration sentence, short on-screen caption), ...])
SCENES = [
    (5.0, [("Purchases and supplier payments, in Mega-Net ERP Cloud.", "Buy. Stock up. Pay what you owe.")]),
    (6.0, [("You buy stock, and then forget what you owe your suppliers.", "Stock bought, bill forgotten")]),
    (10.0, [("First, add your supplier. A name is enough. Phone and email are optional.", "Add a supplier"),
            ("Your list shows the balance you owe each one.", "Balance owed per supplier")]),
    (12.0, [("Record the purchase. Choose the supplier, then add each product with its quantity and cost.", "Supplier, products, quantity, cost"),
            ("Leave amount paid empty, to pay later.", "Amount paid empty = pay later")]),
    (13.0, [("Your stock goes up, and each product's average cost is updated.", "Stock and average cost go up"),
            ("On the dashboard, Money You Owe goes up by the full amount.", "Money You Owe goes up"),
            ("Nothing is paid yet, so your cash stays the same.", "Cash unchanged")]),
    (15.0, [("To pay, open Payments and choose payment to a supplier.", "Payments: payment to a supplier"),
            ("Enter the amount, and the account you pay from.", "Amount and paid-from account"),
            ("Money You Owe goes down, and so does your cash.", "Owed and cash go down"),
            ("The payment counts against the supplier, not one particular purchase.", "Against the supplier, not one purchase")]),
    (15.0, [("A recorded purchase cannot be edited or deleted.", "No edit, no delete"),
            ("To send goods back, record a purchase return.", "Purchase return"),
            ("Choose to reduce what you owe, or take a cash refund.", "Reduce what you owe, or cash refund"),
            ("Stock goes down, and what you owe is reduced.", "Stock down, owed down")]),
    (7.0, [("Know what you bought, and what you owe.", "Know what you bought and owe"),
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
