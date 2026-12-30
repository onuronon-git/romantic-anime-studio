import base64, html, json, subprocess
from IPython.display import HTML, display
def make():
    print("Making the voice. The first minutes are for loading ...")
    p = subprocess.Popen(["/content/env/bin/python", "/content/work/worker.py"], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); log = []
    for line in p.stdout:
        log.append(line)
        if line.startswith("Voice samples"): print(line.strip())
        if " of " in line[:14]: print("\r" + line.strip() + " tries    ", end="")
    if p.wait():
        print("\n" + "".join(log)[-3000:])
        raise SystemExit("This step failed. Please copy the text above and send it to Claude. Finished lines are kept.")
    print("\nListening to every try and finishing the sound ...")
    p = subprocess.run(["/content/env/bin/python", "/content/work/judge.py"], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode: print(p.stdout[-1500:]); print("The finishing step did not work; you hear the sound without it. Please send this text to Claude. The page goes on.")
    elif "Without finishing" in p.stdout: print(next(l for l in p.stdout.splitlines() if "Without finishing" in l), "(please tell Claude)")
    R = json.load(open("/content/work/result/list.json", encoding="utf-8"))["takes"]
    best = {}
    for r in R:
        if r.get("file") and r["score"] > best.get(r["id"], {"score": -9})["score"]: best[r["id"]] = r
    h = "<p style='font:15px sans-serif'>The yellow try is chosen. Write down the lines where you prefer another one.</p><table style='font:15px sans-serif'>"
    for i in sorted({r["id"] for r in R}):
        T = [r for r in R if r["id"] == i]
        h += f"<tr><td>{i}</td><td><b>{html.escape(T[0]['feeling'])}</b> {html.escape(T[0]['text'])}</td>"
        for r in T:
            if r.get("file"):
                mp3 = subprocess.run(["ffmpeg", "-v", "error", "-i", "/content/work/result/" + r["file"], "-f", "mp3", "-b:a", "160k", "-"], capture_output=True, check=True).stdout
                h += f"<td style='background:{'#ffe082' if best.get(i) is r else 'none'}'>try {r['take']}<br><audio controls preload='none' style='width:220px' src='data:audio/mpeg;base64,{base64.b64encode(mp3).decode()}'></audio></td>"
            else: h += f"<td>try {r['take']} failed: {html.escape(r['error'])}</td>"
        h += "</tr>"
    display(HTML(h + "</table>"))
