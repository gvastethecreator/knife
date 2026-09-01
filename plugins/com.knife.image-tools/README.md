# Image tools

Scripts for image processing, analysis, and organization.

## Scripts

### heic-converter.py

Converts HEIC files to JPG recursively.

- Input: directory path
- Output: JPG files next to the original HEIC files
- Dependencies: pillow

### image-investigator.py

Finds corrupt images and classifies PNG files by metadata.

- Detect corruption, search Model hash, move/trash/show metadata
- Input: image directory
- Dependencies: pillow, pypng, send2trash, tqdm, colorama, prompt_toolkit

### image-renamer.py

Bulk-renames images from EXIF/PNG metadata.

- Format: YYYY-MM-DD Folder #### - Prompt [Model].ext
- Input: image directory
- Dependencies: pillow, colorama, termcolor

### image-sorter.py

Organizes images by date at several granularities.

- Options: year, quarter, 4/6 months, month, week
- Conversion: JPG/PNG/original with EXIF preserved
- Dependencies: pillow, piexif, colorama, tqdm, send2trash, inquirer
