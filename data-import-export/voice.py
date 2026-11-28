"""Data Import & Export tutorial voiceover. Same method as scripts/pl_voice.py: one edge-tts call per
sentence (en-NG-AbeoNeural, word boundaries), lead/trail silence trimmed, 0.3s gap, never sped up.
Writes <out>/s{scene}_{k}.mp3 sentence clips and <out>/timings.json (sentence durations per scene).
usage: python3 -I data-import-export/voice.py <scratch-dir>"""
import asyncio, json, subprocess, sys, pathlib, certifi
certifi.where = lambda: "/root/.ccr/ca-bundle.crt"  # verification stays ON
import edge_tts  # noqa: E402

VOICE = "en-NG-AbeoNeural"
GAP = 0.3
# (planned scene length in seconds, [(narration sentence, short on-screen caption), ...])
SCENES = [
    (5.0, [("Data Import and Export, in Mega-Net ERP Cloud.", "Bring your data in. Take your lists out.")]),
    (7.0, [("Your customers, suppliers and products live in Excel.", "Your data lives in Excel"),
           ("Starting again by hand takes weeks.", "Typing it all again takes weeks")]),
    (13.0, [("First, prepare the file. Download the template, fill in your rows, and save the sheet as a C S V file.", "Template, then save as CSV"),
            ("Customers, suppliers, and products and services can be imported. Sales and other transactions cannot.", "Customers, suppliers, products")]),
    (12.0, [("Open Import C S V and choose your file. The whole file is checked first, and nothing is saved until every row is valid.", "Checked first. Nothing saved yet."),
            ("Here, four rows have problems, and each one is named by row number.", "Four problems, named by row")]),
    (11.0, [("Fix those rows and upload again. Now every row is valid, and the preview shows them.", "Fixed file: all rows valid"),
            ("One click imports them, each created just as if you had typed it in.", "One click: 8 customers imported")]),
    (8.0, [("Your customers are in the list, ready to use.", "Customers, in the list"),
           ("Products and services work the same way.", "Products work the same way")]),
    (13.0, [("To take data out, press Export C S V. You get every record, not just the page you see, in a file Excel opens.", "Export CSV: every record"),
            ("Invoices, quotations and receipts download as P D F. Reports are viewed on screen today.", "PDF for invoices, quotations, receipts")]),
    (7.0, [("Only roles that manage that kind of record see these buttons.", "Only the right roles see them"),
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
