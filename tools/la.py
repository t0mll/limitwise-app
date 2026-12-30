#!/usr/bin/env python3
"""Los Angeles' speed cameras, from LADOT's public map layer: one point per site (a camera each way).

build.py uses sites() on the file fetch.py downloaded. On its own, this script brings the Los Angeles
part of a published camera list up to date, which the website's daily job does (site/.github):

    python3 -I la.py --update data/cameras.json

Standard library only. It downloads one public file and changes nothing but the list it's given.
"""
import datetime, json, os, re, sys, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
SERVICES = "https://services.arcgis.com/G3nmNsarwQblLhip/arcgis/rest/services"
QUERY = "/query?" + urllib.parse.urlencode({"where": "1=1", "outFields": "*", "outSR": "4326", "f": "geojson"})
# The road's line, from the way its cameras face ("EB 3172 W 3RD ST"); la.json has the streets at a slant.
AXIS = {"NB": 0, "SB": 0, "EB": 90, "WB": 90}
BOX = (33.7, -118.7, 34.35, -118.1)


def phase(status):
    """"Under Construction" -> soon, "Warning Live" -> warning, anything else live -> on."""
    s = (status or "").lower()
    if "construction" in s or "install" in s:
        return "soon"
    if "warning" in s:
        return "warning"
    if "live" in s or "citation" in s or "active" in s:
        return "on"
    raise SystemExit(f"Los Angeles: a new status, {status!r}. Check LADOT's map and teach phase() about it.")


def sites(features, first, today):
    """The layer's sites as cameras on the day `today` ("2026-12-29"). `first` is la.json: the first sites, whose fines have a date,
    the streets that run at a slant, and those that bend just before their camera."""
    out, seen = [], set()
    for f in sorted(features, key=lambda f: f["properties"].get("FID") or 0):
        if not f.get("geometry") or f["geometry"].get("type") != "Point":
            continue
        p = f["properties"]
        lon, lat = f["geometry"]["coordinates"][:2]
        limit = p.get("Speed_Limi")
        fix = next((m for m in first["mislabelled"] if m["id"] == p["ID"] and abs(m["at"][0] - lat) < 0.002 and abs(m["at"][1] - lon) < 0.002), None)
        # Two sites with the same number: the second gets a letter.
        cid = f"la-{fix['is'] if fix else p['ID']}"
        while cid in seen:
            cid += "b"
        seen.add(cid)
        c = {"id": cid, "kind": "speed", "at": [round(lat, 6), round(lon, 6)], "road": (p.get("Street_Seg") or "").strip(),
             "place": " to ".join(x.strip() for x in (p.get("From_"), p.get("To_")) if x) or None,
             "limit": int(limit) if limit else None, "region": "LA", "axis": first["axis"].get(p["ID"], AXIS.get((p.get("Address_1") or "")[:2].upper())),
             "slack": first["bends"].get(p["ID"])}
        if fix:
            c.update(road=fix["road"], place=None, limit=None, axis=fix["axis"], slack=None)
        now = phase(p.get("System"))
        if now == "soon":
            c["soon"] = True
        elif now == "warning":
            c["warns"] = True
            # The date holds until its day comes. After that the city's own status decides: one of the first
            # sites (2-7, Victory Blvd) went back to construction and still sends warnings.
            if p["ID"] in first["ids"] and today < first["finesFrom"]:
                c["fines"] = first["finesFrom"]
        out.append({k: v for k, v in c.items() if v is not None})
    return out


def problems(cams, before, first):
    """Why this list shouldn't replace the one before it, or nothing."""
    out = []
    no_limit = {f"la-{m['is']}" for m in first["mislabelled"]}
    if len(cams) < 100:
        out.append(f"only {len(cams)} sites")
    if len(cams) < 0.9 * len(before):
        out.append(f"{len(cams)} sites, {len(before)} before")
    for c in cams:
        if not (BOX[0] <= c["at"][0] <= BOX[2] and BOX[1] <= c["at"][1] <= BOX[3]):
            out.append(f"{c['id']} is outside Los Angeles")
        if c["id"] in no_limit and not c.get("limit"):
            continue
        if not c["road"] or not c.get("limit") or c["limit"] not in range(15, 70, 5):
            out.append(f"{c['id']}: road {c['road']!r}, limit {c.get('limit')}")
    return out


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Limitwise-data/1.0"}), timeout=60) as r:
        return json.load(r)


def layer(known):
    """The city's newest camera layer. It has made a new one now and then, with the date in its name (CameraSystem_120126)."""
    dated = []
    for s in get(SERVICES + "?f=json")["services"]:
        m = re.fullmatch(r"CameraSystem_(\d\d)(\d\d)(\d\d)", s["name"].split("/")[-1])
        if m and s["type"] == "FeatureServer":
            dated.append((m[3] + m[1] + m[2], s["name"].split("/")[-1]))
    if not dated:
        # On 24 December 2026 the server's directory came back empty while the layer itself still answered.
        # A newer layer can't be noticed that way, so say it (the daily job shows this as a warning).
        print(f"::warning::Los Angeles: the city's directory lists no camera layer, so this uses the last known one ({known}).")
        dated = [("", known)]
    return f"{SERVICES}/{max(dated)[1]}/FeatureServer/0"


def update(path):
    whole = json.load(open(path))
    first = json.load(open(os.path.join(HERE, "la.json")))
    before = [c for c in whole["cameras"] if c["region"] == "LA"]
    source = layer(first["layer"])
    here = ZoneInfo("America/Los_Angeles")
    today = datetime.datetime.now(here).date().isoformat()
    cams = sites(get(source + QUERY)["features"], first, today)
    wrong = problems(cams, before, first)
    if wrong:
        raise SystemExit("Los Angeles not updated: " + "; ".join(wrong[:10]))
    edited = get(source + "?f=json").get("editingInfo", {}).get("dataLastEditDate")
    region = next(r for r in whole["regions"] if r["id"] == "LA")
    region["checked"] = today
    if edited:
        region["updated"] = datetime.datetime.fromtimestamp(edited / 1000, here).date().isoformat()
    whole["cameras"] = sorted([c for c in whole["cameras"] if c["region"] != "LA"] + cams, key=lambda c: c["id"])
    # `built` is what the app compares, so it moves every day: the app then shows when Los Angeles was last checked.
    whole["built"] = max(today, whole["built"])
    open(path, "w").write(json.dumps(whole, separators=(",", ":"), ensure_ascii=False))
    old = {c["id"]: c for c in before}
    for c in cams:
        was = old.get(c["id"])
        if was != c:
            print(("new: " if was is None else "changed: ") + f"{c['id']} {c['road']}, {c.get('place')}")
    print(f"Los Angeles: {len(cams)} sites, {sum(1 for c in cams if c.get('soon'))} being installed, "
          f"{sum(1 for c in cams if c.get('warns'))} sending warnings ({source.split('/')[-3]}).")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "--update":
        raise SystemExit(__doc__)
    update(sys.argv[2])
