import os, shutil, subprocess
def run(cmd):
    p = subprocess.run(cmd, shell=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode:
        print(p.stdout[-3000:])
        raise SystemExit("This step failed. Please copy the text above and send it to Claude.")
    return p.stdout
if not shutil.which("nvidia-smi"):
    raise SystemExit("No graphics card. Menu Runtime > Change runtime type > L4 GPU > Save. Then run this step again.")
print("Graphics card:", run("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader").strip())
if not os.path.exists("/content/ready"):
    print("Installing the voice tool ...")
    run("pip install -q uv")
    run("rm -rf /content/maya /content/env && git clone -q https://github.com/MayaResearch/maya2-native /content/maya && git -C /content/maya checkout -q c6b376868e268551d065c4206193e96257bef4a1")
    run("uv venv -q -p 3.12 /content/env && uv pip install -q -p /content/env -e /content/maya sherpa-onnx==1.12.40 scipy praat-parselmouth")
    print("Downloading the voice model (about 6 GB) ...")
    run("""/content/env/bin/python -c "from maya3.hub import resolve; resolve('maya-research/maya2-native')" """)
    open("/content/ready", "w").close()
os.makedirs("/content/recordings", exist_ok=True)
os.makedirs("/content/work/voice", exist_ok=True)
os.makedirs("/content/work/result", exist_ok=True)
print("Ready.")
