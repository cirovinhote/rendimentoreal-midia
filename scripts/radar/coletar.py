"""ATENCAO: por regra do Open Finance estes numeros sao das operacoes contratadas no
MES ANTERIOR FECHADO (M-1). Nao sao a oferta do dia. Uso: regua de plausibilidade.

Coleta os produtos de renda fixa bancaria (CDB, RDB, LCI, LCA) que os bancos
publicam nos dados abertos do Open Finance Brasil. Somente dados publicos, sem login.
Grava radar/referencia.json (faixas por prazo, sem emissor) e radar/saude.json."""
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
        while pag <= 150:
            d = ler(f"{url}?page={pag}&page-size=100")
            x = d.get("data") or []
            x = x if isinstance(x, list) else [x]
            itens += x
            if not x or pag >= int((d.get("meta") or {}).get("totalPages") or 1): break
            pag += 1
        return nome, url, itens, None
    except Exception as e:
        return nome, url, itens, f"{type(e).__name__}: {e}"[:160]

PRAZO = {"1_360": "ate 1 ano", "361_1080": "1 a 3 anos", "1081+": "acima de 3 anos"}
NOMES = {"CDI": "cdi", "DI": "cdi", "PRE_FIXADO": "aa", "IPCA": "ipca"}

def quantil(v, q):
    v = sorted(v); return v[min(len(v) - 1, int(q * len(v)))]

def referencia(res):
    """Mediana e percentil 95 das taxas maximas, um voto por produto distinto (pessoa fisica, XP e BTG)."""
    g = {}
    for nome, _, itens, _ in res:
        if nome not in ("Banco XP S.A.", "BTG Investimentos"): continue
        for i in itens:
            c = i.get("investmentConditions") or {}; x = i.get("index") or {}
            t, u, pz = i.get("investmentType"), NOMES.get(x.get("indexer")), PRAZO.get(c.get("expirationPeriod"))
            if i.get("targetAudience") != "PESSOA_NATURAL" or t not in ("CDB", "LCA", "LCI") or not u or not pz: continue
            m = round(float((x.get("issueRemunerationRate") or {}).get("maximum") or 0) * 100, 2)
            if m <= 0 or (u == "cdi" and m > 150): continue   # campos zerados e promocoes
            liq = "diaria" if c.get("redemptionTerm") == "DIARIA" else "vencimento"
            g.setdefault((t, u, liq, pz), set()).add((nome, i.get("issuerInstitutionName"), m, json.dumps(x, sort_keys=True), json.dumps(c, sort_keys=True)))
    return [{"tipo": k[0], "unid": k[1], "liquidez": k[2], "prazo": k[3], "produtos": len(v),
             "mediana": quantil([y[2] for y in v], .5), "p95": quantil([y[2] for y in v], .95)} for k, v in sorted(g.items())]

if __name__ == "__main__":
    with ThreadPoolExecutor(16) as ex: res = list(ex.map(banco, fontes().items()))
    agora = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    json.dump({"coletado_em": agora, "periodo": "operacoes do mes anterior fechado (M-1)", "faixas": referencia(res)},
              open(OUT/"referencia.json", "w"), ensure_ascii=False, indent=1)
    json.dump({"coletado_em": agora, "consultados": len(res), "com_dados": sum(1 for r in res if r[2]),
               "itens": sum(len(r[2]) for r in res),
               "detalhe": [{"nome": n, "itens": len(i), "erro": e} for n, u, i, e in res]},
              open(OUT/"saude.json", "w"), ensure_ascii=False, indent=1)
    print(len(res), sum(len(r[2]) for r in res))
