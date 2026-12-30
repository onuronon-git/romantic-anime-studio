import hashlib, json, os, shutil
from google.colab import files
f, want = "/content/work/voice/trained.safetensors", json.load(open("/content/work/jobs.json", encoding="utf-8"))["trained"]
good = lambda p: os.path.exists(p) and hashlib.sha256(open(p, "rb").read()).hexdigest() == want
if not good(f):
    print("Choose the file trained.safetensors of this voice (folder Voices of your project).")
    for n in files.upload(): shutil.move(n, f)
    if not good(f): raise SystemExit("This is not the trained part of this voice. Run the step again and choose trained.safetensors from the folder of the voice.")
