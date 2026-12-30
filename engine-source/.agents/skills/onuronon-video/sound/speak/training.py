import base64, html, json, os, subprocess
from IPython.display import HTML, display
if not os.path.exists("/content/work/clips/meta.json"): raise SystemExit("Run Step 2 first.")
if json.load(open("/content/work/report.json"))["level"] == "none": raise SystemExit("There are too few good lines. Add recordings in Step 2.")
def work(*a):
    p = subprocess.Popen(["/content/env/bin/python", *a], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); log = []
    for l in p.stdout:
        log.append(l)
        if l.startswith(("before:", "round", "Best", "It no", "Short", "Speaking", "Chosen")) or " clips, " in l: print(l.strip()[:200])
    if p.wait():
        print("".join(log)[-3500:]); raise SystemExit("This step failed. Please copy the text above and send it to Claude.")
if not os.path.exists("/content/work/trained/train.json"):
    print("Working. Lower numbers are better ..."); work("/content/work/train.py")
work("/content/work/compare.py")
J = json.load(open("/content/work/compare/list.json", encoding="utf-8")); Q = json.load(open("/content/work/trained/train.json", encoding="utf-8"))["test"]
def player(f):
    mp3 = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-f", "mp3", "-b:a", "160k", "-"], capture_output=True, check=True).stdout
    return f"<audio controls preload='none' style='width:210px' src='data:audio/mpeg;base64,{base64.b64encode(mp3).decode()}'></audio>"
h = "<p style='font:15px sans-serif'>These lines were never used in the training. The yellow voice is chosen.</p><table style='font:15px sans-serif'><tr><th></th><th>your recording</th>" + "".join(f"<th style='background:{'#ffe082' if w == J['chosen'] else 'none'}'>{w}<br>likeness {s['like']:.2f}, words {s['words']:.2f}</th>" for w, s in J["summary"].items()) + "</tr>"
for i, q in enumerate(Q):
    h += f"<tr><td><b>{html.escape(q['feeling'])}</b> {html.escape(q['text'])}</td><td>{player('/content/work/clips/' + q['file'])}</td>"
    for w in J["summary"]:
        h += "<td>" + "<br>".join(player("/content/work/compare/" + r["file"]) for r in J["takes"] if r["line"] == i and r["way"] == w and r.get("file")) + "</td>"
    h += "</tr>"
display(HTML(h + "</table>"))
