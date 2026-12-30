#@markdown Leave "chosen" if you agree with the yellow column. If your ears prefer another one, choose it here.
voice = "chosen" #@param ["chosen", "before", "half", "full"]
import json, os, shutil, subprocess
from google.colab import files
if not os.path.exists("/content/work/compare/list.json"): raise SystemExit("Run Step 3 first.")
J = json.load(open("/content/work/compare/list.json"))
way = J["chosen"] if voice == "chosen" else voice
if way not in J["summary"]: raise SystemExit("There is no trained version of this recording. Choose \"chosen\".")
subprocess.run(["/content/env/bin/python", "/content/work/compare.py", "use", way], check=True)
subprocess.run("cd /content/work && rm -f /content/voice.zip && zip -qr /content/voice.zip voice compare", shell=True, check=True)
files.download("/content/voice.zip")
print("Saved as voice.zip. When it is on your computer: menu Runtime > Disconnect and delete runtime.")
