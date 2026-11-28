"""Expenses tutorial voiceover. Same method as scripts/pl_voice.py: one edge-tts call per
sentence (en-NG-AbeoNeural, word boundaries), lead/trail silence trimmed, 0.3s gap, never sped up.
Writes <out>/s{scene}_{k}.mp3 sentence clips and <out>/timings.json (sentence durations per scene).
usage: python3 -I expenses/voice.py <scratch-dir>"""
import asyncio, json, subprocess, sys, pathlib, certifi
certifi.where = lambda: "/root/.ccr/ca-bundle.crt"  # verification stays ON
import edge_tts  # noqa: E402

VOICE = "en-NG-AbeoNeural"
GAP = 0.3
# (planned scene length in seconds, [(narration sentence, short on-screen caption), ...])
SCENES = [
    (5.0, [("Expenses, in Mega-Net ERP Cloud.", "Record it. Sort it. See it.")]),
    (9.0, [("Rent, fuel, power, supplies: it all adds up, and money leaves the business every week.", "Money leaves every week"),
           ("Then nobody can say where it went.", "Where did it go?")]),
    (13.0, [("To record an expense, open Expenses and choose New Expense.", "Expenses, then New Expense"),
            ("Pick a category, type the amount and the date.", "Category, amount, date"),
            ("Then say where the money came from: cash, or a bank account.", "Paid from: cash or bank")]),
    (10.0, [("It joins your list at once.", "It joins the list"),
            ("Cash in hand and each bank account keep their own balance, and the one you paid from goes down by the same amount.", "The balance goes down")]),
    (14.0, [("Add more the same way. Need a category that is not there yet? Add it from the same form.", "Any category that fits"),
            ("The app will not take an account below zero.", "Not enough money? Refused"),
            ("Once saved, an expense cannot be changed, so check it first.", "Check before you save")]),
    (11.0, [("The Expense Report shows spending by category, biggest first, with a chart.", "Spending by category"),
            ("Each category has its share of the total, for any period you choose.", "Share of the total")]),
    (8.0, [("The dashboard shows this month's expenses beside your income, and lists the latest ones.", "On the dashboard too")]),
    (7.0, [("Know where the money goes.", "Know where it goes"),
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
