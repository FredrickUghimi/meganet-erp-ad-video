"""Business Sentinel tutorial voiceover. Same method as scripts/pl_voice.py: one edge-tts call per
sentence (en-NG-AbeoNeural, word boundaries), lead/trail silence trimmed, 0.3s gap, never sped up.
Writes <out>/s{scene}_{k}.mp3 sentence clips and <out>/timings.json (sentence durations per scene).
usage: python3 -I business-sentinel/voice.py <scratch-dir>"""
import asyncio, json, subprocess, sys, pathlib, certifi
certifi.where = lambda: "/root/.ccr/ca-bundle.crt"  # verification stays ON
import edge_tts  # noqa: E402

VOICE = "en-NG-AbeoNeural"
GAP = 0.3
# (planned scene length in seconds, [(narration sentence, short on-screen caption), ...])
SCENES = [
    (6.0, [("Meet Business Sentinel, in Mega-Net ERP Cloud.", "Meet Business Sentinel")]),
    (11.0, [("Most owners find money problems too late.", "Problems are found too late"),
            ("A payment nobody chased. Cash that left with no record. Stock that quietly went missing.",
             "Unchased payments. Unrecorded cash. Missing stock.")]),
    (17.0, [("Business Sentinel checks five things.", "Five checks"),
            ("Cash or bank movements with no matching record.", "Cash or bank movement, no record"),
            ("Credit sales with no invoice or receipt.", "Credit sale, no invoice or receipt"),
            ("Unusually large or rare entries in your books.", "Unusual entries in your books"),
            ("Customers long overdue who have never paid.", "Overdue customers who never paid"),
            ("And stock that dropped with no record.", "Stock drop with no record")]),
    (9.0, [("Choose Run Scan, and each problem appears as an alert, marked critical, warning or info.",
            "Run Scan: alerts by severity"),
           ("Your dashboard shows how many are still open.", "Dashboard shows open alerts")]),
    (8.0, [("Want to know more? Ask the AI Assistant in plain words, like who owes us the most money.",
            "Ask: Who owes us the most money?")]),
    (9.0, [("To act, read the alert, then chase the customer or fix the record.", "Chase it or fix the record"),
           ("Once you have looked, dismiss it, and it stays dismissed.", "Dismiss it. It stays dismissed.")]),
    (6.0, [("Business Sentinel. Spot problems sooner.", "Spot problems sooner"),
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
