# scripts

Small file tools I use on Windows. The one I reach for most often makes a contact sheet.

~~~sh
python -m pip install -r requirements.txt
python tools.py sheet examples -o out/sheet --apply
~~~

![Contact sheet made from the twelve images in examples](docs/sheet.png)

## Preview a batch rename

~~~sh
python tools.py rename examples --prefix coast
~~~

~~~text
afterglow.png  →  coast_0001.png
cliffs.png     →  coast_0002.png
dusk.png       →  coast_0003.png
~~~

Add `-o out/renamed --apply` to write copies. The output directory must be new. Name collisions within the batch get a numeric suffix.

## Compare two folders

Save a manifest outside the source folder. Then compare it with the renamed copies.

~~~sh
python manifest.py save examples before.json
python tools.py rename examples --prefix coast -o out/coast --apply
python manifest.py diff before.json out/coast
python manifest.py info examples
~~~

The example reports twelve moves. A move needs exactly one missing path and one new path with matching content. Ambiguous copies stay in the added and missing lists. `diff` prints JSON and exits with 1 if anything changed.

## Other jobs

These commands default to the top level. Add `--recursive` to include subfolders. Commands that write files show a preview until you pass `--apply`.

| Job | Command |
| --- | --- |
| Find identical files | `python tools.py duplicates examples --recursive` |
| Collect files from subfolders | `python tools.py flatten examples --recursive` |
| Sort by type | `python tools.py sort examples` |
| Fit the long edge into 480 px | `python tools.py resize examples --size 480` |
| Convert WebP to PNG | `python tools.py webp-to-png images` |
| Combine CSVs with matching headers | `python tools.py merge-csv tables` |
| Convert text files to UTF-8 | `python tools.py utf8 texts` |
| Extract the first audio track | `python tools.py extract-audio videos` |
| Encode H.264 video | `python tools.py compress-video videos` |

The last two commands need FFmpeg. Contact sheets take up to 400 images and use the first frame of animations. The duplicate scan skips hashing files with a unique size. CSV previews check headers and row widths.

Two read-only PowerShell scripts show free space and the largest files in a folder.

~~~powershell
./windows/disk_usage.ps1
./windows/list_large_files.ps1 -Folder examples -Count 5
~~~

Tested with Python 3.13. Run `python -m pip install pytest` and `python -m pytest -q`.
