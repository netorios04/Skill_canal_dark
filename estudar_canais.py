#!/usr/bin/env python3
"""Lista TODOS os vídeos de canais de referência, com views e views/dia, pra ver o que pega e o que flopa."""
import sys, os, json, glob, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from minerar import get, chunks, QUOTA

nomes = sys.argv[1:]
val = json.load(open(sorted(glob.glob('resultados/validacao_br_*.json'))[-1]))
ids = {}
for v in val['videos'].values():
    for n in nomes:
        if v.get('canal','').lower().startswith(n.lower()):
            ids[v['canal_id']] = v['canal']
agora = dt.datetime.now(dt.timezone.utc)
saida = {}
for cid, nome in ids.items():
    ch = get("channels", part="contentDetails,statistics,snippet", id=cid)["items"][0]
    up = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    vids, tok = [], None
    while True:
        p = dict(part="contentDetails", playlistId=up, maxResults=50)
        if tok: p["pageToken"] = tok
        r = get("playlistItems", **p)
        vids += [i["contentDetails"]["videoId"] for i in r["items"]]
        tok = r.get("nextPageToken")
        if not tok or len(vids) >= 200: break
    lst = []
    for g in chunks(vids, 50):
        for v in get("videos", part="snippet,statistics", id=",".join(g))["items"]:
            pub = dt.datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))
            dias = max((agora - pub).days, 1)
            views = int(v["statistics"].get("viewCount", 0))
            lst.append({"titulo": v["snippet"]["title"], "views": views, "data": str(pub.date()), "vpd": views // dias})
    lst.sort(key=lambda x: -x["views"])
    saida[nome] = {"inscritos": ch["statistics"].get("subscriberCount"), "criado": ch["snippet"]["publishedAt"][:10], "videos": lst}
path = f"resultados/estudo_canais_{agora:%Y-%m-%d_%H%M}.json"
json.dump(saida, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for nome, d in saida.items():
    vs = d["videos"]; med = sorted(v["views"] for v in vs)[len(vs)//2] if vs else 0
    print(f"\n### {nome} | {d['inscritos']} inscritos | criado {d['criado']} | {len(vs)} vídeos | mediana {med:,} views")
    print("  TOP:")
    for v in vs[:8]: print(f"   {v['views']:>10,}  {v['data']}  {v['titulo'][:85]}")
    print("  FLOPS:")
    for v in vs[-4:]: print(f"   {v['views']:>10,}  {v['data']}  {v['titulo'][:85]}")
print("\n", path, "| cota:", QUOTA["used"])
