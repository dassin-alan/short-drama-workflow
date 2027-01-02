"""Create small geometric test signals in a new directory. No network."""
from pathlib import Path
import subprocess
import sys


def generate(folder):
    folder.mkdir()
    for name, size, audio in (("ok", "180x320", True), ("wide", "320x180", True),
                              ("short-audio", "180x320", True), ("mute", "180x320", False)):
        cmd = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "lavfi",
               "-i", f"testsrc2=size={size}:rate=24:duration=2"]
        if audio:
            cmd.extend(["-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo:d={1 if name == 'short-audio' else 2}", "-c:a", "aac"])
        subprocess.run(cmd + ["-c:v", "mpeg4", "-q:v", "4", "-movflags", "+faststart",
                              str(folder / (name + ".mp4"))], check=True, timeout=45)
    data = (folder / "ok.mp4").read_bytes()
    (folder / "tail.mp4").write_bytes(data[:len(data)*4//5])
    (folder / "broken.mp4").write_bytes(b"invalid")


if __name__ == "__main__":
    generate(Path(sys.argv[1]))
