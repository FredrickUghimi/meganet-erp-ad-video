"""Customer and Supplier Balances tutorial voiceover. Same method as scripts/pl_voice.py: one edge-tts call per
sentence (en-NG-AbeoNeural, word boundaries), lead/trail silence trimmed, 0.3s gap, never sped up.
Writes <out>/s{scene}_{k}.mp3 sentence clips and <out>/timings.json (sentence durations per scene).
usage: python3 -I balances/voice.py <scratch-dir>"""
import asyncio, json, subprocess, sys, pathlib, certifi
certifi.where = lambda: "/root/.ccr/ca-bundle.crt"  # verification stays ON
import edge_tts  # noqa: E402

VOICE = "en-NG-AbeoNeural"
GAP = 0.3
# (planned scene length in seconds, [(narration sentence, short on-screen caption), ...])
# The scene is as long as max(planned, narration + 1 s): planned lengths are only a floor.
SCENES = [
    (8.0, [("Customer and Supplier Balances, in Mega-Net ERP Cloud.", "Know who owes you and who you owe"),
           ("Customers promise to pay.", "Customers promise to pay"),
           ("Suppliers wait for their money.", "Suppliers wait for their money"),
           ("And nobody sees the full picture.", "Nobody sees the full picture")]),
    (9.0, [("Open Customers. The Balance owed column shows who owes you, and how much.", "Balance owed: who owes you"),
           ("Customer C has paid in full, so the balance is zero.", "Paid in full: 0.00")]),
    (7.0, [("Open the biggest one.", "Open the biggest one"),
           ("Balance Owed is what this customer still owes you today.", "Balance Owed: still owed today")]),
    (9.0, [("Now open Suppliers. The same column shows who you owe.", "Balance owed: who you owe"),
           ("Supplier A is owed the most.", "Supplier A is owed the most")]),
    (8.0, [("The dashboard gives you the two totals at a glance.", "Two totals at a glance"),
           ("Money Owed to You, and Money You Owe.", "Owed to you / You owe")]),
    (12.0, [("Open Reports. The first report lists everyone who owes you, biggest first.", "Everyone who owes you, biggest first"),
            ("The second lists everyone you owe, the same way.", "Everyone you owe, biggest first"),
            ("Each amount is also split by how long it has been waiting.", "Split by how long it has waited")]),
    (10.0, [("And the totals agree.", "The totals agree"),
            ("Add up the customer balances and you get Money Owed to You.", "Customers add up to Money Owed to You"),
            ("Add up the supplier balances and you get Money You Owe.", "Suppliers add up to Money You Owe")]),
    (9.0, [("So follow up your biggest customer first, and plan supplier payments around what you owe.", "Chase the biggest. Plan your payments."),
           ("Know who owes you, and who you owe.", "Know who owes you and who you owe"),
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
