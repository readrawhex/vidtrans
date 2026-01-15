"""
Slice multiple videos into a single clip at detected transient points
in audio clip. Requires at least two video files and an audio file to
overlay
"""

import argparse
import argcomplete
import sys
import numpy as np
import progressbar
import random
from pathlib import Path
from pydub import AudioSegment
from moviepy import AudioFileClip, VideoFileClip, concatenate_videoclips


def get_transients(audio: AudioSegment, threshold: float, cooldown: int = 10, max_deriv: float = 0.1) -> list:
    """
    Returns a list of transient index locations in AudioSegment `clip`.
    """
    transients = []
    baseline = audio[0].rms
    a = 0.93
    max_deriv = 0.1
    cool = 0

    bar = progressbar.ProgressBar(max_value=len(audio)).start()
    for i in range(1, len(audio)):
        baseline = a * baseline + (1 - a) * audio[i].rms
        ratio = audio[i].rms / (baseline + 1e-9)
        deriv = audio[i].rms - audio[i - 1].rms
        if cool == 0:
            if ratio > threshold and deriv > max_deriv:
                transients.append(i)
                cool = cooldown
        else:
            cool -= 1
        bar.update(i)
    bar.finish()

    if len(audio) - 1 not in transients:
        transients.append(len(audio) - 1)

    return transients


def check_path(path: str) -> bool:
    """
    Check that the path exists and is a valid file.
    """
    p = Path(path)
    if not p.exists():
        raise Exception(f"file '{a}' does not exist")
    if not p.is_file():
        raise Exception(f"file '{a}' is not a valid file")
    return True


def main():
    parser = argparse.ArgumentParser(description="concat video at audio transients")
    parser.add_argument(
        "-t",
        "--threshold",
        type=float,
        default=2.0,
        help="set threshold for transient detection",
    )
    parser.add_argument(
        "-c",
        "--cooldown",
        type=int,
        default=50,
        help="set cooldown for transient detection (ms)",
    )
    parser.add_argument(
        "-a",
        "--audio",
        type=str,
        help="audio file to overlay / use in transient detection",
    )
    parser.add_argument("-o", "--output", type=str, help="name of output video file")
    parser.add_argument(
        "-r",
        "--randomize",
        action="store_true",
        help="randomize next video to take slice from",
    )
    parser.add_argument(
        "-d",
        "--max-deriv",
        type=float,
        default=0.5,
        help="max volume derivative (for fine, fine tuning)"
    )
    parser.add_argument("video_files", nargs="+", help="audio files to slice")
    argcomplete.autocomplete(parser)
    args = parser.parse_args()

    try:
        if args.audio in [None, ""]:
            raise (Exception("must provide an audio file with '-a' option"))
        check_path(args.audio)

        for a in args.video_files:
            check_path(a)

        print("[-] getting transients...")
        audio = AudioSegment.from_file(args.audio, args.audio.split(".")[-1])
        audio_transients = [x / 1000.0 for x in get_transients(audio, args.threshold, cooldown=args.cooldown, max_deriv=args.max_deriv)]
        print(f"total len: {len(audio) / 1000.0}s\ttransients: {len(audio_transients)}")

        # videos is a tuple of (VideoFileClip, last_location)
        print("[-] resizing / clipping videos...")
        videos = [(VideoFileClip(args.video_files[0], audio=False), 0.0)]
        dims = (videos[0][0].w, videos[0][0].h)
        videos += [
            (VideoFileClip(x, audio=False).resized(dims), 0.0)
            for x in args.video_files
        ]

        clips = []
        i = 0
        last_t = 0
        bar = progressbar.ProgressBar(max_value=len(audio_transients)).start()
        for j, t in enumerate(audio_transients):
            diff = t - last_t
            last_t = t
            clips.append(videos[i][0].subclipped(videos[i][1], videos[i][1] + diff))
            videos[i] = (videos[i][0], videos[i][1] + diff)
            if args.randomize:
                i = random.choices([x for x in list(range(0,len(videos))) if x != i], k=1)[0]
            else:
                i = (i + 1) % len(videos)
            bar.update(j)
        bar.finish()

        full_video = concatenate_videoclips(clips, method="chain")
        full_video.audio = AudioFileClip(args.audio)
        full_video.write_videofile(
            "output.mp4",
            codec="libx264",
            preset="veryfast",
            audio_codec="aac",
            threads=8,
        )
    except Exception as e:
        raise(e)
        print(f"failure: {e}", file=sys.stderr)
        parser.print_help(sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
