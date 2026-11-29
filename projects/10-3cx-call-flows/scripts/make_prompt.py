"""Tạo file audio lời chào IVR cho 3CX bằng giọng AI (Microsoft neural voice qua edge-tts).

Mỗi dòng trong file text được đọc riêng rồi ghép lại, chèn khoảng lặng giữa các câu.
Xuất 2 file:
  - <ten>.mp3 : bản nghe thử (24 kHz)
  - <ten>.wav : bản upload lên 3CX (PCM 16-bit, 8 kHz, mono)

Cài đặt:  python -m pip install --user edge-tts imageio-ffmpeg
Ví dụ:    python scripts/make_prompt.py data/prompts/main-menu.txt "audio/Greeting – During Business Hours"
          python scripts/make_prompt.py data/prompts/after-hours.txt "audio/After Business Hours" --voice en-US-GuyNeural --rate -5%
Liệt kê giọng: python -m edge_tts --list-voices
"""
import argparse
import asyncio
import subprocess
import tempfile
from pathlib import Path

import edge_tts
import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


async def synth(text: str, voice: str, rate: str, out: Path, tries: int = 4) -> None:
    # Dịch vụ đôi khi trả NoAudioReceived tạm thời -> thử lại
    for attempt in range(1, tries + 1):
        try:
            await edge_tts.Communicate(text, voice, rate=rate).save(str(out))
            return
        except edge_tts.exceptions.NoAudioReceived:
            if attempt == tries:
                raise
            await asyncio.sleep(2 * attempt)


def ffmpeg(*args: str) -> None:
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("text_file", type=Path)
    ap.add_argument("out_base", type=Path, help='đường dẫn không kèm đuôi, vd. "audio/After Business Hours"')
    ap.add_argument("--voice", default="en-US-AndrewNeural")
    ap.add_argument("--rate", default="-5%", help="tốc độ đọc, vd. -10%%, +0%%")
    ap.add_argument("--gap", type=float, default=0.6, help="giây lặng giữa các câu")
    ap.add_argument("--lead", type=float, default=0.5, help="giây lặng ở đầu file")
    a = ap.parse_args()

    lines = [l.strip() for l in a.text_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    a.out_base.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        parts = []
        for i, line in enumerate(lines):
            p = tmp / f"{i:02d}.mp3"
            asyncio.run(synth(line, a.voice, a.rate, p))
            parts.append(p)

        # Ghép: lặng đầu + câu1 + lặng + câu2 + ... ; chuẩn hóa về 24 kHz mono
        inputs, filters, labels = [], [], []
        silence = f"anullsrc=r=24000:cl=mono"
        inputs += ["-f", "lavfi", "-t", str(a.lead), "-i", silence]
        labels.append("[0:a]")
        idx = 1
        for n, p in enumerate(parts):
            inputs += ["-i", str(p)]
            filters.append(f"[{idx}:a]aresample=24000,aformat=channel_layouts=mono[s{n}]")
            labels.append(f"[s{n}]")
            idx += 1
            if n < len(parts) - 1:
                inputs += ["-f", "lavfi", "-t", str(a.gap), "-i", silence]
                labels.append(f"[{idx}:a]")
                idx += 1
        filters.append("".join(labels) + f"concat=n={len(labels)}:v=0:a=1,loudnorm=I=-16:TP=-1.5[out]")
        master = tmp / "master.wav"
        ffmpeg(*inputs, "-filter_complex", ";".join(filters), "-map", "[out]", "-ar", "24000", str(master))

        mp3 = a.out_base.with_suffix(".mp3")
        wav = a.out_base.with_suffix(".wav")
        ffmpeg("-i", str(master), "-codec:a", "libmp3lame", "-b:a", "64k", str(mp3))
        # Chuẩn 3CX: WAV PCM 16-bit, 8 kHz, mono
        # -map_metadata -1 + bitexact: header WAV gọn (không có LIST chunk)
        ffmpeg("-i", str(master), "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact",
               "-ac", "1", "-ar", "8000", "-c:a", "pcm_s16le", str(wav))

    print(f"Voice: {a.voice} | {len(lines)} câu")
    print(f"  {mp3}  (nghe thử)")
    print(f"  {wav}  (upload 3CX: PCM 16-bit 8 kHz mono)")


if __name__ == "__main__":
    main()
