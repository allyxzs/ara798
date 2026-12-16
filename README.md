![demo](assets/demo.gif)

# ARA 798 — Dead Code Hunter

<img src="assets/logo.svg" width="120" alt="logo: tesoura de poda, planta viva e galho seco">

**O jardim podado: galho seco sai, planta viva fica — com ordem segura de corte.**

Código morto é galho seco: ocupa o canteiro, confunde quem lê e ninguém sabe se
pode cortar. O Dead Code Hunter recebe o mapa de símbolos do seu projeto
(nome, tipo, arquivo, linha, tamanho, quem ele referencia e se é exportado)
mais os pontos de entrada, e faz a poda com critério:

- **Alcançabilidade (BFS)** a partir das entradas: o que é alcançável está vivo.
- **Exportados são raízes fracas**: símbolo exportado sem uso interno pode ter
  uso externo que a análise não vê — vai para **revisar**, nunca para "morto certo".
- **Quatro classes com confiança e motivo por símbolo**: vivo · morto certo
  (privado, inalcançável, sem referências — 95%) · só referenciado por mortos
  (sai junto — 85%) · exportado sem uso interno (revisar — 40–45%).
- **Ciclos entre mortos** detectados (componentes fortemente conexos) e
  marcados para remoção em bloco.
- **Ordem segura de remoção, folhas primeiro**: quem ninguém referencia sai
  antes de quem ele referencia, então cada passo intermediário continua íntegro.
- **Linhas economizáveis** e percentual, por arquivo (os canteiros) e no total.

> ⚠️ **Ressalva honesta:** análise estática não enxerga reflexão, despacho
> dinâmico, plugins, entry points declarados em configuração nem uso externo
> de API pública. O relatório é um mapa de poda, não uma sentença: revise
> cada galho antes de remover, principalmente os marcados "revisar".

![print da interface jardim podado](assets/print.png)

## Demo (saída real)

```console
$ ./bin/ara798 demo
ARA 798 — Dead Code Hunter · jardim podado
Símbolos: 16  ·  entradas: main
Vivos: 7  ·  mortos certos: 4  ·  só por mortos: 3  ·  revisar (exportado): 2
Linhas economizáveis: 196 de 369 (53.1%)  ·  em revisão: 37 linhas

Canteiros (por arquivo):
  api_publica.py    1 símbolos · 0 vivos · 0 secos · 1 p/ revisar · 0 linhas secas
  app.py            1 símbolos · 1 vivos · 0 secos · 0 p/ revisar · 0 linhas secas
  legado.py         5 símbolos · 0 vivos · 5 secos · 0 p/ revisar · 181 linhas secas
  pedidos.py        4 símbolos · 3 vivos · 1 secos · 0 p/ revisar · 1 linhas secas
  relatorios.py     1 símbolos · 1 vivos · 0 secos · 0 p/ revisar · 0 linhas secas
  util.py           4 símbolos · 2 vivos · 1 secos · 1 p/ revisar · 14 linhas secas

Galhos secos e plantas em revisão:
  [exportado sem uso interno (revisar)] exportar_csv_legado (api_publica.py:30, 24 linhas, confiança 40%)
      exportado e sem uso interno: pode ter uso externo que a análise não vê — revisar antes de remover
  [morto certo (podar)] funcao_esquecida (legado.py:12, 42 linhas, confiança 95%)
      privado, inalcançável e sem nenhuma referência
  [morto certo (podar)] ClasseAntiga (legado.py:60, 88 linhas, confiança 95%)
      privado, inalcançável e sem nenhuma referência
  [morto certo (podar)] ajudante_orfao (legado.py:155, 19 linhas, confiança 95%)
      privado, inalcançável e sem nenhuma referência
  [só referenciado por mortos (podar junto)] ciclo_a (legado.py:180, 17 linhas, confiança 85%)
      privado e inalcançável; só é referenciado por código morto (ciclo_b)
  [só referenciado por mortos (podar junto)] ciclo_b (legado.py:200, 15 linhas, confiança 85%)
      privado e inalcançável; só é referenciado por código morto (ciclo_a)
  [morto certo (podar)] TAXA_ANTIGA (pedidos.py:5, 1 linhas, confiança 95%)
      privado, inalcançável e sem nenhuma referência
  [exportado sem uso interno (revisar)] formatar_data_legado (util.py:34, 13 linhas, confiança 45%)
      alcançável só a partir de símbolo exportado sem uso interno — revisar junto com ele
  [só referenciado por mortos (podar junto)] util_morto (util.py:52, 14 linhas, confiança 85%)
      privado e inalcançável; só é referenciado por código morto (ajudante_orfao)

Ciclos entre mortos (remover em bloco):
  ciclo_a ↔ ciclo_b

Ordem segura de poda (folhas primeiro):
  1. funcao_esquecida (legado.py:12, 42 linhas)
  2. ClasseAntiga (legado.py:60, 88 linhas)
  3. ajudante_orfao (legado.py:155, 19 linhas)
  4. TAXA_ANTIGA (pedidos.py:5, 1 linhas)
  5. util_morto (util.py:52, 14 linhas)
  6. ciclo_a (legado.py:180, 17 linhas)
  7. ciclo_b (legado.py:200, 15 linhas)

Ressalva: análise estática não vê reflexão, despacho dinâmico nem uso externo — revise antes de podar.
```

![grafico dos canteiros](assets/grafico.svg)

## Como rodar

Só Python 3.12+ da biblioteca padrão, zero dependências, tudo local:

```bash
./bin/ara798 demo                              # jardim de exemplo determinístico
./bin/ara798 analisar exemplo/simbolos.json    # analisa um mapa de símbolos
./bin/ara798 analisar exemplo/simbolos.json --json
./bin/ara798 grafico assets/grafico.svg        # SVG dos canteiros
./bin/ara798 serve                             # http://127.0.0.1:7980
make test                                      # unittest
make check                                     # testes + grafico (diff) + demo
```

### Formato de entrada

```json
{
  "entradas": ["main"],
  "simbolos": [
    {"nome": "main", "tipo": "funcao", "arquivo": "app.py", "linha": 10,
      "linhas": 18, "referencia": ["processar_pedido"], "exportado": false}
  ]
}
```

`referencia` lista os símbolos que este símbolo usa. Referências e entradas
desconhecidas viram avisos no relatório, sem quebrar a análise.

## Interface web

`./bin/ara798 serve` abre o **jardim podado** em `http://127.0.0.1:7980`:
canteiros de terra por arquivo com etiqueta de madeira, plantas verdes vivas,
galhos secos marrons com a linha tracejada de corte, plantas âmbar tracejadas
para revisar, a tesoura de poda no cabeçalho, placar da poda, ordem segura de
remoção e um formulário para colar o seu JSON de símbolos e analisar na hora.

## API

| Método | Rota | Descrição |
|---|---|---|
| GET | `/api/health` | `{"ok": true, "agente": "ara798", "porta": 7980, …}` |
| GET | `/api/demo` | relatório completo do jardim de exemplo |
| POST | `/api/analisar` | corpo = JSON de símbolos; devolve o relatório |

O relatório traz `resumo` (contagens, linhas economizáveis, percentual),
`simbolos` (classe, confiança e motivo de cada um), `ordem_remocao`,
`ciclos_mortos`, `por_arquivo` e `avisos`.

## Testes

```bash
python3 -m unittest discover -s tests -v   # 20 testes
```

Cobrem alcançabilidade BFS (incl. múltiplas entradas), as quatro classes e
suas confianças, só-referenciado-por-mortos, exportado usado/não usado, ciclo
morto (incl. autorreferência) × ciclo vivo, ordem de remoção folhas-primeiro,
linhas economizáveis, avisos, entradas inválidas, demo × exemplo equivalentes,
gráfico determinístico e o servidor (health, demo, página, POST válido e 400).

## Privacidade

Local e privado por construção: o servidor escuta só em `127.0.0.1:7980`, sem
rede externa, sem CDN, sem telemetria. Seu mapa de símbolos nunca sai da máquina.

## Licença

MIT © 2026 allyxzs — veja [LICENSE](LICENSE).
