"""Genera feed.json: legge i feed RSS, traduce titolo/descrizione in italiano (MyMemory, gratuito, limitato)
e assegna la sezione per parole chiave. NON testato in produzione: da provare alla prima installazione."""
import json, re, sys, urllib.parse, urllib.request, xml.etree.ElementTree as ET, hashlib, datetime
FEEDS = {  # sezione: [(nome fonte, url RSS, lingua)]
 "telefonia":[("Punto Informatico","https://www.punto-informatico.it/feed/","it")],
 "energia":[("ANSA Economia","https://www.ansa.it/sito/notizie/economia/economia_rss.xml","it"),("Utility Dive","https://www.utilitydive.com/feeds/news/","en")],
 "ai":[("MIT Technology Review","https://www.technologyreview.com/feed/","en")],
}
KW={"telefonia":["mobile","5g","iliad","tim","windtre","vodafone","fastweb","agcom","operator","smartphone"],"energia":["utility","energy","grid","heat pump","tariff","energia","luce","gas","bollett","arera","net-zero","rinnovabil"],"ai":["ai","intelligenza artificiale","chatgpt","claude","gemini","openai","anthropic"]}
MAX_TOTAL = 30
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent":"radar-feed"}), timeout=20).read()
def tr(t):
    # Traduzione gratuita: API MyMemory, senza chiave, circa 5000 caratteri al giorno per IP.
    # Se il limite è finito o c'è un errore, resta il testo originale (e l'app non scrive "tradotto").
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
    for name, url, lang in feeds:
        try: root = ET.fromstring(get(url))
        except Exception as e: print("skip", url, e, file=sys.stderr); continue
        for it in root.iter("item"):
            if len([o for o in out if o["s"]==sec]) >= 5: break
            if not any(k in ((it.findtext('title') or '')+(it.findtext('description') or '')).lower() for k in KW[sec]): continue
            title, link = clean(it.findtext("title")), it.findtext("link") or ""
            desc = clean(it.findtext("description"))[:400]
            out.append({"id":hashlib.md5(link.encode()).hexdigest()[:8],"s":sec,"real":True,"t":(tr(title) if lang=='en' else title),"b":(tr(desc) if lang=="en" else desc) or "Apri l'originale per il testo.",
              "img":thumb(it),"g":"I" if lang=="it" else "M","tr":lang=="en","src":name,"art":name,"url":link,"d":datetime.date.today().strftime("%d/%m/%Y"),
              "why":"Notizia dalla fonte che segui in questa sezione (la riga personalizzata richiede un passaggio IA, vedi README)."})
try: old = json.load(open("feed.json"))
except Exception: old = []
ids = {o["id"] for o in out}
out = out + [o for o in old if o["id"] not in ids]
json.dump(out[:MAX_TOTAL], open("feed.json","w"), ensure_ascii=False, indent=1)
print(len(out[:MAX_TOTAL]), "notizie")
