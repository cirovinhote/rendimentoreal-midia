"""Coleta os produtos de renda fixa bancaria (CDB, RDB, LCI, LCA) que os bancos
publicam nos dados abertos do Open Finance Brasil. Somente dados publicos, sem login.
Grava radar/bruto.json (registros originais) e radar/saude.json (quem respondeu)."""
import json, re, urllib.request, datetime, pathlib
from concurrent.futures import ThreadPoolExecutor
DIR = "https://data.directory.openbankingbrasil.org.br/participants"
OUT = pathlib.Path("radar"); OUT.mkdir(exist_ok=True)
UA = {"User-Agent": "radar-renda-fixa/1.0", "Accept": "application/json"}

def ler(url, t=25):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t) as r:
        return json.loads(r.read().decode("utf-8-sig"))

def fontes():
    vistos = {}
    for org in ler(DIR, 90):
        for srv in org.get("AuthorisationServers") or []:
            for api in srv.get("ApiResources") or []:
                for ep in api.get("ApiDiscoveryEndpoints") or []:
                    u = ep.get("ApiEndpoint") or ""
                    if u.startswith("https://") and re.search(r"/opendata-investments/v\d+/bank-fixed-incomes/?$", u):
                        vistos.setdefault(u, srv.get("CustomerFriendlyName") or org.get("OrganisationName"))
    return vistos

def banco(par):
    url, nome = par; itens = []; pag = 1
    try:
        while pag <= 40:
            d = ler(f"{url}?page={pag}&page-size=100")
            x = d.get("data") or []
            x = x if isinstance(x, list) else [x]
            itens += x
            if not x or pag >= int((d.get("meta") or {}).get("totalPages") or 1): break
            pag += 1
        return nome, url, itens, None
    except Exception as e:
        return nome, url, itens, f"{type(e).__name__}: {e}"[:160]

if __name__ == "__main__":
    with ThreadPoolExecutor(16) as ex: res = list(ex.map(banco, fontes().items()))
    agora = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    json.dump({"coletado_em": agora, "bancos": [{"nome": n, "itens": i} for n, u, i, e in res if i]},
              open(OUT/"bruto.json", "w"), ensure_ascii=False, separators=(",", ":"))
    json.dump({"coletado_em": agora, "consultados": len(res), "com_dados": sum(1 for r in res if r[2]),
               "itens": sum(len(r[2]) for r in res),
               "detalhe": [{"nome": n, "itens": len(i), "erro": e} for n, u, i, e in res]},
              open(OUT/"saude.json", "w"), ensure_ascii=False, indent=1)
    print(len(res), sum(len(r[2]) for r in res))
