# VirtualDJ tools

Scripts for VirtualDJ files and data.

## Scripts

### vdj-backup.py

Interactive dated backup of VirtualDJ folders.

- Folders: VirtualDJ and VDJ-BLADE
- Format: FOLDER BACKUP YYYY-MM-DD

### vdj-stemextraction.py

Extracts stems from .vdjstems files to M4A.

- Output: extracted/ (VOCAL, HITHAT, Bass, instruments, Kick)
- Needs ffmpeg on PATH

### vdj-transfer.py

Syncs files between two VirtualDJ installs.

- Directions: A to B or B to A
- Excludes license.dat, .stignore, Desktop.ini, .stfolder, Cache\Covers
- Runs a backup first, then sync
