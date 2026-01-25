# vidtrans

*concat subclipped video at audio transients*

---

Mostly a tool I'm using for artsy music visual creation. Uses 
[moviepy](https://github.com/Zulko/moviepy), which could probably be cut
out to improve performance by just calling on `ffmpeg` directly, but for
right now I'm not too worried about it.

## usage

```bash
usage: vidtrans.py [-h] [-a AUDIO] [-t THRESHOLD] [-c COOLDOWN] [-d DB]
                   [-o OUTPUT] [-r] [--slowdown] [--speedup]
                   [--linear-subclips]
                   video_files [video_files ...]

concat video at audio transients

positional arguments:
  video_files           audio files to slice

options:
  -h, --help            show this help message and exit
  -a AUDIO, --audio AUDIO
                        [REQUIRED] audio file to overlay / use in transient
                        detection
  -t THRESHOLD, --threshold THRESHOLD
                        set RMS ratio threshold for transient detection
                        [def=2.0]
  -c COOLDOWN, --cooldown COOLDOWN
                        set cooldown between transient detection (ms) [def=50]
  -d DB, --db DB        minimum NEGATIVE db for transient [def=14.0]
  -o OUTPUT, --output OUTPUT
                        name of output video file
  -r, --randomize       randomize next selected video to subclip at transient
  --slowdown            apply slow down effect to subclips
  --speedup             apply speed up effect to subclips
  --linear-subclips     do not randomize next subclip location from same video
```
