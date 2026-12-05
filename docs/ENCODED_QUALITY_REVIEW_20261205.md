# Encoded quality review — December 5, 2026

Technical QA now measures the actual decoded deliverable, not just its storyboard. Run `python -m automate_ytb.encoded_review --video movie.mp4 --report encoded-review.json`. Requirements: Python standard library, FFmpeg and ffprobe. The premium release workflow retains this report and blocks release on incorrect dimensions, codecs, frame rate or audio outside -17 to -12 LUFS and <= -1 dBTP. Near-black, contrast and low-motion samples are advisory; they do not prove artistic quality, explanatory value or correct sound synchronization. Human review remains mandatory.

Local validation on the 32-second ringed-Earth short: 128 sampled frames (4 Hz), no near-black or low-motion runs flagged, -15.03 LUFS, -1.27 dBTP, 2.2 LU range, full decode successful. Local file SHA256 8bb119400cfa34444bf31454759290b883b2175c990c9d419c2affd75cbe0de9. The independently rebuilt public release has a different hash and its own workflow verification.

CI fixes: the premium request preflight requires Pillow for artwork validation. The existing assertion now explicitly permits that single light prerequisite and requires the actual preflight before model-cache restoration and heavyweight installs. Anatomical review archiving uses a narrowly scoped forced add of the intentionally tracked JPG, not a broad gitignore bypass. No changes to the requirement for public-download verification.

Next artistic work: real 3D assets or subject-specific artwork, native-resolution lighting, cause-and-effect motion with authored cues, more expressive original score, human review of English neural narration. This quality gate alone is not an artistic upgrade.
