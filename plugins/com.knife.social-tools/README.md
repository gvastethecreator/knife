# Social tools

Scripts to check and manage social-network presence.

## users.py

Checks handle availability on several platforms.

- Platforms: X (Twitter), Instagram, GitHub, YouTube, TikTok
- Input: handles from a file or generated patterns
- Output: console table plus availability.csv
- Parallel requests with aiohttp
- Dependencies: aiohttp, asyncio, csv

## Platform rules

- X: 15 characters or fewer, letters/numbers (avoid "_")
- GitHub: 39 characters or fewer, letters/numbers/-
- YouTube: 3-30 characters, letters/numbers
- TikTok: letters/numbers
- Instagram: 30 characters or fewer, letters/numbers
