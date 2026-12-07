#!/usr/bin/env python3
"""
Minerador de canais validados (método: primeiro vídeo há <= N dias e já performando).

Fluxo:
 1. search.list (100 unid./chamada): vídeos recentes por idioma + termos de nicho dark
 2. channels.list (1 unid./50 canais): inscritos, total de vídeos, playlist de uploads
 3. playlistItems.list (1 unid./página): acha a data do PRIMEIRO vídeo do canal
 4. videos.list (1 unid./50 vídeos): views dos vídeos achados, duração (short ou longo)
 5. Gera ranking em CSV + relatório HTML

A chave da API é injetada pelo proxy do ambiente (cabeçalho X-Goog-Api-Key);
se quiser rodar em outro lugar, defina YOUTUBE_API_KEY.
"""
import argparse, csv, datetime as dt, html, json, os, re, sys, time
import requests

API = "https://www.googleapis.com/youtube/v3/"
SESSION = requests.Session()
if os.environ.get("YOUTUBE_API_KEY"):
    SESSION.headers["X-Goog-Api-Key"] = os.environ["YOUTUBE_API_KEY"]
QUOTA = {"used": 0}
COST = {"search": 100, "channels": 1, "playlistItems": 1, "videos": 1}

# Termos amplos de nichos "dark" por idioma. Ajuste à vontade.
IDIOMAS = {
    "en": {"region": "US", "nome": "Inglês", "termos": [
        "what if", "history explained", "animation story", "survival 30 days",
        "mystery", "bible stories", "simulation", "documentary"]},
    "es": {"region": "MX", "nome": "Espanhol", "termos": [
        "qué pasaría si", "historia explicada", "animación historia", "sobrevivir 30 días",
        "misterio", "historias bíblicas", "simulación", "documental"]},
    "de": {"region": "DE", "nome": "Alemão", "termos": [
        "was wäre wenn", "geschichte erklärt", "animation geschichte", "30 tage überleben",
        "mysterium", "bibel geschichten", "simulation", "doku"]},
    "fr": {"region": "FR", "nome": "Francês", "termos": [
        "et si", "histoire expliquée", "animation histoire", "survivre 30 jours",
        "mystère", "histoires bibliques", "simulation", "documentaire"]},
    "pt": {"region": "BR", "nome": "Português", "termos": [
        "e se", "história explicada", "animação história", "sobreviver 30 dias",
        "mistério", "histórias bíblicas", "simulação", "documentário"]},
}


CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache")


def get(endpoint, **params):
    import hashlib
    os.makedirs(CACHE_DIR, exist_ok=True)
    chave = hashlib.sha1((endpoint + json.dumps(params, sort_keys=True)).encode()).hexdigest()
    cpath = os.path.join(CACHE_DIR, chave + ".json")
    if os.path.exists(cpath) and time.time() - os.path.getmtime(cpath) < 12 * 3600:
        with open(cpath, encoding="utf-8") as f:
            return json.load(f)
    for tent in range(4):
        r = SESSION.get(API + endpoint, params=params, timeout=30)
        if r.status_code == 200:
            QUOTA["used"] += COST[endpoint]
            with open(cpath, "w", encoding="utf-8") as f:
                f.write(r.text)
            return r.json()
        if r.status_code == 403 and "quota" in r.text.lower():
            sys.exit(f"\n[!] Cota diária da API esgotada. Usado nesta execução: ~{QUOTA['used']} unidades.")
        if r.status_code >= 500:
            time.sleep(2 ** tent)
            continue
        raise RuntimeError(f"{endpoint} HTTP {r.status_code}: {r.text[:300]}")
    raise RuntimeError(f"{endpoint}: falhou após várias tentativas")


def chunks(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def dur_seg(iso):
    m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def parse_ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--idiomas", default="en,es,de,fr", help="ex.: en,es,de,fr,pt")
    ap.add_argument("--dias", type=int, default=21, help="idade máx. do PRIMEIRO vídeo do canal")
    ap.add_argument("--termos", type=int, default=8, help="quantos termos por idioma (cada um = 100 unid.)")
    ap.add_argument("--so-shorts", action="store_true", help="buscar só vídeos curtos (<4 min)")
    ap.add_argument("--min-views", type=int, default=50000, help="views totais mínimas do canal")
    ap.add_argument("--max-videos", type=int, default=150, help="ignora canais com mais vídeos que isso")
    ap.add_argument("--saida", default="resultados")
    ap.add_argument("--lista", help="JSON com [[idioma, categoria, termo], ...] (substitui --idiomas/--termos)")
    a = ap.parse_args()

    agora = dt.datetime.now(dt.timezone.utc)
    corte = agora - dt.timedelta(days=a.dias)
    publicado_depois = corte.strftime("%Y-%m-%dT%H:00:00Z")
    os.makedirs(a.saida, exist_ok=True)

    # 1) Busca
    canais_lang = {}           # channelId -> idioma da busca
    canais_termos = {}         # channelId -> termos que acharam o canal
    if a.lista:
        buscas = [(l, c, t) for l, c, t in json.load(open(a.lista, encoding="utf-8"))]
    else:
        buscas = [(l, "", t) for l in a.idiomas.split(",") for t in IDIOMAS[l]["termos"][:a.termos]]
    for lang, cat, termo in buscas:
        cfg = IDIOMAS[lang]
        if True:
            params = dict(part="snippet", type="video", maxResults=50, order="viewCount",
                          q=termo, publishedAfter=publicado_depois,
                          relevanceLanguage=lang, regionCode=cfg["region"])
            if a.so_shorts:
                params["videoDuration"] = "short"
            res = get("search", **params)
            for it in res.get("items", []):
                cid = it["snippet"]["channelId"]
                canais_lang.setdefault(cid, lang)
                canais_termos.setdefault(cid, set()).add(f"{cat}:{termo}" if cat else termo)
            print(f"  busca [{lang}] '{termo}': {len(res.get('items', []))} vídeos | canais únicos: {len(canais_lang)}", flush=True)

    # 2) Dados dos canais
    canais = {}
    for grupo in chunks(list(canais_lang), 50):
        res = get("channels", part="snippet,statistics,contentDetails", id=",".join(grupo), maxResults=50)
        for c in res.get("items", []):
            st = c["statistics"]
            canais[c["id"]] = {
                "id": c["id"],
                "nome": c["snippet"]["title"],
                "handle": c["snippet"].get("customUrl", ""),
                "pais": c["snippet"].get("country", ""),
                "criado_em": c["snippet"]["publishedAt"],
                "inscritos": int(st.get("subscriberCount", 0)) if not st.get("hiddenSubscriberCount") else -1,
                "views": int(st.get("viewCount", 0)),
                "n_videos": int(st.get("videoCount", 0)),
                "uploads": c["contentDetails"]["relatedPlaylists"]["uploads"],
                "lang": canais_lang[c["id"]],
                "termos": ", ".join(sorted(canais_termos[c["id"]])),
            }
    print(f"\n{len(canais)} canais coletados. Filtrando...", flush=True)

    # filtro barato antes de gastar chamadas
    cand = [c for c in canais.values() if 0 < c["n_videos"] <= a.max_videos and c["views"] >= a.min_views]
    print(f"{len(cand)} passam no filtro de views/qtde de vídeos. Checando data do 1º vídeo...", flush=True)

    # 3) Data do primeiro vídeo (playlist de uploads vem do mais novo pro mais antigo)
    validados = []
    for c in cand:
        token, ids, datas = None, [], []
        while True:
            p = dict(part="contentDetails", playlistId=c["uploads"], maxResults=50)
            if token:
                p["pageToken"] = token
            try:
                res = get("playlistItems", **p)
            except RuntimeError:
                break
            for it in res.get("items", []):
                d = it["contentDetails"].get("videoPublishedAt")
                if d:
                    ids.append(it["contentDetails"]["videoId"])
                    datas.append(parse_ts(d))
            token = res.get("nextPageToken")
            if not token:
                break
        if not datas:
            continue
        primeiro = min(datas)
        if primeiro < corte:
            continue
        c["primeiro_video"] = primeiro
        c["video_ids"] = ids
        validados.append(c)
    print(f"{len(validados)} canais com 1º vídeo nos últimos {a.dias} dias.", flush=True)

    # 4) Vídeos: views, duração, top vídeo
    for c in validados:
        vids = []
        for grupo in chunks(c["video_ids"], 50):
            res = get("videos", part="snippet,statistics,contentDetails", id=",".join(grupo))
            for v in res.get("items", []):
                vids.append({
                    "id": v["id"], "titulo": v["snippet"]["title"],
                    "views": int(v["statistics"].get("viewCount", 0)),
                    "seg": dur_seg(v.get("contentDetails", {}).get("duration")),
                    "data": v["snippet"]["publishedAt"][:10],
                })
        vids.sort(key=lambda v: v["views"], reverse=True)
        dias_vivo = max((agora - c["primeiro_video"]).total_seconds() / 86400, 1)
        shorts = sum(1 for v in vids if v["seg"] <= 180)
        c.update({
            "dias_desde_1o": round(dias_vivo, 1),
            "views_por_dia": int(c["views"] / dias_vivo),
            "formato": "Shorts" if shorts > len(vids) / 2 else "Longo",
            "top": vids[:5],
            "media_views": int(sum(v["views"] for v in vids) / len(vids)) if vids else 0,
        })

    validados.sort(key=lambda c: c["views_por_dia"], reverse=True)

    # 5) Saídas
    stamp = agora.strftime("%Y-%m-%d_%H%M")
    csv_path = os.path.join(a.saida, f"canais_validados_{stamp}.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["idioma", "canal", "link", "formato", "primeiro_video", "dias", "inscritos",
                    "views_total", "views_por_dia", "n_videos", "media_views", "top_titulo", "top_views", "termos"])
        for c in validados:
            t = c["top"][0] if c["top"] else {"titulo": "", "views": 0}
            w.writerow([IDIOMAS[c["lang"]]["nome"], c["nome"], f"https://www.youtube.com/channel/{c['id']}",
                        c["formato"], c["primeiro_video"].date(), c["dias_desde_1o"], c["inscritos"],
                        c["views"], c["views_por_dia"], c["n_videos"], c["media_views"],
                        t["titulo"], t["views"], c["termos"]])

    json_path = os.path.join(a.saida, f"canais_validados_{stamp}.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump([{**{k: v for k, v in c.items() if k not in ("video_ids",)},
                    "primeiro_video": c["primeiro_video"].isoformat()} for c in validados],
                  f, ensure_ascii=False, indent=1)

    print(f"\nPronto. Cota usada: ~{QUOTA['used']} de 10.000 unidades/dia.")
    print(f"CSV:  {csv_path}\nJSON: {json_path}")


if __name__ == "__main__":
    main()
