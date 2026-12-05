"""Encoded Shorts review: sample motion, black frames and measure actual AAC.

This is evidence of technical properties, never a score of artistic quality.
All checks are local, bounded and based on the delivered file, not its storyboard.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess

VERSION = 'encoded-review-v1'
WIDTH, HEIGHT, SAMPLE_FPS = 144, 256, 4
FRAME_BYTES = WIDTH * HEIGHT


def run(args, timeout):
    p = subprocess.run(args, capture_output=True, timeout=timeout, check=False)
    if p.returncode:
        raise RuntimeError(p.stderr.decode('utf-8', 'replace')[-1000:])
    return p


def finite_number(value, name):
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f'Non-finite {name}: absent or silent audio')
    return value


def review(video: Path) -> dict:
    video = video.resolve(strict=True)
    probe = json.loads(run(['ffprobe', '-v', 'error', '-show_format', '-show_streams', '-of', 'json', str(video)], 30).stdout)
    duration = finite_number(probe['format']['duration'], 'duration')
    if not 0 < duration <= 180:
        raise ValueError('Expected a bounded short of at most 180 seconds')
    v = [s for s in probe['streams'] if s['codec_type'] == 'video']
    a = [s for s in probe['streams'] if s['codec_type'] == 'audio']
    if len(v) != 1 or len(a) != 1:
        raise ValueError('Expected exactly one video and one audio stream')
    timeout = max(60, min(600, math.ceil(duration * 6)))
    run(['ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-i', str(video), '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-'], timeout)
    raw = run(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(video), '-map', '0:v:0', '-vf', f'fps={SAMPLE_FPS},scale={WIDTH}:{HEIGHT}:flags=area,format=gray', '-an', '-f', 'rawvideo', '-pix_fmt', 'gray', 'pipe:1'], timeout).stdout
    if not raw or len(raw) % FRAME_BYTES:
        raise ValueError('Missing or incomplete decoded sample frames')
    frames = len(raw) // FRAME_BYTES
    black = still = max_black = max_still = 0
    low_contrast = 0
    differences = []
    prev = None
    for start in range(0, len(raw), FRAME_BYTES):
        frame = raw[start:start + FRAME_BYTES]
        # Black means nearly all pixels are dark, not merely a dark background.
        is_black = sum(x <= 12 for x in frame) / FRAME_BYTES >= .99
        black = black + 1 if is_black else 0
        max_black = max(max_black, black)
        avg = sum(frame) / FRAME_BYTES
        contrast = math.sqrt(sum((x-avg)**2 for x in frame) / FRAME_BYTES)
        low_contrast += contrast < 8
        if prev is not None:
            diff = sum(abs(x-y) for x,y in zip(frame,prev)) / FRAME_BYTES
            differences.append(diff)
            # Very conservative: near-identical downsampled grayscale frames.
            still = still + 1 if diff < .12 else 0
            max_still = max(max_still, still)
        prev = frame
    loudlog = run(['ffmpeg', '-nostdin', '-hide_banner', '-i', str(video), '-map', '0:a:0', '-vn', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json', '-f', 'null', '-'], timeout).stderr.decode('utf-8', 'replace')
    blocks = re.findall(r'\{[^{}]+\}', loudlog)
    if not blocks:
        raise ValueError('No loudness evidence from FFmpeg')
    loud = json.loads(blocks[-1])
    integrated = finite_number(loud['input_i'], 'integrated LUFS')
    peak = finite_number(loud['input_tp'], 'true peak')
    lra = finite_number(loud['input_lra'], 'loudness range')
    warnings, errors = [], []
    if max_black / SAMPLE_FPS >= 1.5:
        warnings.append('Review sustained near-black sample frames')
    if max_still / SAMPLE_FPS >= 2.0:
        warnings.append('Review sustained low-motion section; intentional holds may be valid')
    if low_contrast / frames > .30:
        warnings.append('Review contrast on a phone display')
    if not -17 <= integrated <= -12:
        errors.append('Integrated loudness outside project target (-17 to -12 LUFS)')
    if peak > -1:
        errors.append('Encoded true peak exceeds -1 dBTP')
    if (v[0]['width'],v[0]['height'],v[0]['codec_name'],a[0]['codec_name'],a[0]['channels'],a[0]['sample_rate']) != (1080,1920,'h264','aac',2,'48000'):
        errors.append('Expected 1080x1920 H.264 and 48 kHz stereo AAC')
    from fractions import Fraction
    if abs(float(Fraction(v[0]['avg_frame_rate']))-30) > .01:
        errors.append('Expected 30 FPS')
    h = hashlib.sha256()
    with video.open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return dict(version=VERSION, status='failed' if errors else 'passed',
                sha256=h.hexdigest(), durationSeconds=duration, fullDecodeVerified=True,
                audio=dict(integratedLufs=integrated,truePeakDbtp=peak,loudnessRangeLu=lra),
                visualSamples=dict(sampleFps=SAMPLE_FPS,count=frames, longestNearBlackSeconds=max_black/SAMPLE_FPS,
                                   longestLowMotionSeconds=max_still/SAMPLE_FPS, lowContrastFraction=round(low_contrast/frames,4),
                                   meanAdjacentLumaDifference=round(sum(differences)/max(1,len(differences)),3)),
                errors=errors,warnings=warnings, humanVisualReviewRequired=True, publicationApproved=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--video',type=Path,required=True)
    p.add_argument('--report',type=Path,required=True)
    args = p.parse_args()
    result=review(args.video)
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='passed' else 2


if __name__ == '__main__':
    raise SystemExit(main())