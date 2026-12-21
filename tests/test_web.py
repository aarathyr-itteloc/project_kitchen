import http.client
import socket
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import urlencode, urlparse

import web


class WebTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        base = Path(self._tmp.name)
        self.dati = web.DatiWeb(
            base / "ricette", base / "tracciabilita", base / "materie_prime"
        )
        self.server = web.crea_server("127.0.0.1", 0, self.dati)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self._ferma_server)
        self.host, self.porta = self.server.server_address[:2]

    def _ferma_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def richiesta(self, metodo, percorso, dati=None, headers=None):
        if dati is not None and not isinstance(dati, (str, bytes)):
            if isinstance(dati, list):
                corpo = urlencode(dati)
            else:
                corpo = urlencode(dati, doseq=True)
        else:
            corpo = dati
        intestazioni = dict(headers or {})
        if corpo is not None:
            intestazioni.setdefault("Content-Type", "application/x-www-form-urlencoded")
        conn = http.client.HTTPConnection(self.host, self.porta, timeout=5)
        try:
            conn.request(metodo, percorso, body=corpo, headers=intestazioni)
            risposta = conn.getresponse()
            testo = risposta.read().decode("utf-8")
            return risposta.status, dict(risposta.getheaders()), testo
        finally:
            conn.close()

    def get(self, percorso):
        return self.richiesta("GET", percorso)

    def post(self, percorso, dati):
        return self.richiesta("POST", percorso, dati)


class TestPagineWeb(unittest.TestCase):
    def test_parse_nuova_ricetta(self):
        ricetta, errori, _ = web.parse_nuova_ricetta(
            {
                "titolo": ["Pasta"],
                "tipo": ["primo"],
                "persone": ["2"],
                "nome_ingrediente": ["spaghetti", "guanciale"],
                "quantita_ingrediente": ["200", "100,5"],
                "unita_ingrediente": ["g", "g"],
                "procedimento": ["Cuoci\n\nCondisci"],
            }
        )
        self.assertEqual(errori, [])
        self.assertEqual(ricetta.titolo, "Pasta")
        self.assertEqual(ricetta.ingredienti["guanciale"].quantita, 100.5)
        self.assertEqual(ricetta.procedimento, ["Cuoci", "Condisci"])

    def test_parse_nuova_ricetta_errori(self):
        ricetta, errori, _ = web.parse_nuova_ricetta(
            {
                "titolo": [""],
                "tipo": ["primo"],
                "persone": ["0"],
                "nome_ingrediente": ["spaghetti"],
                "quantita_ingrediente": ["-1"],
                "unita_ingrediente": ["g"],
                "procedimento": [""],
            }
        )
        self.assertIsNone(ricetta)
        self.assertTrue(errori)

    def test_parse_nuova_ricetta_ingrediente_duplicato_senza_maiuscole(self):
        ricetta, errori, _ = web.parse_nuova_ricetta(
            {
                "titolo": ["Pasta"],
                "tipo": ["primo"],
                "persone": ["2"],
                "nome_ingrediente": ["Farina", " farina "],
                "quantita_ingrediente": ["200", "100"],
                "unita_ingrediente": ["g", "g"],
                "procedimento": ["Cuoci"],
            }
        )
        self.assertIsNone(ricetta)
        self.assertTrue(any("duplicato" in e.lower() for e in errori))

    def test_parse_nuova_materia(self):
        dati, errori, _ = web.parse_nuova_materia(
            {
                "ingrediente": ["Farina"],
                "fornitore": ["Mulino"],
                "lotto_fornitore": ["L1"],
                "data_ricezione": ["2026-12-01"],
                "scadenza": ["2027-01-01"],
            }
        )
        self.assertEqual(errori, [])
        self.assertEqual(dati["ingrediente"], "Farina")
        self.assertEqual(dati["scadenza"].isoformat(), "2027-01-01")

    def test_valori_escapati_nelle_pagine(self):
        self.assertIn("&lt;script&gt;", web.esc("<script>"))
        html_ricetta = web.pagina_nuova_ricetta(
            {
                "titolo": "<script>alert(1)</script>",
                "tipo": "primo",
                "persone": "4",
                "ingredienti": [("x", "1", "g")],
                "procedimento": "passo",
            }
        )
        self.assertNotIn("<script>alert(1)</script>", html_ricetta)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html_ricetta)


class TestServerWeb(WebTestCase):
    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(web.Gestore, "log_message", lambda *a, **k: None)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_dashboard_e_pagine_base(self):
        for percorso in (
            "/",
            "/ricette",
            "/ricette/nuova",
            "/lotti",
            "/lotto/nuovo",
            "/materie",
            "/materie/nuova",
            "/rintraccia",
        ):
            with self.subTest(percorso=percorso):
                stato, _, testo = self.get(percorso)
                self.assertEqual(stato, 200, testo)
                self.assertIn("<!DOCTYPE html>", testo)
        stato, _, testo = self.get("/inesistente")
        self.assertEqual(stato, 404)
        self.assertIn("Pagina non trovata", testo)

    def test_foglio_di_stile_esterno(self):
        stato, _, testo = self.get("/")
        self.assertEqual(stato, 200)
        self.assertIn('<link rel="stylesheet" href="/stile.css">', testo)
        self.assertNotIn("<style>", testo)

        stato, intestazioni, css = self.get("/stile.css")
        self.assertEqual(stato, 200)
        self.assertEqual(intestazioni["Content-Type"], "text/css; charset=utf-8")
        self.assertIn(":root", css)

    def test_flusso_ricetta_materia_lotto_e_consumo(self):
        stato, intestazioni, _ = self.post(
            "/ricette/nuova",
            [
                ("titolo", "Pasta"),
                ("tipo", "primo"),
                ("persone", "2"),
                ("nome_ingrediente", "spaghetti"),
                ("quantita_ingrediente", "200"),
                ("unita_ingrediente", "g"),
                ("procedimento", "Cuoci la pasta"),
            ],
        )
        self.assertEqual(stato, 303)
        self.assertIn("/ricetta?", intestazioni["Location"])

        stato, _, testo = self.get("/ricette?q=spaghet")
        self.assertEqual(stato, 200)
        self.assertIn("Pasta", testo)

        stato, intestazioni, _ = self.post(
            "/ricette/nuova",
            [
                ("titolo", "Pasta"),
                ("tipo", "primo"),
                ("persone", "2"),
                ("nome_ingrediente", "spaghetti"),
                ("quantita_ingrediente", "200"),
                ("unita_ingrediente", "g"),
                ("procedimento", "Cuoci"),
            ],
        )
        self.assertEqual(stato, 400)
        self.assertIn("Esiste già", _)

        stato, intestazioni, _ = self.post(
            "/materie/nuova",
            {
                "ingrediente": "Spaghetti",
                "fornitore": "Mulino",
                "lotto_fornitore": "L1",
                "data_ricezione": "2026-12-01",
                "scadenza": "2027-01-01",
            },
        )
        self.assertEqual(stato, 303)
        stato, _, testo = self.get("/materie")
        self.assertIn("MP-spaghetti-01122026-1", testo)

        stato, _, testo = self.post(
            "/lotto/nuovo",
            {"passo": "ricetta", "ricetta": "primo|Pasta", "giorni": "3"},
        )
        self.assertEqual(stato, 200)
        self.assertIn("MP-spaghetti-01122026-1", testo)

        stato, intestazioni, _ = self.post(
            "/lotto/nuovo",
            {
                "passo": "crea",
                "tipo": "primo",
                "titolo": "Pasta",
                "giorni": "3",
                "materia_0": "MP-spaghetti-01122026-1",
            },
        )
        self.assertEqual(stato, 303)
        self.assertIn("/lotto?", intestazioni["Location"])

        risultato = urlparse(intestazioni["Location"])
        stato, _, testo = self.get(f"{risultato.path}?{risultato.query}")
        self.assertEqual(stato, 200)
        self.assertIn("Provenienza", testo)
        self.assertIn("MP-spaghetti-01122026-1", testo)
        numero = self.dati.lotti.registro[0].numero

        stato, intestazioni, _ = self.post("/lotto/consuma", {"numero": numero})
        self.assertEqual(stato, 303)
        self.assertTrue(self.dati.lotti.registro[0].consumato)

        stato, _, testo = self.get("/lotti?filtro=consumati")
        self.assertEqual(stato, 200)
        self.assertIn(numero, testo)

        stato, _, testo = self.get("/rintraccia?codice=L1")
        self.assertEqual(stato, 200)
        self.assertIn(numero, testo)

    def test_nuovo_lotto_senza_materie(self):
        self.post(
            "/ricette/nuova",
            [
                ("titolo", "Pasta"),
                ("tipo", "primo"),
                ("persone", "2"),
                ("nome_ingrediente", "spaghetti"),
                ("quantita_ingrediente", "200"),
                ("unita_ingrediente", "g"),
                ("procedimento", "Cuoci"),
            ],
        )
        stato, _, testo = self.post(
            "/lotto/nuovo",
            {"passo": "ricetta", "ricetta": "primo|Pasta", "giorni": "3"},
        )
        self.assertEqual(stato, 400)
        self.assertIn("Mancano materie prime", testo)

    def test_connessione_inattiva_non_blocca_il_server(self):
        # I browser aprono connessioni speculative senza inviare subito dati.
        inattiva = socket.create_connection((self.host, self.porta), timeout=2)
        self.addCleanup(inattiva.close)
        stato, _, testo = self.get("/")
        self.assertEqual(stato, 200)
        self.assertIn("<!DOCTYPE html>", testo)

    def test_errore_validazione_ricetta(self):
        stato, _, testo = self.post(
            "/ricette/nuova",
            {"titolo": "", "tipo": "primo", "persone": "0", "procedimento": ""},
        )
        self.assertEqual(stato, 400)
        self.assertIn("Controlla i dati", testo)


if __name__ == "__main__":
    unittest.main()
