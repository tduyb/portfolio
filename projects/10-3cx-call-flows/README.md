# 3CX call flows & IVR

## Scope
Inbound telephony for 5 hotlines (brands, head office) on 3CX v20: digital receptionists (IVR) in Vietnamese/English, business-hours routing, call queues and ring groups per center.

## Work done
- Rebuilt the inbound call-flow diagrams in **draw.io** from 3CX *Call Handling*: one page per hotline, tree layout, colour by object type (IVR / queue / ring group / user / external), unresolved values flagged for review.
- Compared **queue vs ring group** (strategies such as round robin vs ring all, hold music, no-answer routing) and documented when to use each.
- **IVR prompts with AI voices**: text → Microsoft neural voices (edge-tts) → ffmpeg → 3CX-ready WAV (PCM 16-bit, 8 kHz, mono) + MP3 preview, loudness-normalised to −16 LUFS; also converted and merged recorded Vietnamese prompts.
- 3CX email notifications via Microsoft 365 (SMTP AUTH vs Direct Send vs relay connector).
- Troubleshooting notes: DID assigned to a queue still landing on the old IVR; extension shown *Available* but *Not registered* so the queue never rings; finding and exporting call recordings.

## Files
- [`scripts/make_prompt.py`](scripts/make_prompt.py)

```bash
pip install edge-tts imageio-ffmpeg
python scripts/make_prompt.py prompts/main-menu.txt "audio/Greeting" --voice en-US-AndrewNeural --rate -5%
```

Diagrams and screenshots are not published (internal extensions and staff names).
