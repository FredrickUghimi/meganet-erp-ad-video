"""Audit Trail tutorial voiceover. Same method as scripts/pl_voice.py: one edge-tts call per
sentence (en-NG-AbeoNeural, word boundaries), lead/trail silence trimmed, 0.3s gap, never sped up.
Writes <out>/s{scene}_{k}.mp3 sentence clips and <out>/timings.json (sentence durations per scene).
usage: python3 -I audit-trail/voice.py <scratch-dir>"""
import asyncio, json, subprocess, sys, pathlib, certifi
certifi.where = lambda: "/root/.ccr/ca-bundle.crt"  # verification stays ON
import edge_tts  # noqa: E402

VOICE = "en-NG-AbeoNeural"
GAP = 0.3
# (planned scene length in seconds, [(narration sentence, short on-screen caption), ...])
SCENES = [
    (6.0, [("Meet the Audit Trail, in Mega-Net ERP Cloud.", "Meet the Audit Trail")]),
    (10.0, [("A price changed. A user's role changed. And nobody knows who did it.", "Something changed. Who did it?")]),
    (13.0, [("The Audit Trail keeps a record of key actions in your business.", "A record of key actions"),
            ("Only the Owner and Admin roles can open it. Every other role is refused.", "Owner and Admin only"),
            ("Today it is read through the system's data link, not a menu in the app.", "Read through a data link (API) today")]),
    (13.0, [("Every entry says who did it, what they did, when, and which record it touched.", "Who. What. When. Which record."),
            ("Sign-ins, new users, role changes, settings, customers, invoices and payroll are recorded.", "Sign-ins, roles, settings, customers, invoices, payroll")]),
    (11.0, [("Newest entries come first.", "Newest first"),
            ("Some changes also keep the before and after, like a payroll rate moving from eight to ten percent.", "Before and after: 8 to 10 percent"),
            ("Payroll entries name the person, never the salary.", "Names, never salaries")]),
    (12.0, [("Nobody can quietly rewrite history.", "No quiet rewrites"),
            ("Entries cannot be edited or deleted through the app, even by the Owner. The system refuses.", "Cannot be edited or deleted through the app")]),
    (9.0, [("So owner, staff, accountant and auditor share one record they can trust.", "One record everyone can trust"),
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
