"""Supplier Statements tutorial voiceover. Same method as scripts/pl_voice.py: one edge-tts call per
sentence (en-NG-AbeoNeural, word boundaries), lead/trail silence trimmed, 0.3s gap, never sped up.
Writes <out>/s{scene}_{k}.mp3 sentence clips and <out>/timings.json (sentence durations per scene).
usage: python3 -I supplier-statements/voice.py <scratch-dir>"""
import asyncio, json, subprocess, sys, pathlib, certifi
certifi.where = lambda: "/root/.ccr/ca-bundle.crt"  # verification stays ON
import edge_tts  # noqa: E402

VOICE = "en-NG-AbeoNeural"
GAP = 0.3
# (planned scene length in seconds, [(narration sentence, short on-screen caption), ...])
SCENES = [
    (4.5, [("Supplier statements, in Mega-Net ERP Cloud.", "See exactly what you owe each supplier")]),
    (7.0, [("Your supplier says you owe more than you think.", "Supplier: \"You owe me more\""),
           ("And nobody can prove who is right.", "Nobody can prove it")]),
    (9.0, [("Open the supplier. Balance Owed shows what you owe them today.", "Balance Owed: what you owe today"),
           ("Then click Statement.", "Click Statement")]),
    (12.0, [("The statement lists every purchase, payment and return, in date order.", "Every line, in date order"),
            ("Read it line by line: what you bought, what you paid, and what you returned.", "Bought, paid, returned")]),
    (13.0, [("After each line, the running balance goes up or down.", "Running balance after each line"),
            ("At the end, the closing balance is the figure you owe.", "Closing balance"),
            ("It matches Balance Owed, and Money You Owe on the dashboard.", "Same figure everywhere")]),
    (15.0, [("Want a different time? Choose a period.", "Choose a period"),
            ("Earlier entries are carried in as the opening balance.", "Opening balance carried in"),
            ("To agree the figure, read the lines out to your supplier, or take a screenshot.", "Read it out, or take a screenshot"),
            ("Owners, admins and accountants can open statements.", "Owners, admins, accountants")]),
    (6.0, [("Know exactly what you owe each supplier.", "Know what you owe each supplier"),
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
