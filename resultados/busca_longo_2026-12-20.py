import requests, json, re, sys, time
API="https://www.googleapis.com/youtube/v3/"
S=requests.Session(); Q={"u":0}
def get(ep,**p):
    Q["u"]+= 100 if ep=="search" else 1
    r=S.get(API+ep,params=p,timeout=30); r.raise_for_status(); return r.json()
TERMOS=["multa de trânsito","coisas que dão multa","lei de trânsito 2026","novas leis de trânsito 2027","simulado detran",
 "prova do detran","erros ao dirigir","dicas para motorista iniciante","direção defensiva","quem tem preferência trânsito",
 "rotatória como passar","flagrantes de trânsito comentados","acidente de trânsito explicado","o que fazer se o carro",
 "golpes no trânsito","fiscalização de trânsito","câmera de trânsito","CNH 2026","motorista de aplicativo dicas","carro na estrada perigo",
 "caminhoneiro","manutenção do carro erros","painel do carro luzes","como não ser multado","trânsito brasileiro"]
vids={}
for t in TERMOS:
    for dur in ("medium","long"):
        try:
            r=get("search",part="snippet",q=t,type="video",regionCode="BR",relevanceLanguage="pt",videoDuration=dur,
                  publishedAfter="2026-03-01T00:00:00Z",order="viewCount",maxResults=50)
        except Exception as e: print("ERR",t,e,file=sys.stderr); continue
        for it in r.get("items",[]):
            vids.setdefault(it["id"]["videoId"],{"termo":t})
ids=list(vids)
for i in range(0,len(ids),50):
    for v in get("videos",part="snippet,statistics,contentDetails",id=",".join(ids[i:i+50]))["items"]:
        d=v["contentDetails"]["duration"];m=re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?",d)
        s=sum(int(x or 0)*k for x,k in zip(m.groups(),(86400,3600,60,1)))
        vids[v["id"]].update(t=v["snippet"]["title"],c=v["snippet"]["channelId"],cn=v["snippet"]["channelTitle"],
            pub=v["snippet"]["publishedAt"][:10],views=int(v["statistics"].get("viewCount",0)),
            likes=int(v["statistics"].get("likeCount",0)),com=int(v["statistics"].get("commentCount",0)),dur=s)
chs=list({v["c"] for v in vids.values() if "c" in v}); C={}
for i in range(0,len(chs),50):
    for c in get("channels",part="statistics,snippet",id=",".join(chs[i:i+50]))["items"]:
        C[c["id"]]={"subs":int(c["statistics"].get("subscriberCount",0)),"nv":int(c["statistics"].get("videoCount",0)),
                    "criado":c["snippet"]["publishedAt"][:10],"pais":c["snippet"].get("country","")}
for v in vids.values():
    if "c" in v: v.update(C.get(v["c"],{}))
json.dump(vids,open(sys.argv[1],"w"),ensure_ascii=False)
print("videos",len(vids),"canais",len(chs),"quota",Q["u"])
