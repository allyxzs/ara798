"""Núcleo do ARA 798 — Dead Code Hunter.

Recebe um mapa de símbolos (nome, tipo, arquivo, linha, linhas, referências,
exportado) e os pontos de entrada do programa, e decide o que está vivo e o
que é galho seco:

- alcançabilidade por BFS a partir das entradas (raízes fortes);
- símbolos exportados entram como raízes fracas: podem ter uso externo que a
  análise interna não vê, então caem em "revisar", nunca em "morto certo";
- privado inalcançável e sem nenhuma referência: morto certo;
- privado inalcançável referenciado só por outros mortos: sai junto, na ordem;
- ciclos entre mortos são detectados (componentes fortemente conexos);
- ordem segura de remoção: folhas primeiro (quem ninguém referencia sai antes
  de quem ele referencia), para cada passo intermediário continuar íntegro.

Ressalva honesta: análise estática não enxerga reflexão, despacho dinâmico,
plugins nem uso externo de API pública. Confira antes de podar.
"""

from collections import deque

CLASSES = ("vivo", "morto_certo", "so_por_mortos", "revisar_exportado")
ROTULOS = {
    "vivo": "vivo",
    "morto_certo": "morto certo (podar)",
    "so_por_mortos": "só referenciado por mortos (podar junto)",
    "revisar_exportado": "exportado sem uso interno (revisar)",
}


def _validar(dados):
    if not isinstance(dados, dict):
        raise ValueError("entrada deve ser um objeto JSON")
    simbolos = dados.get("simbolos")
    if not isinstance(simbolos, list) or not simbolos:
        raise ValueError("'simbolos' deve ser uma lista não vazia")
    entradas = dados.get("entradas") or []
    if not isinstance(entradas, list):
        raise ValueError("'entradas' deve ser uma lista de nomes")
    vistos = set()
    limpos = []
    for i, s in enumerate(simbolos):
        if not isinstance(s, dict) or not str(s.get("nome", "")).strip():
            raise ValueError(f"símbolo {i} sem 'nome'")
        nome = str(s["nome"]).strip()
        if nome in vistos:
            raise ValueError(f"símbolo duplicado: {nome}")
        vistos.add(nome)
        refs = s.get("referencia") or []
        if not isinstance(refs, list):
            raise ValueError(f"'referencia' de {nome} deve ser lista")
        limpos.append({
            "nome": nome,
            "tipo": str(s.get("tipo") or "funcao"),
            "arquivo": str(s.get("arquivo") or "(sem arquivo)"),
            "linha": int(s.get("linha") or 0),
            "linhas": max(0, int(s.get("linhas") or 0)),
            "referencia": [str(r) for r in refs],
            "exportado": bool(s.get("exportado")),
        })
    return limpos, [str(e) for e in entradas]


def _alcancaveis(raizes, grafo):
    """BFS: conjunto alcançável a partir das raízes (inclusive elas)."""
    vistos = set()
    fila = deque(r for r in raizes if r in grafo)
    while fila:
        atual = fila.popleft()
        if atual in vistos:
            continue
        vistos.add(atual)
        fila.extend(grafo[atual])
    return vistos


def _ciclos(nos, grafo):
    """Componentes fortemente conexos (Tarjan) restritos a `nos`.

    Retorna só os ciclos de verdade: SCC com 2+ nós ou autorreferência.
    """
    indice, baixo, pilha, na_pilha, resultado = {}, {}, [], set(), []
    contador = [0]

    def forte(v):
        indice[v] = baixo[v] = contador[0]
        contador[0] += 1
        pilha.append(v)
        na_pilha.add(v)
        for w in grafo[v]:
            if w not in nos:
                continue
            if w not in indice:
                forte(w)
                baixo[v] = min(baixo[v], baixo[w])
            elif w in na_pilha:
                baixo[v] = min(baixo[v], indice[w])
        if baixo[v] == indice[v]:
            comp = []
            while True:
                w = pilha.pop()
                na_pilha.discard(w)
                comp.append(w)
                if w == v:
                    break
            if len(comp) > 1 or v in grafo[v]:
                resultado.append(sorted(comp))

    for v in sorted(nos):
        if v not in indice:
            forte(v)
    return sorted(resultado)


def _ordem_remocao(mortos, referenciado_por, chave):
    """Folhas primeiro: sai antes quem nenhum morto restante referencia.

    Assim, quando um símbolo é removido, ninguém que ficou para trás apontava
    para ele. Membros de ciclo não têm folha: saem juntos, ao final.
    """
    restantes = set(mortos)
    ordem = []
    while restantes:
        folhas = [n for n in restantes
                  if not (referenciado_por[n] & restantes)]
        if not folhas:  # só restou ciclo(s): remover em bloco
            ordem.extend(sorted(restantes, key=chave))
            break
        folhas.sort(key=chave)
        ordem.extend(folhas)
        restantes -= set(folhas)
    return ordem


def analisar(dados):
    """Analisa o mapa de símbolos e devolve o relatório completo (dict)."""
    simbolos, entradas = _validar(dados)
    por_nome = {s["nome"]: s for s in simbolos}
    avisos = []

    grafo = {}
    referenciado_por = {s["nome"]: set() for s in simbolos}
    for s in simbolos:
        alvos = []
        for ref in s["referencia"]:
            if ref == s["nome"]:
                alvos.append(ref)  # autorreferência conta p/ ciclo
            elif ref in por_nome:
                alvos.append(ref)
            else:
                avisos.append(f"{s['nome']} referencia símbolo desconhecido: {ref}")
        grafo[s["nome"]] = sorted(set(alvos))
        for alvo in grafo[s["nome"]]:
            referenciado_por[alvo].add(s["nome"])

    entradas_validas = [e for e in entradas if e in por_nome]
    for e in entradas:
        if e not in por_nome:
            avisos.append(f"entrada desconhecida ignorada: {e}")
    if not entradas_validas:
        avisos.append("nenhuma entrada válida: tudo que não é exportado "
                      "aparece como morto — confira as entradas")

    vivos = _alcancaveis(entradas_validas, grafo)
    exportados = [s["nome"] for s in simbolos if s["exportado"]]
    via_exportado = _alcancaveis(exportados, grafo) - vivos
    mortos = set(por_nome) - vivos - via_exportado

    detalhe = {}
    for s in simbolos:
        nome = s["nome"]
        quem = sorted(referenciado_por[nome])
        if nome in vivos:
            classe, conf = "vivo", 0
            motivo = ("ponto de entrada" if nome in entradas_validas
                      else "alcançável a partir de uma entrada")
        elif nome in via_exportado:
            classe = "revisar_exportado"
            if s["exportado"]:
                conf = 40
                motivo = ("exportado e sem uso interno: pode ter uso externo "
                          "que a análise não vê — revisar antes de remover")
            else:
                conf = 45
                motivo = ("alcançável só a partir de símbolo exportado sem uso "
                          "interno — revisar junto com ele")
        elif not quem or quem == [nome]:
            classe, conf = "morto_certo", 95
            motivo = "privado, inalcançável e sem nenhuma referência"
        else:
            classe, conf = "so_por_mortos", 85
            motivo = ("privado e inalcançável; só é referenciado por código "
                      "morto (" + ", ".join(quem) + ")")
        detalhe[nome] = {**s, "classe": classe, "confianca_remocao": conf,
                         "motivo": motivo, "referenciado_por": quem,
                         "referencia": grafo[nome]}

    chave = lambda n: (por_nome[n]["arquivo"], por_nome[n]["linha"], n)
    ordem = _ordem_remocao(mortos, referenciado_por, chave)
    ciclos = _ciclos(mortos, grafo)

    linhas_total = sum(s["linhas"] for s in simbolos)
    linhas_mortas = sum(por_nome[n]["linhas"] for n in mortos)
    linhas_revisar = sum(por_nome[n]["linhas"] for n in via_exportado)
    contagem = {c: sum(1 for d in detalhe.values() if d["classe"] == c)
                for c in CLASSES}

    por_arquivo = {}
    for d in detalhe.values():
        a = por_arquivo.setdefault(d["arquivo"], {
            "arquivo": d["arquivo"], "total": 0, "vivos": 0, "mortos": 0,
            "revisar": 0, "linhas_mortas": 0})
        a["total"] += 1
        if d["classe"] == "vivo":
            a["vivos"] += 1
        elif d["classe"] == "revisar_exportado":
            a["revisar"] += 1
        else:
            a["mortos"] += 1
            a["linhas_mortas"] += d["linhas"]

    return {
        "agente": "ara798",
        "resumo": {
            "total_simbolos": len(simbolos),
            "entradas": entradas_validas,
            **{c: contagem[c] for c in CLASSES},
            "linhas_total": linhas_total,
            "linhas_economizaveis": linhas_mortas,
            "linhas_revisar": linhas_revisar,
            "percentual_economizavel": (round(100 * linhas_mortas / linhas_total, 1)
                                        if linhas_total else 0.0),
            "ciclos_mortos": len(ciclos),
        },
        "simbolos": sorted(detalhe.values(),
                           key=lambda d: (d["arquivo"], d["linha"], d["nome"])),
        "ordem_remocao": ordem,
        "ciclos_mortos": ciclos,
        "por_arquivo": [por_arquivo[k] for k in sorted(por_arquivo)],
        "avisos": sorted(set(avisos)),
    }


# ---------------------------------------------------------------- demo fixa
def dados_demo():
    """Projeto fictício determinístico cobrindo todas as classes."""
    def s(nome, tipo, arquivo, linha, linhas, refs=(), exportado=False):
        return {"nome": nome, "tipo": tipo, "arquivo": arquivo, "linha": linha,
                "linhas": linhas, "referencia": list(refs),
                "exportado": exportado}
    return {
        "entradas": ["main"],
        "simbolos": [
            s("main", "funcao", "app.py", 10, 18,
              ["processar_pedido", "gerar_relatorio"]),
            s("processar_pedido", "funcao", "pedidos.py", 22, 34,
              ["calcular_total", "salvar_pedido"]),
            s("calcular_total", "funcao", "pedidos.py", 60, 21, ["arredondar"]),
            s("arredondar", "funcao", "util.py", 8, 9),
            s("salvar_pedido", "funcao", "pedidos.py", 85, 16),
            s("gerar_relatorio", "funcao", "relatorios.py", 14, 27,
              ["formatar_moeda"]),
            s("formatar_moeda", "funcao", "util.py", 20, 11),
            s("exportar_csv_legado", "funcao", "api_publica.py", 30, 24,
              ["formatar_data_legado"], exportado=True),
            s("formatar_data_legado", "funcao", "util.py", 34, 13),
            s("funcao_esquecida", "funcao", "legado.py", 12, 42),
            s("ClasseAntiga", "classe", "legado.py", 60, 88),
            s("ajudante_orfao", "funcao", "legado.py", 155, 19, ["util_morto"]),
            s("util_morto", "funcao", "util.py", 52, 14),
            s("ciclo_a", "funcao", "legado.py", 180, 17, ["ciclo_b"]),
            s("ciclo_b", "funcao", "legado.py", 200, 15, ["ciclo_a"]),
            s("TAXA_ANTIGA", "constante", "pedidos.py", 5, 1),
        ],
    }


def relatorio_demo():
    return analisar(dados_demo())


def resumo_texto(rel):
    r = rel["resumo"]
    linhas = [
        "ARA 798 — Dead Code Hunter · jardim podado",
        f"Símbolos: {r['total_simbolos']}  ·  entradas: "
        f"{', '.join(r['entradas']) or '(nenhuma)'}",
        f"Vivos: {r['vivo']}  ·  mortos certos: {r['morto_certo']}  ·  "
        f"só por mortos: {r['so_por_mortos']}  ·  revisar (exportado): "
        f"{r['revisar_exportado']}",
        f"Linhas economizáveis: {r['linhas_economizaveis']} de "
        f"{r['linhas_total']} ({r['percentual_economizavel']}%)  ·  "
        f"em revisão: {r['linhas_revisar']} linhas",
        "",
        "Canteiros (por arquivo):",
    ]
    for a in rel["por_arquivo"]:
        linhas.append(f"  {a['arquivo']:<16} {a['total']:>2} símbolos · "
                      f"{a['vivos']} vivos · {a['mortos']} secos · "
                      f"{a['revisar']} p/ revisar · "
                      f"{a['linhas_mortas']} linhas secas")
    linhas += ["", "Galhos secos e plantas em revisão:"]
    for d in rel["simbolos"]:
        if d["classe"] == "vivo":
            continue
        linhas.append(f"  [{ROTULOS[d['classe']]}] {d['nome']} "
                      f"({d['arquivo']}:{d['linha']}, {d['linhas']} linhas, "
                      f"confiança {d['confianca_remocao']}%)")
        linhas.append(f"      {d['motivo']}")
    if rel["ciclos_mortos"]:
        linhas += ["", "Ciclos entre mortos (remover em bloco):"]
        linhas += ["  " + " ↔ ".join(c) for c in rel["ciclos_mortos"]]
    linhas += ["", "Ordem segura de poda (folhas primeiro):"]
    por_nome = {d["nome"]: d for d in rel["simbolos"]}
    for i, nome in enumerate(rel["ordem_remocao"], 1):
        d = por_nome[nome]
        linhas.append(f"  {i}. {nome} ({d['arquivo']}:{d['linha']}, "
                      f"{d['linhas']} linhas)")
    if rel["avisos"]:
        linhas += ["", "Avisos:"] + [f"  ! {a}" for a in rel["avisos"]]
    linhas += ["", "Ressalva: análise estática não vê reflexão, despacho "
                   "dinâmico nem uso externo — revise antes de podar."]
    return "\n".join(linhas) + "\n"


# ---------------------------------------------------------------- gráfico
def grafico_svg(rel=None):
    """SVG determinístico: canteiros por arquivo com plantas vivas/secas."""
    rel = rel or relatorio_demo()
    por_arquivo = {}
    for d in rel["simbolos"]:
        por_arquivo.setdefault(d["arquivo"], []).append(d)
    arquivos = sorted(por_arquivo)
    largura, margem = 880, 170
    altura = 96 + len(arquivos) * 64 + 46
    cores = {"vivo": "#3e7d32", "morto_certo": "#8a5a33",
             "so_por_mortos": "#b07a45", "revisar_exportado": "#c99700"}
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" '
         f'height="{altura}" viewBox="0 0 {largura} {altura}">',
         f'<rect width="{largura}" height="{altura}" fill="#f7f1de"/>',
         '<text x="24" y="36" font-family="Georgia,serif" font-size="22" '
         'fill="#2f4423">ARA 798 — jardim podado: vivos × galhos secos</text>',
         '<text x="24" y="58" font-family="monospace" font-size="12" '
         'fill="#6b5a43">verde = vivo · marrom = morto (podar) · '
         'âmbar = exportado, revisar · tamanho ∝ linhas</text>']
    y = 84
    for arquivo in arquivos:
        sims = por_arquivo[arquivo]
        p.append(f'<rect x="{margem}" y="{y}" width="{largura - margem - 24}" '
                 f'height="48" rx="6" fill="#5d4030"/>')
        p.append(f'<rect x="{margem}" y="{y}" width="{largura - margem - 24}" '
                 f'height="10" rx="5" fill="#7a5a40"/>')
        p.append(f'<text x="24" y="{y + 30}" font-family="monospace" '
                 f'font-size="13" fill="#2f4423">{arquivo}</text>')
        x = margem + 26
        for d in sims:
            r = 7 + min(13, d["linhas"] // 6)
            cor = cores[d["classe"]]
            cy = y + 30
            p.append(f'<line x1="{x}" y1="{y + 46}" x2="{x}" y2="{cy}" '
                     f'stroke="{cor}" stroke-width="3"/>')
            if d["classe"] == "vivo":
                p.append(f'<circle cx="{x - r // 2}" cy="{cy - 4}" r="{r // 2 + 3}" fill="{cor}"/>'
                         f'<circle cx="{x + r // 2}" cy="{cy - 4}" r="{r // 2 + 3}" fill="#57a047"/>'
                         f'<circle cx="{x}" cy="{cy - r // 2 - 4}" r="{r // 2 + 2}" fill="{cor}"/>')
            elif d["classe"] == "revisar_exportado":
                p.append(f'<circle cx="{x}" cy="{cy - 6}" r="{r // 2 + 3}" '
                         f'fill="none" stroke="{cor}" stroke-width="3" '
                         f'stroke-dasharray="4 3"/>')
            else:  # galho seco: raminhos + marca de corte
                p.append(f'<path d="M{x} {cy} l{-r} {-r} M{x} {cy} l{r} {-r - 3} '
                         f'M{x} {cy - 6} l{-r // 2} {-r}" stroke="{cor}" '
                         f'stroke-width="3" fill="none"/>')
                p.append(f'<line x1="{x - 9}" y1="{y + 40}" x2="{x + 9}" '
                         f'y2="{y + 40}" stroke="#b3392e" stroke-width="2" '
                         f'stroke-dasharray="4 3"/>')
            p.append(f'<text x="{x}" y="{y + 62}" font-family="monospace" '
                     f'font-size="8" fill="#6b5a43" text-anchor="middle">'
                     f'{d["nome"][:16]}</text>')
            x += 74
        y += 64
    r = rel["resumo"]
    p.append(f'<text x="24" y="{altura - 16}" font-family="monospace" '
             f'font-size="13" fill="#2f4423">poda segura: '
             f'{r["linhas_economizaveis"]} linhas '
             f'({r["percentual_economizavel"]}%) · revisar: '
             f'{r["linhas_revisar"]} linhas</text>')
    p.append("</svg>")
    return "\n".join(p) + "\n"
