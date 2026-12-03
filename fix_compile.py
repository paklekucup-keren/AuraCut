from pathlib import Path
p=Path("videomator/app/src/main/java/org/videomator/data/engine/video/ParticleRenderer.kt")
s=p.read_text()
s=s.replace("0xff51afd7ed558ccdl", "-49064778989728563L")
s=s.replace("0xff51afd7ed558ccdL", "-49064778989728563L")
s=s.replace("0xc4ceb9fe1a85ec53L", "-4265267296055464877L")
p.write_text(s)
