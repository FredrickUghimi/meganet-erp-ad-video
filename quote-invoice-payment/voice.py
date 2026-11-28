"""Quote, invoice, payment tutorial voiceover. Same method as scripts/pl_voice.py: one edge-tts call per
sentence (en-NG-AbeoNeural, word boundaries), lead/trail silence trimmed, 0.3s gap, never sped up.
Writes <out>/s{scene}_{k}.mp3 sentence clips and <out>/timings.json (sentence durations per scene).
usage: python3 -I quote-invoice-payment/voice.py <scratch-dir>"""
import asyncio, json, subprocess, sys, pathlib, certifi
certifi.where = lambda: "/root/.ccr/ca-bundle.crt"  # verification stays ON
import edge_tts  # noqa: E402

VOICE = "en-NG-AbeoNeural"
GAP = 0.3
# (planned scene length in seconds, [(narration sentence, short on-screen caption), ...])
SCENES = [
    (5.0, [("Quote, invoice, payment, in Mega-Net ERP Cloud.", "Quote. Invoice. Payment.")]),
    (8.0, [("Quotes get sent in chat. Invoices get typed again from scratch.", "Quotes in chat. Invoices retyped."),
           ("And nobody is sure who has paid.", "Who has paid?")]),
    (11.0, [("Start with a new quotation. Pick the customer, add your products and services, and the total works itself out.", "New quotation: customer, items, total"),
            ("Add a note and a valid until date if you want.", "Notes and a valid-until date")]),
    (13.0, [("Press Send to Customer to mark it sent, and download the P D F to share however you like. The app does not email it for you.", "Send to Customer, then share the PDF"),
            ("When the customer says yes, press Mark Accepted.", "Customer says yes: Mark Accepted")]),
    (13.0, [("Now convert it to an invoice with one action. Every line carries over, so nothing is retyped, and stock is reduced at the same time.", "One action: quotation becomes invoice"),
            ("Here the customer pays a deposit, so the invoice shows partly paid.", "Deposit taken: partly paid")]),
    (9.0, [("When the rest arrives, record a payment with the method used.", "Record the payment"),
            ("A receipt is issued automatically.", "A receipt is issued automatically")]),
    (10.0, [("Open the customer to see the balance. After the invoice, it showed what was owed.", "After the invoice: balance owed"),
            ("After the payment, it showed zero.", "After the payment: zero")]),
    (8.0, [("Every step is logged for the owner to review. Learn more at meganet software dot com dot N G.", "meganetsoftware.com.ng")]),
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
