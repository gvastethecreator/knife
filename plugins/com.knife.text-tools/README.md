# Text tools

Scripts to process, merge, and edit text files.

## Scripts

### tagmerger-addtag.py

Adds a tag after the first comma in .txt files.

- Format: "foo,bar,baz" -> "foo,<tag>,bar,baz"
- Input: directory plus tag
- Recursive

### tagmerger-blip2.py

Merges BLIP2 captions with existing .txt files.

- Needs blip2_caption.csv in the directory
- Output: merged files in results/

### txt100.py

Splits TXT files into 100-line chunks with a curses TUI.

- Output: processed_#.txt in processed/

### wdtag.py

Joins several .txt files, drops duplicates, and writes one file named from the current folder.
