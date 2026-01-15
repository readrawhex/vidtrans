# vidtrans

*concat subclipped video at audio transients*

---

Mostly a tool I'm using for artsy music visual creation. Uses 
[moviepy](https://github.com/Zulko/moviepy), which could probably be cut
out to improve performance by just calling on `ffmpeg` directly, but for
right now I'm not too worried about it.

## usage

```bash
$ python3 vidtrans.py --help
usage: vidtrans.py [-h] [-t THRESHOLD] [-c COOLDOWN] [-a AUDIO] [-o OUTPUT] [-r] [-d MAX_DERIV] video_files [video_files ...]

concat video at audio transients

positional arguments:
  video_files           audio files to slice

options:
  -h, --help            show this help message and exit
  -t THRESHOLD, --threshold THRESHOLD
                        set threshold for transient detection
  -c COOLDOWN, --cooldown COOLDOWN
                        set cooldown for transient detection (ms)
  -a AUDIO, --audio AUDIO
                        audio file to overlay / use in transient detection
  -o OUTPUT, --output OUTPUT
                        name of output video file
  -r, --randomize       randomize next video to take slice from
  -d MAX_DERIV, --max-deriv MAX_DERIV
                        max volume derivative (for fine, fine tuning)
```
