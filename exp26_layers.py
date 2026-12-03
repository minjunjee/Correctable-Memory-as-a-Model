import json, os, re, sys
sys.path.insert(0, os.getcwd())
import torch
from exp26_merge_norm import base, load, OUT
pre, w, e = base(), load("world"), load("editonly")
keys = [k for k in w if k in pre and w[k].shape == pre[k].shape]
per = {}
for k in keys:
    m = re.search(r"layers\.(\d+)\.", k)
    g = int(m.group(1)) if m else ("embed" if "embed" in k else "other")
    a = per.setdefault(g, [0.0, 0.0, 0.0])
    t0, tE = (w[k] - pre[k]).flatten(), (e[k] - pre[k]).flatten()
    a[0] += float(t0 @ t0); a[1] += float(tE @ tE); a[2] += float(t0 @ tE)
rows = {str(g): {"norm_ratio": round((a[0] / a[1]) ** 0.5, 3), "cosine": round(a[2] / (a[0] * a[1]) ** 0.5, 3)} for g, a in sorted(per.items(), key=lambda x: (isinstance(x[0], str), x[0]))}
res = json.load(open(OUT)); res["by_layer"] = rows; json.dump(res, open(OUT, "w"), indent=1)
print(json.dumps(rows))
