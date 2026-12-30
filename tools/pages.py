#!/usr/bin/env python3
"""Writes the website's pages that list every Los Angeles speed camera, from the published camera list.

    python3 -I tools/data/pages.py site

One page per language in LANGS, plus sitemap.xml. The website's daily job runs it after la.py, so a
camera that starts fining moves to the right table on its day. Standard library only, and no network.
"""
import datetime, html, json, os, sys
from zoneinfo import ZoneInfo

BASE = "https://thomascarlier.me/limitwise-app/"
APP = "6849390433"
ON_SALE = False  # True once the App Store page is live: the button then goes there
CITY = "https://ladot.lacity.gov/speed-safety-system"
FINES = [("11–15", 50), ("16–25", 100), ("26+", 200), (None, 500)]

LANGS = {
    "en": {
        "dir": "los-angeles", "name": "English",
        "title": "Los Angeles speed cameras: all {n} locations",
        "desc": "Every speed camera on the City of Los Angeles' list, with its street, speed limit and whether it fines, sends warnings or is still being installed. Checked {date}.",
        "h1": "Every speed camera in Los Angeles",
        "intro": "The City of Los Angeles lists {n} speed camera locations. This page has all of them, checked against the city's map every day.",
        "checked": "Last checked {date}",
        "on": "Fining now", "dated": "Fining from {date}", "warns": "Sending warnings", "soon": "Being installed",
        "on_sub": "A ticket comes by mail from 11 mph over the limit.",
        "dated_sub": "Until then these cameras send warnings by mail.",
        "warns_sub": "Warnings by mail for a camera's first 60 days, then fines. The city hasn't published the day for these.",
        "soon_sub": "Not working yet.",
        "street": "Street", "limit": "Limit", "map": "Map", "find": "Find a street",
        "fines": "What a fine costs", "over": "{x} mph over", "hundred": "100 mph or more",
        "first": "A car's first time at 11–15 mph over brings a warning, not a fine.",
        "owner": "The fine goes to the car's owner. It's a civil penalty, with no points on your license, and there are reduced fines for people on low incomes.",
        "source": "From the Los Angeles Department of Transportation. A summary, not legal advice.", "city": "The city's page",
        "app": "Hear each one before you reach it", "app_sub": "Limitwise for iPhone says every camera out loud about a quarter mile ahead, with its limit. The map is free.",
        "get": "Get it on the App Store", "wait": "See the app", "help": "Help", "privacy": "Privacy",
        "months": "%B %-d, %Y",
    },
    "es": {
        "dir": "es/los-angeles", "name": "Español",
        "title": "Cámaras de velocidad en Los Ángeles: las {n} ubicaciones",
        "desc": "Todas las cámaras de velocidad de la lista de la ciudad de Los Ángeles: calle, límite y si ya multa, envía avisos o está en instalación. Revisada el {date}.",
        "h1": "Todas las cámaras de velocidad de Los Ángeles",
        "intro": "La ciudad de Los Ángeles tiene {n} lugares con cámaras de velocidad en su lista. Aquí están todas, revisadas cada día con el mapa de la ciudad.",
        "checked": "Última revisión: {date}",
        "on": "Ya multan", "dated": "Multan desde el {date}", "warns": "Envían avisos", "soon": "En instalación",
        "on_sub": "La multa llega por correo a partir de 11 mph por encima del límite.",
        "dated_sub": "Hasta ese día, estas cámaras envían avisos por correo.",
        "warns_sub": "Una cámara envía avisos por correo sus primeros 60 días y después multas. La ciudad no ha publicado la fecha de estas.",
        "soon_sub": "Aún no funcionan.",
        "street": "Calle", "limit": "Límite", "map": "Mapa", "find": "Busca una calle",
        "fines": "Cuánto cuesta una multa", "over": "{x} mph por encima", "hundred": "100 mph o más",
        "first": "La primera vez que un auto pasa entre 11 y 15 mph por encima recibe un aviso, no una multa.",
        "owner": "La multa llega al dueño del auto. Es una sanción civil, sin puntos en tu licencia, y hay multas reducidas para personas de bajos ingresos.",
        "source": "Del Departamento de Transporte de Los Ángeles. Es un resumen, no asesoría legal.", "city": "La página de la ciudad",
        "app": "Escucha cada una antes de llegar", "app_sub": "Limitwise para iPhone anuncia cada cámara en voz alta, en español, como un cuarto de milla antes y con su límite. El mapa es gratis.",
        "get": "Descárgala en el App Store", "wait": "Ver la app", "help": "Ayuda", "privacy": "Privacidad",
        "months": "{d} de {m} de {y}", "m": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(),
    },
    "ko": {
        "dir": "ko/los-angeles", "name": "한국어",
        "title": "LA 과속 카메라 위치 {n}곳 전체 목록",
        "desc": "로스앤젤레스시 목록에 있는 모든 과속 카메라의 도로, 제한 속도, 벌금·경고·설치 중 여부를 확인하세요. {date} 확인.",
        "h1": "LA 과속 카메라 전체 목록",
        "intro": "로스앤젤레스시 목록에는 과속 카메라가 {n}곳 있어요. 이 페이지는 매일 시 지도와 대조해요.",
        "checked": "마지막 확인: {date}",
        "on": "벌금 부과 중", "dated": "{date}부터 벌금", "warns": "경고장 발송 중", "soon": "설치 중",
        "on_sub": "제한 속도를 11 mph 이상 넘으면 벌금 고지서가 우편으로 와요.",
        "dated_sub": "그 전까지는 경고장만 우편으로 보내요.",
        "warns_sub": "카메라는 처음 60일 동안 경고장을 보내고, 그 뒤에 벌금을 부과해요. 이 카메라들의 시작일은 시에서 아직 발표하지 않았어요.",
        "soon_sub": "아직 작동하지 않아요.",
        "street": "도로", "limit": "제한 속도", "map": "지도", "find": "도로 이름 찾기",
        "fines": "벌금은 얼마인가요", "over": "{x} mph 초과", "hundred": "100 mph 이상",
        "first": "한 차량이 처음으로 11–15 mph를 초과하면 벌금 대신 경고장이 와요.",
        "owner": "벌금은 차량 소유주에게 부과돼요. 민사 벌금이라 면허 벌점은 없고, 저소득층은 감면받을 수 있어요.",
        "source": "로스앤젤레스 교통국 자료예요. 요약이며 법률 자문이 아니에요.", "city": "시 공식 페이지",
        "app": "도착하기 전에 음성으로 들으세요", "app_sub": "iPhone 앱 Limitwise가 약 4분의 1마일 앞에서 카메라와 제한 속도를 한국어로 알려 줘요. 지도는 무료예요.",
        "get": "App Store에서 받기", "wait": "앱 보기", "help": "도움말", "privacy": "개인정보",
        "months": "{y}년 {n}월 {d}일",
    },
    "zh-Hans": {
        "dir": "zh-hans/los-angeles", "name": "简体中文",
        "title": "洛杉矶测速摄像头位置：全部 {n} 处",
        "desc": "洛杉矶市清单上的每一处测速摄像头：街道、限速，以及是否已开始罚款、仅警告或正在安装。{date}核对。",
        "h1": "洛杉矶全部测速摄像头",
        "intro": "洛杉矶市的清单上共有 {n} 处测速摄像头。本页列出全部，每天与市政府地图核对。",
        "checked": "上次核对：{date}",
        "on": "已开始罚款", "dated": "{date}起罚款", "warns": "仅邮寄警告", "soon": "正在安装",
        "on_sub": "超速 11 mph 起，罚单会邮寄给车主。",
        "dated_sub": "在此之前，这些摄像头只邮寄警告。",
        "warns_sub": "摄像头头 60 天只邮寄警告，之后开始罚款。市政府尚未公布这些摄像头的罚款日期。",
        "soon_sub": "尚未启用。",
        "street": "街道", "limit": "限速", "map": "地图", "find": "查找街道",
        "fines": "罚款多少", "over": "超速 {x} mph", "hundred": "100 mph 或以上",
        "first": "车辆首次超速 11–15 mph 只会收到警告，不罚款。",
        "owner": "罚单寄给车主。属于民事罚款，驾照不扣分，低收入人士可申请减免。",
        "source": "资料来自洛杉矶交通局。仅为概要，不构成法律意见。", "city": "市政府页面",
        "app": "到达之前先听到", "app_sub": "iPhone 应用 Limitwise 会在约四分之一英里前用中文播报每处摄像头和限速。地图免费。",
        "get": "前往 App Store 下载", "wait": "了解应用", "help": "帮助", "privacy": "隐私",
        "months": "{y} 年 {n} 月 {d} 日",
    },
    "zh-Hant": {
        "dir": "zh-hant/los-angeles", "name": "繁體中文",
        "title": "洛杉磯測速照相位置：全部 {n} 處",
        "desc": "洛杉磯市清單上的每一處測速照相：街道、速限，以及是否已開始罰款、僅警告或安裝中。{date}核對。",
        "h1": "洛杉磯全部測速照相",
        "intro": "洛杉磯市的清單上共有 {n} 處測速照相。本頁列出全部，每天與市政府地圖核對。",
        "checked": "上次核對：{date}",
        "on": "已開始罰款", "dated": "{date}起罰款", "warns": "僅郵寄警告", "soon": "安裝中",
        "on_sub": "超速 11 mph 起，罰單會郵寄給車主。",
        "dated_sub": "在此之前，這些照相點只郵寄警告。",
        "warns_sub": "照相點前 60 天只郵寄警告，之後開始罰款。市政府尚未公布這些照相點的罰款日期。",
        "soon_sub": "尚未啟用。",
        "street": "街道", "limit": "速限", "map": "地圖", "find": "尋找街道",
        "fines": "罰款多少", "over": "超速 {x} mph", "hundred": "100 mph 或以上",
        "first": "車輛首次超速 11–15 mph 只會收到警告，不罰款。",
        "owner": "罰單寄給車主。屬於民事罰款，駕照不記點，低收入者可申請減免。",
        "source": "資料來自洛杉磯交通局。僅為摘要，不構成法律意見。", "city": "市政府頁面",
        "app": "抵達之前先聽到", "app_sub": "iPhone App Limitwise 會在約四分之一英里前用中文播報每處照相點和速限。地圖免費。",
        "get": "前往 App Store 下載", "wait": "了解 App", "help": "說明", "privacy": "隱私",
        "months": "{y} 年 {n} 月 {d} 日",
    },
}


def day(iso, t):
    d = datetime.date.fromisoformat(iso)
    if t["months"].startswith("%"):
        return d.strftime(t["months"])
    return t["months"].format(d=d.day, n=d.month, y=d.year, m=t["m"][d.month - 1] if "m" in t else "")


def groups(cams, today):
    """The cameras by what they do today: fining, fining from a date, sending warnings, being installed."""
    out = {"on": [], "dated": {}, "warns": [], "soon": []}
    for c in cams:
        if c.get("soon"):
            out["soon"].append(c)
        elif c.get("warns") and c.get("fines", "") > today:
            out["dated"].setdefault(c["fines"], []).append(c)
        elif c.get("warns") and not c.get("fines"):
            out["warns"].append(c)
        else:
            out["on"].append(c)
    return out


def table(cams, t):
    e = html.escape
    rows = []
    for c in sorted(cams, key=lambda c: (c["road"].lower(), c.get("place") or "")):
        lat, lon = c["at"]
        rows.append(f'<tr><td><b>{e(c["road"])}</b><br><span class="updated" lang="en">{e(c.get("place") or "")}</span></td>'
                    f'<td class="mph">{str(c["limit"]) + " mph" if c.get("limit") else "–"}</td><td><a href="https://maps.apple.com/?ll={lat},{lon}&amp;q={lat},{lon}">{e(t["map"])}</a></td></tr>')
    return f'<table><thead><tr><th>{e(t["street"])}</th><th>{e(t["limit"])}</th><th></th></tr></thead><tbody>{"".join(rows)}</tbody></table>'


def page(lang, whole, today):
    t, e = LANGS[lang], html.escape
    cams = [c for c in whole["cameras"] if c["region"] == "LA"]
    checked = day(next(r for r in whole["regions"] if r["id"] == "LA")["checked"], t)
    up = "../" * (t["dir"].count("/") + 1)
    g = groups(cams, today)
    parts = [("on", t["on"], t["on_sub"], g["on"])]
    parts += [("on", t["dated"].format(date=day(d, t)), t["dated_sub"], cs) for d, cs in sorted(g["dated"].items())]
    parts += [("warns", t["warns"], t["warns_sub"], g["warns"]), ("soon", t["soon"], t["soon_sub"], g["soon"])]
    parts = [p for p in parts if p[3]]
    counts = "".join(f'<div class="card"><h3>{len(cs)}</h3><p>{e(h)}</p></div>' for _, h, _, cs in parts)
    lists = "".join(f'<section class="section"><h2>{e(h)} ({len(cs)})</h2><p>{e(sub)}</p>{table(cs, t)}</section>' for _, h, sub, cs in parts)
    fines = "".join(f'<tr><td>{e(t["over"].format(x=x) if x else t["hundred"])}</td><td>${usd}</td></tr>' for x, usd in FINES)
    alts = "".join(f'<link rel="alternate" hreflang="{l}" href="{BASE}{v["dir"]}/">' for l, v in LANGS.items()) + f'<link rel="alternate" hreflang="x-default" href="{BASE}los-angeles/">'
    others = " ".join(f'<a href="{up}{v["dir"]}/" lang="{l}">{v["name"]}</a>' for l, v in LANGS.items() if l != lang)
    link, label = (f"https://apps.apple.com/us/app/id{APP}", t["get"]) if ON_SALE else (up + "index.html", t["wait"])
    n = len(cams)
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(t["title"].format(n=n))}</title>
<meta name="description" content="{e(t["desc"].format(date=checked))}">
<meta name="apple-itunes-app" content="app-id={APP}">
<link rel="canonical" href="{BASE}{t["dir"]}/">
{alts}
<link rel="icon" href="{up}img/icon.png">
<link rel="stylesheet" href="{up}style.css?v=2">
</head>
<body>
<div class="wrap">
  <header class="top">
    <a class="brand" href="{up}index.html"><img src="{up}img/icon.png" alt=""><span>Limitwise</span></a>
    <nav><a href="{up}support.html">{e(t["help"])}</a><a href="{up}privacy.html">{e(t["privacy"])}</a></nav>
  </header>
  <main>
    <section class="hero">
      <h1>{e(t["h1"])}</h1>
      <p>{e(t["intro"].format(n=n))}</p>
      <p class="badge">{e(t["checked"].format(date=checked))}</p>
    </section>
    <div class="cards counts">{counts}</div>
    <section class="section"><div class="card app"><h3>{e(t["app"])}</h3><p>{e(t["app_sub"])}</p><a class="button" href="{link}">{e(label)}</a></div></section>
    <input id="find" type="search" placeholder="{e(t["find"])}" aria-label="{e(t["find"])}">
    {lists}
    <section class="section">
      <h2>{e(t["fines"])}</h2>
      <table><tbody>{fines}</tbody></table>
      <p>{e(t["first"])}</p>
      <p>{e(t["owner"])}</p>
      <p class="updated">{e(t["source"])} <a href="{CITY}">{e(t["city"])}</a></p>
    </section>
  </main>
  <footer><span>© 2027 Limitwise</span><span class="langs">{others}</span></footer>
</div>
<script>
document.getElementById("find").addEventListener("input", function () {{
  var q = this.value.trim().toLowerCase();
  document.querySelectorAll("main tbody tr").forEach(function (r) {{
    if (r.cells.length === 3) r.hidden = q && r.cells[0].textContent.toLowerCase().indexOf(q) < 0;
  }});
}});
</script>
</body>
</html>
"""


def main(site):
    whole = json.load(open(os.path.join(site, "data/cameras.json")))
    today = datetime.datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()
    for lang, t in LANGS.items():
        os.makedirs(os.path.join(site, t["dir"]), exist_ok=True)
        open(os.path.join(site, t["dir"], "index.html"), "w").write(page(lang, whole, today))
    urls = [""] + [t["dir"] + "/" for t in LANGS.values()]
    open(os.path.join(site, "sitemap.xml"), "w").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{BASE}{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls) + "</urlset>\n")
    g = groups([c for c in whole["cameras"] if c["region"] == "LA"], today)
    print(f"{len(LANGS)} pages: {len(g['on'])} fining, {sum(map(len, g['dated'].values()))} with a date, {len(g['warns'])} warning, {len(g['soon'])} being installed.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
