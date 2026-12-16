import json
import sys

from . import __version__
from .core import analisar, grafico_svg, relatorio_demo, resumo_texto
from .server import PORTA, servir

USO = f"""ARA 798 — Dead Code Hunter (jardim podado)
Código morto removido com segurança: alcançabilidade, confiança e ordem de poda.
Nada sai da máquina.

Uso:
  ara798 demo                        jardim determinístico de exemplo
  ara798 analisar exemplo/simbolos.json [--json]
                                     analisa um mapa de símbolos JSON
                                     (sem arquivo ou "-": lê do stdin)
  ara798 grafico [arquivo]           gera o SVG dos canteiros (ou stdout)
  ara798 serve                       interface web em http://127.0.0.1:{PORTA}
  ara798 --version | --help
"""


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("--help", "-h", "ajuda"):
        print(USO)
        return 0
    comando, resto = args[0], args[1:]
    try:
        if comando in ("--version", "-v"):
            print("ara798", __version__)
        elif comando == "demo":
            print(resumo_texto(relatorio_demo()), end="")
        elif comando == "grafico":
            if resto:
                with open(resto[0], "w", encoding="utf-8") as f:
                    f.write(grafico_svg())
            else:
                print(grafico_svg(), end="")
        elif comando == "serve":
            servir()
        elif comando == "analisar":
            json_out = "--json" in resto
            resto = [a for a in resto if a != "--json"]
            texto = (open(resto[0], encoding="utf-8").read()
                     if resto and resto[0] != "-" else sys.stdin.read())
            rel = analisar(json.loads(texto))
            if json_out:
                print(json.dumps(rel, ensure_ascii=False, indent=2))
            else:
                print(resumo_texto(rel), end="")
        else:
            print("comando desconhecido:", comando, file=sys.stderr)
            print(USO)
            return 1
    except (ValueError, OSError) as e:
        print("erro:", e, file=sys.stderr)
        return 1
    return 0
