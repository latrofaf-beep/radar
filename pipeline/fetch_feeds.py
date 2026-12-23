"""Genera feed.json: legge i feed RSS, traduce titolo/descrizione in italiano (MyMemory, gratuito, limitato)
e assegna la sezione per parole chiave. NON testato in produzione: da provare alla prima installazione."""
import json, re, sys, urllib.parse, urllib.request, xml.etree.ElementTree as ET, hashlib, datetime
FEEDS = {  # sezione: [(nome fonte, url RSS)]  -> da verificare/estendere
 "energia":[("ARERA","https://www.arera.it/rss/comunicati.xml")],
 "ai":[("The Verge AI","https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"),("MIT Tech Review","https://www.technologyreview.com/feed/")],
 "estero":[("Utility Dive","https://www.utilitydive.com/feeds/news/")],
}
MAX_TOTAL = 30
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent":"radar-feed"}), timeout=20).read()
def tr(t):
    t = t[:450]
    try:
        u = "https://api.mymemory.translated.net/get?langpair=en|it&q=" + urllib.parse.quote(t)
        return json.loads(get(u))["responseData"]["translatedText"]
    except Exception: return t
def thumb(it):
    for e in it.iter():
        if e.tag.endswith("thumbnail") or e.tag.endswith("content") or e.tag=="enclosure":
            u=e.get("url")
            if u and u.startswith("http"): return u
    m=re.search(r'<img[^>]+src="(http[^"]+)"', ET.tostring(it,encoding="unicode"))
    return m.group(1) if m else ""
def clean(s): return re.sub(r"<[^>]+>", "", s or "").strip()
out = []
for sec, feeds in FEEDS.items():
    for name, url in feeds:
        try: root = ET.fromstring(get(url))
        except Exception as e: print("skip", url, e, file=sys.stderr); continue
        for it in root.iter("item"):
            if len([o for o in out if o["s"]==sec]) >= 5: break
            title, link = clean(it.findtext("title")), it.findtext("link") or ""
            desc = clean(it.findtext("description"))[:400]
            out.append({"id":hashlib.md5(link.encode()).hexdigest()[:8],"s":sec,"real":True,"t":tr(title),"b":tr(desc) or "Apri l'originale per il testo.",
              "img":thumb(it),"src":name,"art":name,"url":link,"d":datetime.date.today().strftime("%d/%m/%Y"),
              "why":"Notizia dalla fonte che segui in questa sezione (la riga personalizzata richiede un passaggio IA, vedi README)."})
json.dump(out[:MAX_TOTAL], open("feed.json","w"), ensure_ascii=False, indent=1)
print(len(out[:MAX_TOTAL]), "notizie")
