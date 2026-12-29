#!/usr/bin/env python3
"""channels.tsv csatornáihoz műsorújságot gyűjt a nyilvános forrásokból → epg.xml.gz."""
import gzip, io, re, sys, time, unicodedata, urllib.request
import xml.etree.ElementTree as ET

SOURCES = [  # sorrend = elsőbbség
    "https://epgshare01.online/epgshare01/epg_ripper_HU1.xml.gz",
    "https://iptv-epg.org/files/epg-hu.xml.gz",
]
MIN_MATCHED = 40  # ennél kevesebb találat = hibás forrás, a régi fájl maradjon


def key(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\([^)]*\)|\[[^]]*\]", " ", s).replace("+", "plus")
    words = [w for w in re.findall(r"[a-z0-9]+", s) if w not in ("hd", "hu", "hungary")]
    return "".join(words)


def load(data):
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    root = ET.fromstring(data)
    progs = {}
    for p in root.findall("programme"):
        progs.setdefault(p.get("channel"), []).append(p)
    names = {c.get("id"): [d.text or "" for d in c.findall("display-name")] for c in root.findall("channel")}
    return names, progs


def merge(channels, sources, now):
    """channels: [(id, név)] → {id: [programme]}; csak jövőbeli adást tartalmazó forrás számít."""
    result = {}
    for names, progs in sources:
        live = {c: p for c, p in progs.items() if any(x.get("stop", "")[:14] > now for x in p)}
        index = {}
        for cid in live:
            for n in [cid.removesuffix(".hu")] + names.get(cid, []):
                index.setdefault(key(n), cid)
        for cid, name in channels:
            if cid in result:
                continue
            src = cid if cid in live else index.get(key(name)) or index.get(key(cid.removesuffix(".hu")))
            if src:
                result[cid] = live[src]
    return result


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "epg-merge"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def main(files):
    channels = [tuple(l.rstrip("\n").split("\t")) for l in open("channels.tsv", encoding="utf-8") if l.strip()]
    sources = []
    for src in files or SOURCES:
        try:
            sources.append(load(open(src, "rb").read() if files else fetch(src)))
        except Exception as e:  # egy kieső forrás ne állítsa le a többit
            print("kihagyva:", src, e, file=sys.stderr)
    found = merge(channels, sources, time.strftime("%Y%m%d%H%M%S", time.gmtime()))
    if len(found) < MIN_MATCHED:
        sys.exit(f"csak {len(found)} csatorna, nem írom felül")
    tv = ET.Element("tv")
    for cid, name in channels:
        if cid in found:
            c = ET.SubElement(tv, "channel", id=cid)
            ET.SubElement(c, "display-name").text = name
    for cid, _ in channels:
        for p in found.get(cid, []):
            q = ET.Element("programme", p.attrib)
            q.set("channel", cid)
            q.extend(p)
            tv.append(q)
    with gzip.open("epg.xml.gz", "wb") as f:
        ET.ElementTree(tv).write(f, encoding="utf-8", xml_declaration=True)
    print(f"{len(found)}/{len(channels)} csatorna")
    print("nincs műsor:", "; ".join(n for c, n in channels if c not in found))


if __name__ == "__main__":
    main(sys.argv[1:])
