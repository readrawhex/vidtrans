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
import math
from pathlib import Path
from pydub import AudioSegment
from moviepy import AudioFileClip, VideoFileClip, concatenate_videoclips, vfx


def get_transients(audio: AudioSegment, threshold: float, cooldown: int = 10, min_db: float = -20.0) -> list:
    """
    Returns a list of transient index locations in AudioSegment `clip`.
    """
    a = 0.95
    max_deriv = 0.1
    ref = max(frame.rms for frame in audio)

    transients = []
    baseline = audio[0].rms
    cool = 0
    bar = progressbar.ProgressBar(max_value=len(audio)).start()
    for i in range(1, len(audio)):
        baseline = a * baseline + (1 - a) * audio[i].rms
        ratio = audio[i].rms / (baseline + 1e-9)
        deriv = audio[i].rms - audio[i - 1].rms
        rms_db = 20 * math.log10((audio[i].rms / ref) + 1e-12)
        if cool == 0:
            if ratio > threshold and deriv > max_deriv and rms_db >= min_db:
                transients.append(i)
                cool = cooldown
        else:
            cool -= 1
        bar.update(i)
    bar.finish()

    if len(audio) - 1 not in transients:
        transients.append(len(audio) - 1)

    return transients


def slowdown(subclip: VideoFileClip) -> VideoFileClip:
    """
    Slowdown clip and return it as new VideoFileClip of
    the same length.
    """
    return subclip.with_effects([vfx.AccelDecel(abruptness=2, soonness=0.8)])


def speedup(subclip: VideoFileClip) -> VideoFileClip:
    """
    Speedup clip and return it as a new VideoFileClip of
    the same length.
    """
    return subclip.with_effects([vfx.AccelDecel(abruptness=-0.6, soonness=3)])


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
        "-a",
        "--audio",
        type=str,
        help="[REQUIRED] audio file to overlay / use in transient detection",
    )
    parser.add_argument(
        "-t",
        "--threshold",
        type=float,
        default=2.0,
        help="set RMS ratio threshold for transient detection [def=2.0]",
    )
    parser.add_argument(
        "-c",
        "--cooldown",
        type=int,
        default=50,
        help="set cooldown between transient detection (ms) [def=50]",
    )
    parser.add_argument(
        "-d",
        "--db",
        type=float,
        default=14.0,
        help="minimum NEGATIVE db for transient [def=14.0]",
    )
    parser.add_argument("-o", "--output", type=str, help="name of output video file")
    parser.add_argument(
        "-r",
        "--randomize",
        action="store_true",
        help="randomize next selected video to subclip at transient",
    )
    parser.add_argument(
        "--slowdown",
        action="store_true",
        help="apply slow down effect to subclips",
    )
    parser.add_argument(
        "--speedup",
        action="store_true",
        help="apply speed up effect to subclips",
    )
    parser.add_argument(
        "--linear-subclips",
        action="store_true",
        help="do not randomize next subclip location from same video",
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
        audio_transients = [x / 1000.0 for x in get_transients(audio, args.threshold, cooldown=args.cooldown, min_db=-args.db)]
        print(f"total len: {len(audio) / 1000.0}s\ttransients: {len(audio_transients)}")

        # videos is a tuple of (VideoFileClip, last_location, duration)
        print("[-] resizing / clipping videos...")
        videos = [(VideoFileClip(args.video_files[0], audio=False), 0.0)]
        dims = (videos[0][0].w, videos[0][0].h)
        videos += [
            (VideoFileClip(x, audio=False).resized(dims), 0.0)
            for x in args.video_files[1:]
        ]
        videos = [(v[0], v[1], v[0].duration) for v in videos]

        clips = []
        i = 0
        last_t = 0
        bar = progressbar.ProgressBar(max_value=len(audio_transients)).start()
        i_choices = range(0, len(videos))
        for j, t in enumerate(audio_transients):
            diff = t - last_t
            last_t = t

            # make sure to not clip past duration of vid
            if videos[i][1] + diff <= videos[i][2]:
                subclip = videos[i][0].subclipped(videos[i][1], videos[i][1] + diff)
            else:
                subclip = videos[i][0].subclipped(videos[i][2] - diff, videos[i][2])

            # select next subclip location
            if not args.linear_subclips:
                videos[i] = (videos[i][0], random.random() * videos[i][2], videos[i][2])
            else:
                videos[i] = (videos[i][0], videos[i][1] + diff, videos[i][2])

            # process video effects
            if args.slowdown:
                subclip = slowdown(subclip)
            if args.speedup:
                subclip = speedup(subclip)

            clips.append(subclip)
            if args.randomize:
                i = random.choices(i_choices, k=1)[0]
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
