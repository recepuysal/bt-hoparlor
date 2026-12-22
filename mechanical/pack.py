"""out/*.stl -> viewer/models.js (indeksli, 0.01 mm nicemlenmiş, gzip + base64).

Biçim (küçük uç): her parça = [u32 nv][u32 ni][i32 x,y,z * nv (x100)][u32 idx * ni]
models.js: window.MODELLER = {ad: {b64, nv, ni}}
"""
import base64, gzip, json, struct, sys
from pathlib import Path
import numpy as np

KOK = Path(__file__).resolve().parent.parent
OUT, VW = KOK / "out", KOK / "viewer"


def oku_stl(f):
    b = f.read_bytes()
    n = struct.unpack_from("<I", b, 80)[0]
    a = np.frombuffer(b, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
    return a["v"].reshape(-1, 3)


def paketle(f):
    v = np.round(oku_stl(f) * 100).astype(np.int32)
    u, inv = np.unique(v, axis=0, return_inverse=True)
    tri = inv.reshape(-1, 3)
    tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
    ham = struct.pack("<II", len(u), tri.size) + u.astype("<i4").tobytes() + tri.astype("<u4").tobytes()
    return base64.b64encode(gzip.compress(ham, 9)).decode(), len(u), tri.size


m = {}
for f in sorted(OUT.glob("*.stl")):
    b64, nv, ni = paketle(f)
    m[f.stem] = {"b64": b64, "nv": nv, "ni": ni}
    print(f"{f.stem:22s} {nv:7d} v {ni // 3:7d} ü  {len(b64) / 1024:7.0f} KB")
sahne = json.loads((OUT / "sahne.json").read_text(encoding="utf-8"))
js = "window.MODELLER=" + json.dumps(m) + ";\nwindow.SAHNE=" + json.dumps(sahne, ensure_ascii=False) + ";\n"
(VW / "models.js").write_text(js, encoding="utf-8")
print(f"models.js {len(js) / 1e6:.2f} MB")
