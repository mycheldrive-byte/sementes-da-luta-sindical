import json
import re
from datetime import datetime
from urllib.parse import urlparse
import feedparser

# 1. FONTES ELEGÍVEIS (RSS oficiais - você pode adicionar quantos quiser)
FONTES = [
    # Partidos e Organizações
    {"nome": "PSTU", "url": "https://www.pstu.org.br/feed/", "categoria_padrao": "Artigos e Análises"},
    {"nome": "PSOL", "url": "https://psol50.org.br/feed/", "categoria_padrao": "Notícias e Reportagens"},
    {"nome": "PT", "url": "https://pt.org.br/feed/", "categoria_padrao": "Notícias e Reportagens"},
    {"nome": "PCdoB", "url": "https://pcdob.org.br/feed/", "categoria_padrao": "Artigos e Análises"},
    {"nome": "PCB", "url": "https://pcb.org.br/portal2/feed/", "categoria_padrao": "Artigos e Análises"},
    {"nome": "MST", "url": "https://mst.org.br/feed/", "categoria_padrao": "Notícias e Reportagens"},
    {"nome": "UNE", "url": "https://www.une.org.br/feed/", "categoria_padrao": "Notícias e Reportagens"},
    {"nome": "CSP-Conlutas", "url": "https://cspconlutas.org.br/feed/", "categoria_padrao": "Notícias e Reportagens"},
    {"nome": "CUT", "url": "https://www.cut.org.br/rss", "categoria_padrao": "Notícias e Reportagens"},
    {"nome": "CTB", "url": "https://ctb.org.br/feed/", "categoria_padrao": "Notícias e Reportagens"},
    # Bancários (sem CONTEC)
    {"nome": "Contraf-CUT", "url": "https://contrafcut.com.br/feed/", "categoria_padrao": "Notícias e Reportagens"},
    {"nome": "Bancários Bauru", "url": "https://www.bancariosbauru.com.br/feed/", "categoria_padrao": "Notícias e Reportagens"},
    {"nome": "Bancários Brasília", "url": "https://bancariosdf.com.br/portal/feed/", "categoria_padrao": "Notícias e Reportagens"},
    # Adicione aqui Google Alerts RSS (ex: Palestina, Cuba, Venezuela, Marxists.org, América Latina, etc.)
]

# 2. REGRAS NEGOCIAIS (Eixos Temáticos)
TERMOS_APROVAVEIS = [
    # Luta sindical e trabalhista
    r"\bmovimento sindical\b", r"\bclasse trabalhadora\b", r"\bdireitos dos trabalhadores\b",
    r"\bgreve\b", r"\bsindicato dos bancários\b", r"\bconfederação nacional dos bancários\b",
    r"\bcontraf\b", r"\bconclat\b", r"\bbancári[oa]s\b", r"\bplr\b", r"\bcct\b",
    # Opressões e ambiente de trabalho
    r"\bracismo\b", r"\bantirracis\w*\b", r"\bmachismo\b", r"\bmulheres\b",
    r"\bassédio moral\b", r"\blgbtq\w*\b", r"\blgbt\b",
    # Internacionalismo e soberania
    r"\bautodeterminação\b", r"\bpalestin\w*\b", r"\bgaza\b", r"\bcuba\w*\b",
    r"\bvenezuel\w*\b", r"\banticolonial\w*\b", r"\báfrica\b", r"\bafrican\w*\b",
    r"\bamérica latina\b", r"\blatino-american\w*\b",
    # Ideologia e economia política
    r"\bsocialism\w*\b", r"\bcomunism\w*\b", r"\banticapitalis\w*\b",
    r"\bantifascis\w*\b", r"\bneoliberalism\w*\b", r"\bburguesia\b",
    r"\bmarx\w*\b", r"\bengels\b", r"\blênin\b", r"\blenin\b", r"\btrotsk\w*\b",
    r"\bstálin\b", r"\bstalin\b", r"\brosa luxemburgo\b", r"\bgramsci\b", r"\bnahuel moreno\b"
]

# Exclusão explícita (ex.: evitar fontes/elogios vinculados à CONTEC)
TERMOS_BLOQUEIO_FONTE = ["contec.org.br"]

def limpar_html(texto):
    if not texto:
        return ""
    limpo = re.sub(r"<[^>]+>", "", texto)
    return re.sub(r"\s+", " ", limpo).strip()[:280] + ("..." if len(limpo) > 280 else "")

def classificar_item(titulo, resumo):
    texto_busca = f"{titulo} {resumo}".lower()
    matches = []
    for padrao in TERMOS_APROVAVEIS:
        if re.search(padrao, texto_busca):
            matches.append(padrao.replace(r"\b", "").replace(r"\w*", ""))
    return list(set(matches))

def executar_radar():
    aprovaveis = []
    pendentes = []
    urls_vistas = set()

    for fonte in FONTES:
        print(f"Lendo: {fonte['nome']}...")
        try:
            feed = feedparser.parse(fonte["url"])
            for entry in feed.entries[:10]: # últimas 10 de cada fonte
                link = getattr(entry, "link", "")
                if not link or link in urls_vistas:
                    continue

                # Bloqueio de domínio excluído
                dominio = urlparse(link).netloc.lower()
                if any(b in dominio for b in TERMOS_BLOQUEIO_FONTE):
                    continue

                urls_vistas.add(link)
                titulo = getattr(entry, "title", "Sem título").strip()
                resumo = limpar_html(getattr(entry, "summary", ""))
                data_pub = getattr(entry, "published", datetime.now().strftime("%Y-%m-%d"))

                eixos_encontrados = classificar_item(titulo, resumo)

                item = {
                    "titulo": titulo,
                    "resumo": resumo,
                    "fonte": fonte["nome"],
                    "url": link,
                    "data": data_pub,
                    "categoria_sugerida": fonte["categoria_padrao"],
                    "palavras_chave": eixos_encontrados,
                    "score": len(eixos_encontrados)
                }

                if item["score"] > 0:
                    item["status"] = "aprovavel"
                    aprovaveis.append(item)
                else:
                    item["status"] = "pendente"
                    pendentes.append(item)
        except Exception as e:
            print(f"  [Aviso] Falha ao ler {fonte['nome']}: {e}")

    # Ordena aprovaveis por maior relevância (score)
    aprovaveis.sort(key=lambda x: x["score"], reverse=True)

    resultado = {
        "atualizado_em": datetime.now().isoformat(),
        "total_aprovaveis": len(aprovaveis),
        "total_pendentes": len(pendentes),
        "aprovaveis": aprovaveis,
        "pendentes": pendentes
    }

    with open("radar.json", "w", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=2)

    print(f"Concluído! {len(aprovaveis)} aprovaveis | {len(pendentes)} pendentes salvos em radar.json")

if __name__ == "__main__":
    executar_radar()
