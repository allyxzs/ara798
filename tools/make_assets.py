#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (cena jardim + tesoura, PIL)."""
import math
import os

from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CREME, TERRA, TERRA_CLARA, MADEIRA = "#f3ecd7", "#5d4030", "#7a5a40", "#8a6a48"
VERDE, VERDE_CLARO, SECO, AMBAR, VERMELHO = "#3e7d32", "#57a047", "#a9744a", "#c99700", "#b3392e"
TINTA, ETIQUETA = "#2f4423", "#e8d9ae"


def fonte(tamanho, negrito=False):
    nome = "DejaVuSans-Bold.ttf" if negrito else "DejaVuSans.ttf"
    for base in ("/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/"):
        caminho = base + nome
        if os.path.exists(caminho):
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def planta_viva(d, x, y, r=26):
    d.line([x, y, x, y - 44], fill="#2c5a24", width=6)
    for dx, dy, cor in ((-r // 2, -52, VERDE), (r // 2, -52, VERDE_CLARO),
                        (0, -52 - r // 2, "#478c3a")):
        d.ellipse([x + dx - r // 2, y + dy - r // 2,
                   x + dx + r // 2, y + dy + r // 2], fill=cor)


def galho_seco(d, x, y, queda=0):
    """Galho seco marrom; `queda` (0..1) tomba e some após o corte."""
    if queda >= 1:
        d.line([x - 22, y - 2, x + 24, y - 8], fill=SECO, width=5)  # no chão
        return
    ang = queda * 1.2
    def rot(px, py):
        c, s = math.cos(ang), math.sin(ang)
        return (x + px * c - py * s, y + px * s + py * c)
    for (x1, y1), (x2, y2) in [((0, 0), (0, -52)), ((0, -26), (-24, -48)),
                               ((0, -34), (24, -58)), ((0, -52), (-10, -72)),
                               ((24, -58), (34, -72)), ((-24, -48), (-34, -60))]:
        d.line([rot(x1, y1), rot(x2, y2)], fill=SECO, width=6)
    if queda == 0:  # linha tracejada de corte
        for i in range(4):
            d.line([x - 24 + i * 13, y - 10, x - 17 + i * 13, y - 10],
                   fill="#e2574c", width=3)


def tesoura(d, x, y, abertura=0.45, escala=1.0):
    """Tesoura de poda: lâminas metálicas + cabos vermelhos."""
    for sinal, cor in ((1, "#9aa3a8"), (-1, "#c3ccd1")):
        ang = -math.pi / 2 + sinal * abertura
        ponta = (x + math.cos(ang) * 78 * escala, y + math.sin(ang) * 78 * escala)
        d.line([(x, y), ponta], fill=cor, width=int(11 * escala))
        ang_cabo = math.pi / 2 + sinal * (abertura + 0.25)
        cabo = (x + math.cos(ang_cabo) * 52 * escala,
                y + math.sin(ang_cabo) * 52 * escala)
        d.line([(x, y), cabo], fill="#6e7a80", width=int(8 * escala))
        r = 17 * escala
        d.ellipse([cabo[0] - r, cabo[1] - r * 0.72, cabo[0] + r, cabo[1] + r * 0.72],
                  outline=VERMELHO, width=int(9 * escala))
    d.ellipse([x - 7, y - 7, x + 7, y + 7], fill="#4c565c")
    d.ellipse([x - 3, y - 3, x + 3, y + 3], fill="#d8dee1")


def canteiro(d, x, y, largura, arquivo, plantas):
    """plantas: lista de (nome, classe, queda)."""
    d.rounded_rectangle([x, y, x + 190, y + 34], 6, fill=ETIQUETA,
                        outline="#a98d55", width=2)
    d.text((x + 12, y + 7), arquivo, font=fonte(19), fill="#5d4a26")
    topo = y + 30
    d.rounded_rectangle([x, topo, x + largura, topo + 128], 10, fill=TERRA,
                        outline=MADEIRA, width=7)
    for i in range(4):
        d.line([x + 8, topo + 30 + i * 28, x + largura - 8, topo + 30 + i * 28],
               fill="#54382a", width=10)
    passo = largura // max(1, len(plantas))
    for i, (nome, classe, queda) in enumerate(plantas):
        px, py = x + passo // 2 + i * passo, topo + 96
        if classe == "vivo":
            planta_viva(d, px, py)
        elif classe == "revisar":
            d.line([px, py, px, py - 44], fill=AMBAR, width=6)
            for a in range(0, 360, 30):
                p1 = (px + 24 * math.cos(math.radians(a)),
                      py - 62 + 24 * math.sin(math.radians(a)))
                p2 = (px + 24 * math.cos(math.radians(a + 16)),
                      py - 62 + 24 * math.sin(math.radians(a + 16)))
                d.line([p1, p2], fill="#e0b62e", width=4)
            d.text((px - 5, py - 74), "?", font=fonte(26, True), fill="#f0cf6b")
        else:
            galho_seco(d, px, py, queda)
        cor = "#f3ecd7" if classe == "vivo" else (
            "#f0cf6b" if classe == "revisar" else "#e0b48c")
        d.text((px, py + 8), nome, font=fonte(15), fill=cor, anchor="ma")


def cena(quadro=0, total=1):
    """quadro/total animam a tesoura podando os galhos secos da direita."""
    img = Image.new("RGB", (1200, 760), CREME)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1200, 128], fill="#e9dfc2")
    tesoura(d, 92, 72, abertura=0.5 - 0.35 * abs(math.sin(quadro / max(1, total) * math.pi * 3)),
            escala=0.72)
    d.text((170, 26), "ARA 798 — Dead Code Hunter", font=fonte(40, True), fill=TINTA)
    d.text((172, 78), "o jardim podado: galho seco sai, planta viva fica",
           font=fonte(23), fill="#6b5a43")
    t = quadro / max(1, total - 1) if total > 1 else 0
    queda1 = min(1, max(0, (t - 0.25) * 3))
    queda2 = min(1, max(0, (t - 0.6) * 3))
    canteiro(d, 40, 152, 1120, "pedidos.py", [
        ("processar_pedido", "vivo", 0), ("calcular_total", "vivo", 0),
        ("salvar_pedido", "vivo", 0), ("TAXA_ANTIGA", "morto", queda1)])
    canteiro(d, 40, 352, 1120, "legado.py", [
        ("funcao_esquecida", "morto", queda1), ("ClasseAntiga", "morto", queda2),
        ("ajudante_orfao", "morto", queda2), ("ciclo_a ↔ ciclo_b", "morto", queda2)])
    canteiro(d, 40, 552, 700, "api_publica.py", [
        ("exportar_csv_legado", "revisar", 0), ("formatar_data_legado", "revisar", 0)])
    # tesoura viajando até o próximo galho seco
    if total > 1:
        alvos = [(1020, 300), (330, 500), (610, 500), (1020, 500)]
        seg = min(len(alvos) - 1, int(t * len(alvos)))
        fx, fy = alvos[seg]
        fecha = abs(math.sin(t * math.pi * len(alvos) * 2))
        tesoura(d, fx, fy - 30, abertura=0.08 + 0.42 * fecha, escala=0.85)
        linhas = int(196 * min(1, t * 1.15))
        d.rounded_rectangle([780, 600, 1160, 700], 10, fill="#fdf8ea",
                            outline="#cbbd93", width=3)
        d.text((800, 620), f"{linhas} linhas podadas", font=fonte(30, True),
               fill=VERMELHO)
        d.text((806, 662), "na ordem segura, folhas primeiro",
               font=fonte(19), fill="#6b5a43")
    else:
        d.rounded_rectangle([780, 600, 1160, 700], 10, fill="#fdf8ea",
                            outline="#cbbd93", width=3)
        d.text((800, 620), "196 linhas podadas", font=fonte(30, True), fill=VERMELHO)
        d.text((806, 662), "53,1% do jardim · revisar: 37 linhas",
               font=fonte(19), fill="#6b5a43")
        tesoura(d, 1020, 448, abertura=0.35, escala=0.85)
    return img


def main():
    assets = os.path.join(RAIZ, "assets")
    os.makedirs(assets, exist_ok=True)
    cena().save(os.path.join(assets, "print.png"))
    quadros = [cena(i, 16) for i in range(16)]
    quadros[0].save(os.path.join(assets, "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=220, loop=0)
    print("assets/print.png e assets/demo.gif gerados")


if __name__ == "__main__":
    main()
