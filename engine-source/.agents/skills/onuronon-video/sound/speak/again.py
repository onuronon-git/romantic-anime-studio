#@markdown Write the numbers of the lines, for example 4, 12. Each one gets two more tries.
lines = "" #@param {type:"string"}
import json, os, re
f = "/content/work/extra.json"
extra = json.load(open(f)) if os.path.exists(f) else {}
known = {str(q["id"]) for q in json.load(open("/content/work/jobs.json", encoding="utf-8"))["lines"]}
wish = re.findall(r"\d+", lines)
if not wish or set(wish) - known:
    raise SystemExit("Write the numbers of lines from the table above.")
for n in set(wish): extra[n] = extra.get(n, 0) + 2
json.dump(extra, open(f, "w"))
make()
