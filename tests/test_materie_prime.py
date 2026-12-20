import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from materie_prime import (
    MateriaPrima,
    RegistroMaterie,
    carica_materie,
    genera_codice,
    nome_file_materia,
    salva_materia,
)


def make_materia(
    codice="MP-farina-06122026-1",
    ingrediente="Farina",
    fornitore="Mulino",
    lotto_fornitore="L1",
    ricezione=date(2026, 12, 1),
    scadenza=date(2026, 12, 31),
):
    return MateriaPrima(
        codice, ingrediente, fornitore, lotto_fornitore, ricezione, scadenza
    )


class TestMateriaPrima(unittest.TestCase):
    def test_campi_ripuliti(self):
        materia = make_materia(
            codice="  MP-1  ",
            ingrediente="  Farina ",
            fornitore=" Mulino ",
            lotto_fornitore=" L1 ",
        )
        self.assertEqual(materia.codice, "MP-1")
        self.assertEqual(materia.ingrediente, "Farina")
        self.assertEqual(materia.fornitore, "Mulino")
        self.assertEqual(materia.lotto_fornitore, "L1")

    def test_campi_obbligatori_non_vuoti(self):
        for campo in ("codice", "ingrediente", "fornitore", "lotto_fornitore"):
            for valore in ("", "   "):
                with self.subTest(campo=campo, valore=valore):
                    kwargs = {campo: valore}
                    with self.assertRaises(ValueError):
                        make_materia(**kwargs)

    def test_scadenza_prima_della_ricezione_rifiutata(self):
        with self.assertRaises(ValueError):
            make_materia(ricezione=date(2026, 12, 10), scadenza=date(2026, 12, 9))

    def test_scadenza_uguale_alla_ricezione_accettata(self):
        materia = make_materia(ricezione=date(2026, 12, 10), scadenza=date(2026, 12, 10))
        self.assertEqual(materia.scadenza, date(2026, 12, 10))

    def test_scaduta(self):
        materia = make_materia(scadenza=date(2026, 12, 6))
        self.assertFalse(materia.scaduta(date(2026, 12, 6)))
        self.assertTrue(materia.scaduta(date(2026, 12, 7)))

    def test_scaduta_usa_oggi_per_default(self):
        scaduta = make_materia(
            ricezione=date.today() - timedelta(days=10),
            scadenza=date.today() - timedelta(days=1),
        )
        valida = make_materia(
            ricezione=date.today(),
            scadenza=date.today() + timedelta(days=1),
        )
        self.assertTrue(scaduta.scaduta())
        self.assertFalse(valida.scaduta())

    def test_da_dict(self):
        dati = {
            "codice": "MP-1",
            "ingrediente": "Farina",
            "fornitore": "Mulino",
            "lotto_fornitore": "L1",
            "data_ricezione": "2026-12-01",
            "scadenza": "2026-12-31",
        }
        materia = MateriaPrima.da_dict(dati)
        self.assertEqual(materia.codice, "MP-1")
        self.assertEqual(materia.data_ricezione, date(2026, 12, 1))
        self.assertEqual(materia.scadenza, date(2026, 12, 31))

    def test_da_dict_non_valido(self):
        base = {
            "codice": "MP-1",
            "ingrediente": "Farina",
            "fornitore": "Mulino",
            "lotto_fornitore": "L1",
            "data_ricezione": "2026-12-01",
            "scadenza": "2026-12-31",
        }
        casi = [
            None,
            {},
            {k: v for k, v in base.items() if k != "codice"},
            {**base, "data_ricezione": "non-una-data"},
            {**base, "scadenza": "non-una-data"},
            {**base, "scadenza": "2026-11-30"},
        ]
        for dati in casi:
            with self.subTest(dati=dati):
                with self.assertRaises(ValueError):
                    MateriaPrima.da_dict(dati)

    def test_a_dict_roundtrip(self):
        materia = make_materia()
        dati = materia.a_dict()
        self.assertEqual(dati["data_ricezione"], "2026-12-01")
        self.assertEqual(dati["scadenza"], "2026-12-31")
        self.assertEqual(MateriaPrima.da_dict(dati).a_dict(), dati)


class TestGeneraCodice(unittest.TestCase):
    def test_base(self):
        self.assertEqual(
            genera_codice("Farina", date(2026, 12, 6), set()),
            "MP-farina-06122026-1",
        )

    def test_incrementa_se_esiste(self):
        esistenti = {"MP-farina-06122026-1", "MP-farina-06122026-2"}
        self.assertEqual(
            genera_codice("Farina", date(2026, 12, 6), esistenti),
            "MP-farina-06122026-3",
        )

    def test_slug_ingrediente(self):
        self.assertEqual(
            genera_codice("  Olio d'Oliva  ", date(2026, 1, 2), set()),
            "MP-olio-d-oliva-02012026-1",
        )

    def test_ingrediente_vuoto(self):
        self.assertEqual(
            genera_codice("", date(2026, 12, 6), set()),
            "MP-ingrediente-06122026-1",
        )


class TestRegistroMaterie(unittest.TestCase):
    def test_aggiungi_codice_duplicato(self):
        registro = RegistroMaterie()
        registro.aggiungi(make_materia())
        with self.assertRaises(ValueError):
            registro.aggiungi(make_materia())

    def test_registra_salva_e_incrementa_codice(self):
        with tempfile.TemporaryDirectory() as tmp:
            registro = RegistroMaterie()
            prima = registro.registra(
                "Farina", "Mulino", "L1", date(2026, 12, 6), date(2026, 12, 31), tmp
            )
            seconda = registro.registra(
                "Farina", "Mulino", "L2", date(2026, 12, 6), date(2027, 1, 15), tmp
            )

            self.assertEqual(prima.codice, "MP-farina-06122026-1")
            self.assertEqual(seconda.codice, "MP-farina-06122026-2")
            self.assertTrue((Path(tmp) / "mp-farina-06122026-1.json").exists())
            self.assertTrue((Path(tmp) / "mp-farina-06122026-2.json").exists())
            self.assertIs(registro.trova(prima.codice), prima)
            self.assertIs(registro.trova(seconda.codice), seconda)
            self.assertIsNone(registro.trova("MP-assente"))

    def test_disponibili_per_filtra_normalizza_e_ordina(self):
        registro = RegistroMaterie()
        tardi = make_materia("MP-1", "Farina", scadenza=date(2026, 12, 10))
        presto = make_materia("MP-2", "FARINA", scadenza=date(2026, 12, 8))
        oggi = make_materia("MP-3", "  farina ", scadenza=date(2026, 12, 6))
        scaduta = make_materia(
            "MP-4", "Farina", ricezione=date(2026, 11, 1), scadenza=date(2026, 12, 5)
        )
        altro = make_materia("MP-5", "Zucchero", scadenza=date(2026, 12, 7))
        for materia in (tardi, presto, oggi, scaduta, altro):
            registro.aggiungi(materia)

        trovate = registro.disponibili_per("  FARINA  ", oggi=date(2026, 12, 6))
        self.assertEqual([m.codice for m in trovate], ["MP-3", "MP-2", "MP-1"])

    def test_per_lotto_fornitore_normalizza_e_ordina(self):
        registro = RegistroMaterie()
        a = make_materia(
            "MP-1", "Farina", lotto_fornitore="L1", ricezione=date(2026, 12, 1)
        )
        b = make_materia(
            "MP-2", "Zucchero", lotto_fornitore=" l1 ", ricezione=date(2026, 12, 3)
        )
        c = make_materia(
            "MP-3", "Farina", lotto_fornitore="L2", ricezione=date(2026, 12, 2)
        )
        for materia in (a, b, c):
            registro.aggiungi(materia)

        trovate = registro.per_lotto_fornitore("L1")
        self.assertEqual([m.codice for m in trovate], ["MP-2", "MP-1"])

    def test_tutte_ordina_per_ricezione_decrescente(self):
        registro = RegistroMaterie()
        a = make_materia("MP-1", "Farina", ricezione=date(2026, 12, 1))
        b = make_materia("MP-2", "Zucchero", ricezione=date(2026, 12, 3))
        c = make_materia("MP-3", "Sale", ricezione=date(2026, 12, 2))
        for materia in (a, b, c):
            registro.aggiungi(materia)
        self.assertEqual([m.codice for m in registro.tutte()], ["MP-2", "MP-3", "MP-1"])


class TestFileMateriePrime(unittest.TestCase):
    def test_nome_file_materia(self):
        self.assertEqual(
            nome_file_materia(make_materia("MP-Farina-06122026-1")),
            "mp-farina-06122026-1.json",
        )

    def test_salva_materia(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp) / "nuova"
            materia = make_materia()
            percorso = salva_materia(materia, cartella)

            self.assertEqual(percorso, cartella / "mp-farina-06122026-1.json")
            self.assertTrue(percorso.exists())
            self.assertEqual(
                json.loads(percorso.read_text("utf-8")), materia.a_dict()
            )
            self.assertEqual(list(cartella.iterdir()), [percorso])

    def test_salva_materia_rifiuta_esistente(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            salva_materia(make_materia(fornitore="Primo"), cartella)
            with self.assertRaises(FileExistsError):
                salva_materia(make_materia(fornitore="Secondo"), cartella)

    def test_salva_materia_sovrascrive(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            salva_materia(make_materia(fornitore="Primo"), cartella)
            seconda = make_materia(fornitore="Secondo")
            salva_materia(seconda, cartella, sovrascrivi=True)
            dati = json.loads(
                (cartella / "mp-farina-06122026-1.json").read_text("utf-8")
            )
            self.assertEqual(dati["fornitore"], "Secondo")

    def test_carica_materie(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            farina = make_materia()
            acqua = make_materia(
                codice="MP-acqua-06122026-1",
                ingrediente="Acqua",
                lotto_fornitore="L2",
                scadenza=date(2099, 1, 1),
            )
            salva_materia(farina, cartella)
            salva_materia(acqua, cartella)

            registro = carica_materie(cartella)

            self.assertEqual(
                {m.codice for m in registro.materie},
                {"MP-farina-06122026-1", "MP-acqua-06122026-1"},
            )
            self.assertEqual(registro.trova(farina.codice).a_dict(), farina.a_dict())

    def test_carica_materie_ignora_file_non_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            (cartella / "note.txt").write_text("ciao", encoding="utf-8")
            self.assertEqual(carica_materie(cartella).materie, [])

    def test_carica_materie_cartella_mancante(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                carica_materie(Path(tmp) / "inesistente")

    def test_carica_materie_json_malformato_indica_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            (cartella / "rotto.json").write_text("{", encoding="utf-8")
            with self.assertRaises(ValueError) as ctx:
                carica_materie(cartella)
            self.assertIn("rotto.json", str(ctx.exception))

    def test_carica_materie_dato_non_valido_indica_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            (cartella / "brutta.json").write_text(
                json.dumps({"codice": "MP-1"}), encoding="utf-8"
            )
            with self.assertRaises(ValueError) as ctx:
                carica_materie(cartella)
            self.assertIn("brutta.json", str(ctx.exception))

    def test_carica_materie_codice_duplicato_indica_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            json_materia = json.dumps(make_materia().a_dict())
            (cartella / "a.json").write_text(json_materia, encoding="utf-8")
            (cartella / "b.json").write_text(json_materia, encoding="utf-8")
            with self.assertRaises(ValueError) as ctx:
                carica_materie(cartella)
            self.assertIn("b.json", str(ctx.exception))
            self.assertIn("duplicato", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
