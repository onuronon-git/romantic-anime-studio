"""Runs inside Colab. Reads /content/work/jobs.json and the voice samples, writes result/KEY_TRY.flac and result/list.json. Finished tries are kept, so a broken run goes on where it stopped."""
import hashlib, json, os, statistics, sys, threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np, soundfile as sf
from maya3 import Maya3TTS
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from choose import choose
W = os.environ.get("SPEAK_WORK", "/content/work"); V, OUT = f"{W}/voice", f"{W}/result"
J = json.load(open(f"{W}/jobs.json", encoding="utf-8")); extra = json.load(open(f"{W}/extra.json")) if os.path.exists(f"{W}/extra.json") else {}
os.makedirs(OUT, exist_ok=True)
MODEL = "maya-research/maya2-native"
if J.get("trained"):      # the trained layers of this voice go into a copy of the model
    import lora
    from maya3 import hub
    f = f"{V}/trained.safetensors"
    if not os.path.exists(f) or hashlib.sha256(open(f, "rb").read()).hexdigest() != J["trained"]: raise SystemExit("The trained part of this voice is missing or is another one. Upload trained.safetensors of this voice again.")
    print("Putting your trained voice into the model ...", flush=True); MODEL = lora.merge(hub.resolve(MODEL)["ckpt"], f, os.environ.get("SPEAK_TRAINED", "/content/model_trained"), J.get("strength", 1.))
tts = Maya3TTS.from_pretrained(MODEL, max_seats=4)
have, prints = [], {}
for n in sorted(os.listdir(V)) if os.path.isdir(V) else []:
    n = os.path.splitext(n)[0]
    if not os.path.exists(f"{V}/{n}.wav") or n in have: continue
    tts.register_voice("own_" + n, ref_audio=f"{V}/{n}.wav", ref_text=open(f"{V}/{n}.txt", encoding="utf-8").read().strip(), lang=n[:2]); have.append(n)
print("Voice samples:", ", ".join(have) or "none, the ready voice Anirban speaks", flush=True)
def fingerprint(x): return tts.engine.call(lambda: tts._embed(np.asarray(x, np.float32)))
for n in have: prints[n] = fingerprint(sf.read(f"{V}/{n}.wav", dtype="float32")[0])
old = {(r["id"], r["take"]): r for r in json.load(open(f"{OUT}/list.json", encoding="utf-8"))["takes"]} if os.path.exists(f"{OUT}/list.json") else {}
tone = json.load(open(f"{OUT}/list.json", encoding="utf-8")).get("tone") if old else None
R, lock = {}, threading.Lock(); todo = [(q, k) for q in J["lines"] for k in range(q.get("first", 1), q.get("first", 1) + J["takes"] + extra.get(str(q["id"]), 0))]
def store():
    good = [r for r in R.values() if r.get("file") and "words" not in r]      # judge.py has scored the others already
    for l in ("bn", "en"):
        A = [r for r in good if r["lang"] == l]; m = statistics.median(r["pace"] for r in A) if A else 1
        for r in A:      # likeness to the sample; minus points for a strange speed or an end that was cut
            f = r["pace"] / m; r["score"] = round(r["like"] - (.3 if len(A) > 3 and not .6 < f < 1.7 else 0) - (0 if r["ended"] else .3), 3)
    s = [r["score"] for r in R.values() if r.get("file")]; tmp = f"{OUT}/list.tmp"
    json.dump(dict(voice=J["voice"], stamp=J["stamp"], tone=tone, weak=round(statistics.median(s) - .25, 3) if s else 0, takes=sorted(R.values(), key=lambda r: (r["id"], r["take"]))), open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, f"{OUT}/list.json")
def one(job):
    q, k = job; key = (q["id"], k); ref = choose(have, q["lang"], q["feeling"]); r = dict(id=q["id"], key=q["key"], take=k, lang=q["lang"], feeling=q["feeling"], text=q["text"], sample=ref or "Anirban")
    if key in old and old[key].get("file") and os.path.exists(f"{OUT}/{old[key]['file']}"): r = old[key]
    else:
        try:
            said = f"[{q['feeling']}] {q['text']}" if q["feeling"] else q["text"]
            x, info = tts.generate(said, lang=q["lang"], voice="own_" + ref if ref else "Anirban", normalize=True, seed=1000 * k + q["id"], return_info=True)
            if len(x) < 4800: raise RuntimeError("no sound came out")
            name = f"{q['key']}_{k}.flac"; sf.write(f"{OUT}/{name}", x, 24000)
            r.update(file=name, seconds=round(len(x) / 24000, 2), pace=round(len(q["text"]) / (len(x) / 24000), 2), like=round(float(np.dot(fingerprint(x), prints[ref])), 3) if ref else 0., ended="aeos" in str(info.get("reason", "aeos")))
        except Exception as e: r["error"] = f"{type(e).__name__}: {e}"[:300]
    with lock:
        R[key] = r; n = len(R)
        if n % 10 == 0 or n == len(todo): store()
        print(f"{n} of {len(todo)}", flush=True)
with ThreadPoolExecutor(4) as pool: list(pool.map(one, todo))
store(); tts.close()
