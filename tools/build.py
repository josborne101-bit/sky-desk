"""Fetch NASA / JPL / NOAA data and write it into site/ for the Sky Desk page.

Run: python tools/build.py [API_KEY]
Each source is fetched on its own; a source that fails keeps its previous file.
"""
import json, sys, os, datetime as dt, urllib.request, urllib.parse

KEY = sys.argv[1] if len(sys.argv) > 1 else (os.environ.get("NASA_API_KEY") or "DEMO_KEY")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
DATA, IMG = os.path.join(ROOT, "data"), os.path.join(ROOT, "img")
os.makedirs(DATA, exist_ok=True); os.makedirs(IMG, exist_ok=True)
TODAY = dt.date.today()
log = []


def get(url, raw=False, timeout=90):
    req = urllib.request.Request(url, headers={"User-Agent": "sky-desk-builder"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        b = r.read()
    return b if raw else json.loads(b)


def save(name, obj):
    with open(os.path.join(DATA, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, separators=(",", ":"))


def step(name):
    def wrap(fn):
        try:
            fn(); log.append(f"ok   {name}")
        except Exception as e:  # keep going; old file stays
            log.append(f"FAIL {name}: {e}")
        return fn
    return wrap


now = {"built": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")}
old = os.path.join(DATA, "now.json")
if os.path.exists(old):
    try:
        now = {**json.load(open(old, encoding="utf-8")), "built": now["built"]}
    except Exception:
        pass


@step("asteroid close approaches 1950-2100")
def _():
    d = get("https://ssd-api.jpl.nasa.gov/cad.api?dist-max=0.05&date-min=1950-01-01&date-max=2100-01-01&diameter=true")
    f = d["fields"]; i = {k: f.index(k) for k in ("des", "cd", "dist", "v_rel", "h")}
    di = f.index("diameter") if "diameter" in f else None
    rows = []
    for r in d["data"]:
        rows.append([r[i["des"]], r[i["cd"]][:17], round(float(r[i["dist"]]), 6),
                     round(float(r[i["v_rel"]]), 2), float(r[i["h"]]) if r[i["h"]] else None,
                     float(r[di]) if di is not None and r[di] else None])
    save("cad.json", rows)
    mon = {m: n for n, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
    def day(r):
        y, m, d_ = r[1][:11].split("-"); return dt.date(int(y), mon[m], int(d_))
    now["upcoming"] = [r for r in rows if TODAY - dt.timedelta(days=7) <= day(r) <= TODAY + dt.timedelta(days=60)]


@step("fireballs")
def _():
    d = get("https://ssd-api.jpl.nasa.gov/fireball.api")
    f = d["fields"]; rows = []
    for r in d["data"]:
        o = dict(zip(f, r))
        lat = float(o["lat"]) * (1 if o["lat-dir"] == "N" else -1) if o["lat"] else None
        lon = float(o["lon"]) * (1 if o["lon-dir"] == "E" else -1) if o["lon"] else None
        rows.append([o["date"][:16], lat, lon, float(o["impact-e"]),
                     float(o["alt"]) if o["alt"] else None, float(o["vel"]) if o["vel"] else None])
    save("fireballs.json", rows)


@step("EONET open events")
def _():
    d = get("https://eonet.gsfc.nasa.gov/api/v3/events?status=open&days=120")
    ev = []
    for e in d["events"]:
        g = e["geometry"][-1]; c = g["coordinates"]
        if g["type"] == "Polygon":
            pts = c[0]; c = [sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)]
        ev.append({"t": e["title"], "c": e["categories"][0]["id"], "cn": e["categories"][0]["title"],
                   "d": g["date"][:10], "lon": c[0], "lat": c[1], "u": e["sources"][0]["url"] if e["sources"] else e["link"]})
    now["events"] = ev


@step("Kp forecast (NOAA SWPC)")
def _():
    d = get("https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json")
    now["kp"] = [[r["time_tag"][:16], r["kp"], r["observed"]] for r in d]


@step("geomagnetic storms, last 60 days (DONKI)")
def _():
    s = (TODAY - dt.timedelta(days=59)).isoformat()
    d = get(f"https://api.nasa.gov/DONKI/GST?startDate={s}&endDate={TODAY}&api_key={KEY}")
    now["gst"] = [{"t": g["startTime"][:16], "kp": max(k["kpIndex"] for k in g["allKpIndex"]), "u": g["link"]} for g in d]


@step("EPIC latest Earth image")
def _():
    d = get("https://epic.gsfc.nasa.gov/api/natural")[0]
    day = d["date"][:10].replace("-", "/")
    b = get(f"https://epic.gsfc.nasa.gov/archive/natural/{day}/jpg/{d['image']}.jpg", raw=True, timeout=120)
    open(os.path.join(IMG, "earth.jpg"), "wb").write(b)
    p = d["dscovr_j2000_position"]
    now["epic"] = {"date": d["date"], "lat": d["centroid_coordinates"]["lat"], "lon": d["centroid_coordinates"]["lon"],
                   "km": round((p["x"] ** 2 + p["y"] ** 2 + p["z"] ** 2) ** .5)}


save("now.json", now)
print("\n".join(log))
