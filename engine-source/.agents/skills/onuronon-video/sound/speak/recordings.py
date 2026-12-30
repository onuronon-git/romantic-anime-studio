this_is_my_voice_or_i_have_written_permission = False #@param {type:"boolean"}
import json, os, shutil, subprocess, sys
from google.colab import files
from IPython.display import Markdown, display
if not this_is_my_voice_or_i_have_written_permission:
    raise SystemExit("Please tick the permission box first.")
if not os.path.exists("/content/work/check.py"): raise SystemExit("Run Step 1 first.")
SOUND = (".wav", ".mp3", ".m4a", ".flac", ".aac", ".ogg", ".opus", ".wma", ".aif", ".aiff", ".mp4", ".webm")
HERE = "/content/recordings"
print("Choose your recordings: the file training.zip from Claude, or one or more sound files. Press Cancel if they are in the folder 'recordings' already.")
for n in files.upload():
    shutil.move(n, os.path.join(HERE, os.path.basename(n)))
have = [n for n in os.listdir(HERE) if n.lower().endswith(SOUND + (".zip",))]
if not have: raise SystemExit("There is no recording yet. Run this step again and choose your files.")
print("Checking", ", ".join(sorted(have)), "...")
p = subprocess.run(["/content/env/bin/python", "/content/work/check.py", HERE, "/content/work/lines.json", "/content/work", "/content/ears"], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
if p.returncode:
    print(p.stdout[-3000:]); raise SystemExit("This step failed. Please copy the text above and send it to Claude.")
R = json.load(open("/content/work/report.json", encoding="utf-8"))
display(Markdown(open("/content/work/report.md", encoding="utf-8").read()))
print({"full": "Enough for the full training. Go on with Step 3.",
       "light": "Enough for a gentle training. Go on with Step 3. More lines later make it better: add a file and run this step again.",
       "quick": "This is short. Step 3 then uses your best lines as samples, without training. For a training read about 25 lines (2 minutes or more).",
       "none": "Too few lines of the script were found. Is it a recording of the reading script? Run this step again with another file."}[R["level"]])
