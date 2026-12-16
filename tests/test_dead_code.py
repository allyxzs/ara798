import json
import os
import sys
import threading
import unittest
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from dead_code_hunter.core import (analisar, dados_demo, grafico_svg,
                                   relatorio_demo, resumo_texto)
from dead_code_hunter.server import criar_servidor


def s(nome, refs=(), exportado=False, linhas=10, arquivo="a.py", linha=1):
    return {"nome": nome, "tipo": "funcao", "arquivo": arquivo,
            "linha": linha, "linhas": linhas, "referencia": list(refs),
            "exportado": exportado}


def classes(rel):
    return {d["nome"]: d["classe"] for d in rel["simbolos"]}


class TestAlcancabilidade(unittest.TestCase):
    def test_bfs_a_partir_das_entradas(self):
        rel = analisar({"entradas": ["main"], "simbolos": [
            s("main", ["a"]), s("a", ["b"]), s("b"), s("c")]})
        self.assertEqual(classes(rel), {"main": "vivo", "a": "vivo",
                                        "b": "vivo", "c": "morto_certo"})

    def test_multiplas_entradas(self):
        rel = analisar({"entradas": ["cli", "worker"], "simbolos": [
            s("cli", ["x"]), s("worker", ["y"]), s("x"), s("y"), s("z")]})
        c = classes(rel)
        self.assertEqual((c["x"], c["y"], c["z"]),
                         ("vivo", "vivo", "morto_certo"))

    def test_morto_certo_confianca_alta_e_motivo(self):
        rel = analisar({"entradas": ["main"], "simbolos": [s("main"), s("orfao")]})
        d = next(d for d in rel["simbolos"] if d["nome"] == "orfao")
        self.assertEqual(d["confianca_remocao"], 95)
        self.assertIn("sem nenhuma referência", d["motivo"])

    def test_so_referenciado_por_mortos(self):
        rel = analisar({"entradas": ["main"], "simbolos": [
            s("main"), s("morto", ["ajudante"]), s("ajudante")]})
        c = classes(rel)
        self.assertEqual(c["morto"], "morto_certo")
        self.assertEqual(c["ajudante"], "so_por_mortos")
        d = next(d for d in rel["simbolos"] if d["nome"] == "ajudante")
        self.assertEqual(d["confianca_remocao"], 85)
        self.assertIn("morto", d["motivo"])

    def test_exportado_sem_uso_interno_vai_para_revisar(self):
        rel = analisar({"entradas": ["main"], "simbolos": [
            s("main"), s("api_publica", ["interno"], exportado=True),
            s("interno")]})
        c = classes(rel)
        self.assertEqual(c["api_publica"], "revisar_exportado")
        self.assertEqual(c["interno"], "revisar_exportado")
        d = next(d for d in rel["simbolos"] if d["nome"] == "api_publica")
        self.assertLess(d["confianca_remocao"], 50)
        self.assertNotIn("api_publica", rel["ordem_remocao"])

    def test_exportado_usado_internamente_e_vivo(self):
        rel = analisar({"entradas": ["main"], "simbolos": [
            s("main", ["api"]), s("api", exportado=True)]})
        self.assertEqual(classes(rel)["api"], "vivo")

    def test_ciclo_entre_mortos(self):
        rel = analisar({"entradas": ["main"], "simbolos": [
            s("main"), s("a", ["b"]), s("b", ["a"]), s("solo", ["solo"])]})
        self.assertIn(["a", "b"], rel["ciclos_mortos"])
        self.assertIn(["solo"], rel["ciclos_mortos"])  # autorreferência
        c = classes(rel)
        self.assertEqual((c["a"], c["b"]), ("so_por_mortos", "so_por_mortos"))

    def test_ciclo_vivo_nao_e_ciclo_morto(self):
        rel = analisar({"entradas": ["main"], "simbolos": [
            s("main", ["a"]), s("a", ["b"]), s("b", ["a"])]})
        self.assertEqual(rel["ciclos_mortos"], [])
        self.assertEqual(rel["ordem_remocao"], [])

    def test_ordem_remocao_folhas_primeiro(self):
        # quem ninguém referencia sai antes de quem ele referencia
        rel = analisar({"entradas": ["main"], "simbolos": [
            s("main"), s("topo", ["meio"]), s("meio", ["fundo"]), s("fundo"),
            s("solto")]})
        ordem = rel["ordem_remocao"]
        self.assertLess(ordem.index("topo"), ordem.index("meio"))
        self.assertLess(ordem.index("meio"), ordem.index("fundo"))
        self.assertEqual(set(ordem), {"topo", "meio", "fundo", "solto"})

    def test_linhas_economizaveis(self):
        rel = analisar({"entradas": ["main"], "simbolos": [
            s("main", linhas=50), s("morto", linhas=30),
            s("api", exportado=True, linhas=20)]})
        r = rel["resumo"]
        self.assertEqual(r["linhas_total"], 100)
        self.assertEqual(r["linhas_economizaveis"], 30)
        self.assertEqual(r["linhas_revisar"], 20)
        self.assertEqual(r["percentual_economizavel"], 30.0)

    def test_referencia_desconhecida_vira_aviso(self):
        rel = analisar({"entradas": ["main", "fantasma"], "simbolos": [
            s("main", ["inexistente"])]})
        self.assertTrue(any("inexistente" in a for a in rel["avisos"]))
        self.assertTrue(any("fantasma" in a for a in rel["avisos"]))

    def test_entrada_invalida(self):
        with self.assertRaises(ValueError):
            analisar({"simbolos": []})
        with self.assertRaises(ValueError):
            analisar({"simbolos": [s("x"), s("x")]})
        with self.assertRaises(ValueError):
            analisar("não é dict")


class TestDemoEGrafico(unittest.TestCase):
    def test_demo_cobre_todas_as_classes(self):
        rel = relatorio_demo()
        r = rel["resumo"]
        self.assertEqual(r["total_simbolos"], 16)
        self.assertEqual((r["vivo"], r["morto_certo"], r["so_por_mortos"],
                          r["revisar_exportado"]), (7, 4, 3, 2))
        self.assertEqual(r["linhas_economizaveis"], 196)
        self.assertEqual(rel["ciclos_mortos"], [["ciclo_a", "ciclo_b"]])

    def test_exemplo_equivale_a_demo(self):
        caminho = os.path.join(os.path.dirname(__file__), "..",
                               "exemplo", "simbolos.json")
        with open(caminho, encoding="utf-8") as f:
            dados = json.load(f)
        self.assertEqual(analisar(dados)["resumo"],
                         relatorio_demo()["resumo"])
        self.assertEqual(dados, dados_demo())

    def test_grafico_deterministico(self):
        self.assertEqual(grafico_svg(), grafico_svg())
        svg = grafico_svg()
        self.assertIn("legado.py", svg)
        self.assertIn("196 linhas", svg)

    def test_resumo_texto(self):
        texto = resumo_texto(relatorio_demo())
        self.assertIn("Ordem segura de poda", texto)
        self.assertIn("reflexão", texto)


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = criar_servidor(porta=0)
        cls.porta = cls.servidor.server_address[1]
        cls.thread = threading.Thread(target=cls.servidor.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()

    def _get(self, caminho):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.porta}{caminho}") as r:
            return r.status, r.read().decode()

    def test_health(self):
        status, corpo = self._get("/api/health")
        dados = json.loads(corpo)
        self.assertEqual(status, 200)
        self.assertTrue(dados["ok"])
        self.assertEqual(dados["agente"], "ara798")
        self.assertEqual(dados["porta"], 7980)

    def test_demo_e_pagina(self):
        _, corpo = self._get("/api/demo")
        self.assertEqual(json.loads(corpo)["resumo"]["total_simbolos"], 16)
        _, pagina = self._get("/")
        self.assertIn("jardim podado", pagina)
        self.assertIn("tesoura de poda", pagina)
        self.assertIn("/api/analisar", pagina)

    def test_post_analisar(self):
        corpo = json.dumps({"entradas": ["main"], "simbolos": [
            s("main"), s("morto")]}).encode()
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}/api/analisar", data=corpo,
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as r:
            rel = json.loads(r.read())
        self.assertEqual(rel["ordem_remocao"], ["morto"])

    def test_post_invalido_400(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}/api/analisar",
            data=b'{"simbolos": []}',
            headers={"Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req)
        self.assertEqual(ctx.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
