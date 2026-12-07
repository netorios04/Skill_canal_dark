#!/usr/bin/env python3
"""Valida demanda x oferta de um tema no Brasil (shorts em português).

Para cada busca: pega os shorts mais vistos em PT-BR (últimos N dias e de todos os tempos),
e mede: quantos canais brasileiros já fazem isso, tamanho deles, views dos vídeos e idade do canal.
"""
import sys, os, json, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from minerar import get, chunks, parse_ts, QUOTA

TEMAS = {
    "#1 Mapas / países / estados": [
        "e se cada estado do brasil", "se o brasil se dividisse", "qual estado do brasil",
        "estados do brasil mapa curiosidades", "qual cidade afundaria", "e se o brasil fosse",
    ],
    "#2 Simulação E se...": [
        "e se você", "o que aconteceria se", "simulei 100 dias", "sobrevivi 100 dias",
        "e se todo crime fosse legal", "e se o brasil ficasse sem",
    ],
}
DIAS_RECENTE = 90


def main():
    agora = dt.datetime.now(dt.timezone.utc)
    depois = (agora - dt.timedelta(days=DIAS_RECENTE)).strftime("%Y-%m-%dT%H:00:00Z")
    relatorio = {}
    todos_videos = {}
    for tema, termos in TEMAS.items():
        relatorio[tema] = []
        for termo in termos:
            for janela in ("recente", "sempre"):
                p = dict(part="snippet", type="video", maxResults=50, order="viewCount", q=termo,
                         relevanceLanguage="pt", regionCode="BR", videoDuration="short")
                if janela == "recente":
                    p["publishedAfter"] = depois
                res = get("search", **p)
                ids = [it["id"]["videoId"] for it in res.get("items", [])]
                relatorio[tema].append({"termo": termo, "janela": janela, "ids": ids})
                for it in res.get("items", []):
                    todos_videos[it["id"]["videoId"]] = {"canal_id": it["snippet"]["channelId"],
                                                         "canal": it["snippet"]["channelTitle"]}
    # detalhes dos vídeos
    for g in chunks(list(todos_videos), 50):
        for v in get("videos", part="snippet,statistics", id=",".join(g)).get("items", []):
            todos_videos[v["id"]].update(titulo=v["snippet"]["title"],
                                         views=int(v["statistics"].get("viewCount", 0)),
                                         data=v["snippet"]["publishedAt"][:10],
                                         lang=v["snippet"].get("defaultAudioLanguage", "") or v["snippet"].get("defaultLanguage", ""))
    # detalhes dos canais
    canais = {}
    for g in chunks(list({v["canal_id"] for v in todos_videos.values()}), 50):
        for c in get("channels", part="snippet,statistics", id=",".join(g)).get("items", []):
            canais[c["id"]] = {"nome": c["snippet"]["title"], "pais": c["snippet"].get("country", ""),
                               "inscritos": int(c["statistics"].get("subscriberCount", 0)),
                               "n_videos": int(c["statistics"].get("videoCount", 0)),
                               "criado": c["snippet"]["publishedAt"][:10]}
    out = {"gerado": agora.isoformat(), "relatorio": relatorio, "videos": todos_videos, "canais": canais,
           "quota": QUOTA["used"]}
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultados",
                        f"validacao_br_{agora:%Y-%m-%d_%H%M}.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(path, "| cota usada:", QUOTA["used"])


if __name__ == "__main__":
    main()
