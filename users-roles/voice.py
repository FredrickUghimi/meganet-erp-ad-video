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
    (4.0, [("Users, roles and permissions, in Mega-Net ERP Cloud.", "Give a cashier only what they need")]),
    (8.0, [("One login for everyone?", "One login for everyone?"),
           ("Or every employee seeing everything?", "Everyone sees everything?"),
           ("Then nobody knows who did what.", "Who did what?")]),
    (19.0, [("To add someone, open Users and choose New User.", "Users, then New User"),
            ("Type their name, email and a first password. They must change it when they first sign in.", "Name, email, first password"),
            ("Then pick a role. The roles are fixed, and you cannot make your own.", "Pick a role: fixed list"),
            ("For a cashier, pick Sales Staff or Cashier.", "Sales Staff/Cashier")]),
    (11.0, [("The cashier sees customers, sales, invoices and receipts.", "Cashier: customers, sales, invoices"),
            ("No banking, no payroll, no settings.", "No banking. No payroll. No settings."),
            ("The owner sees everything.", "The owner sees everything")]),
    (9.0, [("A cashier who types the address of a page they cannot use is sent back to the dashboard.", "Sent back to the dashboard"),
            ("The server refuses them too, not just the menu.", "The server says no too")]),
    (12.0, [("When someone leaves, choose Deactivate. They can no longer sign in or reach your data, and you can reactivate them later.", "Deactivate when someone leaves"),
            ("Only an Owner can change an Owner, and nobody can deactivate themselves.", "Owners are protected")]),
    (9.0, [("New users, role changes and sign-ins are all written to the audit trail.", "Everything is recorded"),
           ("Today it is read through the system's data link, not a menu.", "Read through the data link")]),
    (6.0, [("Give each person only what they need.", "Only what they need"),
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
