# Video tools

Scripts to process, analyze, and organize MP4 files.

## Scripts

### media-extractframe.py

Extracts 4 random frames from each MP4/GIF.

- Output: PNG files in extract/

### mp4-aspect-ratio-organizer.py

Sorts videos into folders by aspect ratio.

- Categories: 16:9 (>=1.78), 1:1 (>=1.05), Vertical (<1.05)

### mp4-bw-organizer.py

Adds [bn] or [color] tags by a grayscale heuristic.

### mp4-loops30-processor.py

Builds loops and removes audio.

- <30s: repeat to about 30s
- 30-60s: duplicate
- >=60s: unchanged
- Output: processed/, errors in processed/with errors/
