import json
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest import mock

from materie_prime import MateriaPrima
from ricetta import Ingrediente, Portata, Ricetta
from tracciabilita import (
    Lotto,
    RegistroLotti,
    carica_lotti,
    genera_numero_lotto,
    genera_scadenza,
    nome_file_lotto,
    salva_lotto,
)


def make_lotto(
    numero="L1",
    scadenza=date(2026, 12, 10),
    ricetta="Carbonara",
    data_creazione=datetime(2026, 12, 5, 10, 0, 0),
    data_consumo=None,
    materie_prime=None,
):
    return Lotto(
        numero,
        scadenza,
        ricetta,
        data_creazione=data_creazione,
        data_consumo=data_consumo,
        materie_prime=materie_prime,
    )


def make_ricetta():
    return Ricetta(
        "Pasta",
        Portata.PRIMO,
        2,
        {"Farina": Ingrediente(100, "g"), "Acqua": Ingrediente(50, "ml")},
        ["Cuoci"],
    )


def make_materia(codice, ingrediente, scadenza=None, ricezione=None):
    ricezione = ricezione or (date.today() - timedelta(days=1))
    scadenza = scadenza or (date.today() + timedelta(days=30))
    return MateriaPrima(codice, ingrediente, "Fornitore", "L1", ricezione, scadenza)


def materie_valide():
    return {
        "Farina": make_materia("MP-farina-1", "Farina"),
        "Acqua": make_materia("MP-acqua-1", "Acqua"),
    }


class TestLotto(unittest.TestCase):
    def test_valori_predefiniti(self):
        prima = datetime.now()
        lotto = Lotto("N1", date(2026, 12, 8), "Carbonara")
        dopo = datetime.now()

        self.assertTrue(prima <= lotto.data_creazione <= dopo)
        self.assertIsNone(lotto.data_consumo)
        self.assertFalse(lotto.consumato)
        self.assertEqual(lotto.materie_prime, {})

    def test_materie_prime_vengono_copiate(self):
        origine = {"farina": "MP-1"}
        lotto = make_lotto(materie_prime=origine)
        origine["farina"] = "cambiato"
        self.assertEqual(lotto.materie_prime, {"farina": "MP-1"})

    def test_consumato(self):
        lotto = make_lotto(data_consumo=datetime(2026, 12, 6, 8, 0, 0))
        self.assertTrue(lotto.consumato)

    def test_da_dict_completo(self):
        dati = {
            "numero": "N1",
            "ricetta": "Carbonara",
            "data_creazione": "2026-12-05T10:00:00",
            "scadenza": "2026-12-08",
            "data_consumo": "2026-12-06T12:30:00",
            "materie_prime": {"uova": "MP-uova-1"},
        }
        lotto = Lotto.da_dict(dati)
        self.assertEqual(lotto.numero, "N1")
        self.assertEqual(lotto.scadenza, date(2026, 12, 8))
        self.assertEqual(lotto.data_creazione, datetime(2026, 12, 5, 10, 0, 0))
        self.assertEqual(lotto.data_consumo, datetime(2026, 12, 6, 12, 30, 0))
        self.assertEqual(lotto.materie_prime, {"uova": "MP-uova-1"})

    def test_da_dict_compatibile_senza_nuovi_campi(self):
        dati = {
            "numero": "N1",
            "ricetta": "Carbonara",
            "data_creazione": "2026-12-05T10:00:00",
            "scadenza": "2026-12-08",
        }
        lotto = Lotto.da_dict(dati)
        self.assertIsNone(lotto.data_consumo)
        self.assertEqual(lotto.materie_prime, {})

    def test_da_dict_non_valido(self):
        base = {
            "numero": "N1",
            "ricetta": "Carbonara",
            "data_creazione": "2026-12-05T10:00:00",
            "scadenza": "2026-12-08",
        }
        casi = [
            None,
            [],
            {},
            {k: v for k, v in base.items() if k != "numero"},
            {**base, "data_creazione": "non-una-data"},
            {**base, "scadenza": "non-una-data"},
            {**base, "scadenza": "2026-12-04"},
            {**base, "data_consumo": "non-una-data"},
            {**base, "data_consumo": "2026-12-05T09:59:00"},
            {**base, "materie_prime": []},
            {**base, "materie_prime": {"a": 1}},
            {**base, "materie_prime": {1: "MP-1"}},
        ]
        for dati in casi:
            with self.subTest(dati=dati):
                with self.assertRaises(ValueError):
                    Lotto.da_dict(dati)

    def test_a_dict(self):
        lotto = make_lotto(
            data_creazione=datetime(2026, 12, 5, 10, 0, 0, 123456),
            data_consumo=datetime(2026, 12, 6, 8, 0, 0, 999999),
            materie_prime={"farina": "MP-1"},
        )
        dati = lotto.a_dict()
        self.assertEqual(dati["data_creazione"], "2026-12-05T10:00:00")
        self.assertEqual(dati["data_consumo"], "2026-12-06T08:00:00")
        self.assertEqual(dati["scadenza"], "2026-12-10")
        self.assertEqual(dati["materie_prime"], {"farina": "MP-1"})

    def test_a_dict_senza_consumo(self):
        self.assertIsNone(make_lotto().a_dict()["data_consumo"])

    def test_a_dict_roundtrip(self):
        dati = make_lotto(materie_prime={"farina": "MP-1"}).a_dict()
        self.assertEqual(Lotto.da_dict(dati).a_dict(), dati)


class TestRegistroLotti(unittest.TestCase):
    def test_aggiungi_duplicato(self):
        registro = RegistroLotti()
        registro.aggiungi(make_lotto("N1"))
        with self.assertRaises(ValueError):
            registro.aggiungi(make_lotto("N1"))

    def test_registra_lotto(self):
        with tempfile.TemporaryDirectory() as tmp:
            registro = RegistroLotti()
            ricetta = make_ricetta()
            materie = materie_valide()
            adesso = datetime(2026, 12, 6, 10, 30, 45, 999999)

            lotto = registro.registra_lotto(
                ricetta, 3, materie, cartella=tmp, adesso=adesso
            )

            self.assertEqual(lotto.numero, "Pasta06122026103045")
            self.assertEqual(lotto.ricetta, "Pasta")
            self.assertEqual(lotto.data_creazione, datetime(2026, 12, 6, 10, 30, 45))
            self.assertEqual(lotto.scadenza, date(2026, 12, 9))
            self.assertIsNone(lotto.data_consumo)
            self.assertEqual(lotto.materie_prime, {"Farina": "MP-farina-1", "Acqua": "MP-acqua-1"})
            self.assertEqual(registro.registro, [lotto])

            file = Path(tmp) / "pasta06122026103045.json"
            self.assertTrue(file.exists())
            self.assertEqual(json.loads(file.read_text("utf-8")), lotto.a_dict())

    def test_registra_lotto_materie_mancanti(self):
        with tempfile.TemporaryDirectory() as tmp:
            registro = RegistroLotti()
            materie = {"Farina": make_materia("MP-farina-1", "Farina")}
            with self.assertRaises(ValueError) as ctx:
                registro.registra_lotto(make_ricetta(), 3, materie, cartella=tmp)
            self.assertIn("materie prime mancanti", str(ctx.exception))
            self.assertIn("Acqua", str(ctx.exception))
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_registra_lotto_ingrediente_non_previsto(self):
        with tempfile.TemporaryDirectory() as tmp:
            registro = RegistroLotti()
            materie = materie_valide()
            materie["Zucchero"] = make_materia("MP-zucchero-1", "Zucchero")
            with self.assertRaises(ValueError) as ctx:
                registro.registra_lotto(make_ricetta(), 3, materie, cartella=tmp)
            self.assertIn("non previsto dalla ricetta", str(ctx.exception))

    def test_registra_lotto_materia_non_corrispondente(self):
        with tempfile.TemporaryDirectory() as tmp:
            registro = RegistroLotti()
            materie = materie_valide()
            materie["Farina"] = make_materia("MP-zucchero-1", "Zucchero")
            with self.assertRaises(ValueError) as ctx:
                registro.registra_lotto(make_ricetta(), 3, materie, cartella=tmp)
            self.assertIn("non 'Farina'", str(ctx.exception))

    def test_registra_lotto_materia_scaduta(self):
        with tempfile.TemporaryDirectory() as tmp:
            registro = RegistroLotti()
            materie = materie_valide()
            ieri = date.today() - timedelta(days=1)
            materie["Farina"] = make_materia(
                "MP-farina-1", "Farina", ricezione=ieri, scadenza=ieri
            )
            with self.assertRaises(ValueError) as ctx:
                registro.registra_lotto(make_ricetta(), 3, materie, cartella=tmp)
            self.assertIn("materia prima scaduta", str(ctx.exception))

    def test_registra_lotto_usa_data_adesso_per_scadenza_materie(self):
        with tempfile.TemporaryDirectory() as tmp:
            registro = RegistroLotti()
            materie = materie_valide()
            materie["Farina"] = make_materia(
                "MP-farina-1",
                "Farina",
                ricezione=date(2026, 12, 1),
                scadenza=date(2026, 12, 10),
            )
            adesso = datetime(2026, 12, 6, 10, 30, 45)
            lotto = registro.registra_lotto(
                make_ricetta(), 3, materie, cartella=tmp, adesso=adesso
            )
            self.assertEqual(lotto.data_creazione, adesso)

    def test_registra_lotto_giorni_negativi(self):
        with tempfile.TemporaryDirectory() as tmp:
            registro = RegistroLotti()
            with self.assertRaises(ValueError):
                registro.registra_lotto(
                    make_ricetta(), -1, materie_valide(), cartella=tmp
                )
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_registra_lotto_numero_duplicato(self):
        with tempfile.TemporaryDirectory() as tmp:
            registro = RegistroLotti()
            ricetta = make_ricetta()
            materie = materie_valide()
            adesso = datetime(2026, 12, 6, 10, 30, 45)
            registro.registra_lotto(ricetta, 3, materie, cartella=tmp, adesso=adesso)

            with self.assertRaises(ValueError) as ctx:
                registro.registra_lotto(ricetta, 3, materie, cartella=tmp, adesso=adesso)
            self.assertIn("duplicato", str(ctx.exception))
            self.assertEqual(len(registro.registro), 1)
            self.assertEqual(len(list(Path(tmp).iterdir())), 1)

    def test_consuma(self):
        with tempfile.TemporaryDirectory() as tmp:
            registro = RegistroLotti()
            lotto = make_lotto(
                "N1",
                scadenza=date(2026, 12, 10),
                data_creazione=datetime(2026, 12, 5, 10, 0, 0),
            )
            salva_lotto(lotto, tmp)
            registro.aggiungi(lotto)

            consumato = registro.consuma(
                "N1", cartella=tmp, quando=datetime(2026, 12, 6, 12, 0, 0, 999999)
            )

            self.assertIs(consumato, lotto)
            self.assertEqual(lotto.data_consumo, datetime(2026, 12, 6, 12, 0, 0))
            self.assertTrue(lotto.consumato)
            ricaricato = carica_lotti(tmp).registro[0]
            self.assertEqual(ricaricato.data_consumo, datetime(2026, 12, 6, 12, 0, 0))

    def test_consuma_lotto_inesistente(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                RegistroLotti().consuma("N1", cartella=tmp)

    def test_consuma_lotto_gia_consumato(self):
        with tempfile.TemporaryDirectory() as tmp:
            registro = RegistroLotti()
            lotto = make_lotto(
                "N1",
                data_creazione=datetime(2026, 12, 5, 10, 0, 0),
                data_consumo=datetime(2026, 12, 6, 8, 0, 0),
            )
            salva_lotto(lotto, tmp)
            registro.aggiungi(lotto)
            with self.assertRaises(ValueError) as ctx:
                registro.consuma("N1", cartella=tmp)
            self.assertIn("già consumato", str(ctx.exception))

    def test_consuma_prima_della_creazione(self):
        with tempfile.TemporaryDirectory() as tmp:
            registro = RegistroLotti()
            lotto = make_lotto(
                "N1", data_creazione=datetime(2026, 12, 5, 10, 0, 0)
            )
            salva_lotto(lotto, tmp)
            registro.aggiungi(lotto)
            with self.assertRaises(ValueError):
                registro.consuma(
                    "N1", cartella=tmp, quando=datetime(2026, 12, 5, 9, 59, 0)
                )
            self.assertIsNone(lotto.data_consumo)

    def test_consuma_file_mancante(self):
        with tempfile.TemporaryDirectory() as tmp:
            registro = RegistroLotti()
            lotto = make_lotto("N1")
            registro.aggiungi(lotto)
            with self.assertRaises(FileNotFoundError):
                registro.consuma(
                    "N1", cartella=tmp, quando=datetime(2026, 12, 6, 12, 0, 0)
                )

    def test_consuma_ripristina_stato_se_salvataggio_fallisce(self):
        with tempfile.TemporaryDirectory() as tmp:
            registro = RegistroLotti()
            lotto = make_lotto("N1")
            percorso = salva_lotto(lotto, tmp)
            registro.aggiungi(lotto)

            with mock.patch("tracciabilita.salva_lotto", side_effect=OSError("boom")):
                with self.assertRaises(OSError):
                    registro.consuma(
                        "N1", cartella=tmp, quando=datetime(2026, 12, 6, 12, 0, 0)
                    )

            self.assertIsNone(lotto.data_consumo)
            dati = json.loads(percorso.read_text("utf-8"))
            self.assertIsNone(dati["data_consumo"])


class TestRicercheLotti(unittest.TestCase):
    @staticmethod
    def registro_con(*lotti):
        registro = RegistroLotti()
        for lotto in lotti:
            registro.aggiungi(lotto)
        return registro

    def test_disponibili_esclude_consumati_e_ordina_per_scadenza(self):
        l1 = make_lotto("L1", scadenza=date(2026, 12, 9))
        l2 = make_lotto("L2", scadenza=date(2026, 12, 7))
        l3 = make_lotto(
            "L3",
            scadenza=date(2026, 12, 8),
            data_creazione=datetime(2026, 12, 1, 8, 0, 0),
            data_consumo=datetime(2026, 12, 2, 8, 0, 0),
        )
        registro = self.registro_con(l1, l2, l3)
        self.assertEqual([x.numero for x in registro.disponibili()], ["L2", "L1"])

    def test_consumati_ordinati_per_consumo_decrescente(self):
        l1 = make_lotto(
            "L1",
            data_creazione=datetime(2026, 12, 1, 8, 0, 0),
            data_consumo=datetime(2026, 12, 2, 8, 0, 0),
        )
        l2 = make_lotto(
            "L2",
            data_creazione=datetime(2026, 12, 1, 8, 0, 0),
            data_consumo=datetime(2026, 12, 5, 8, 0, 0),
        )
        l3 = make_lotto("L3")
        registro = self.registro_con(l1, l2, l3)
        self.assertEqual([x.numero for x in registro.consumati()], ["L2", "L1"])

    def test_per_scadenza(self):
        l1 = make_lotto("L1", scadenza=date(2026, 12, 9))
        l2 = make_lotto(
            "L2",
            scadenza=date(2026, 12, 7),
            data_creazione=datetime(2026, 12, 1, 8, 0, 0),
            data_consumo=datetime(2026, 12, 2, 8, 0, 0),
        )
        l3 = make_lotto("L3", scadenza=date(2026, 12, 8))
        registro = self.registro_con(l1, l2, l3)
        self.assertEqual([x.numero for x in registro.per_scadenza()], ["L2", "L3", "L1"])
        self.assertEqual(
            [x.numero for x in registro.per_scadenza(includi_consumati=False)],
            ["L3", "L1"],
        )

    def test_lotti_di_cerca_parziale_senza_maiuscole(self):
        l1 = make_lotto("L1", ricetta="Carbonara", data_creazione=datetime(2026, 12, 1, 8))
        l2 = make_lotto(
            "L2",
            ricetta="Pasta alla Carbonara",
            data_creazione=datetime(2026, 12, 2, 8),
        )
        l3 = make_lotto(
            "L3",
            ricetta="Carbonara",
            data_creazione=datetime(2026, 12, 3, 8),
            data_consumo=datetime(2026, 12, 4, 8),
        )
        l4 = make_lotto("L4", ricetta="Gricia", data_creazione=datetime(2026, 12, 4, 8))
        registro = self.registro_con(l1, l2, l3, l4)

        self.assertEqual(
            [x.numero for x in registro.lotti_di("  CARBONARA  ")],
            ["L3", "L2", "L1"],
        )
        self.assertEqual(
            [x.numero for x in registro.lotti_di("carbonara", includi_consumati=False)],
            ["L2", "L1"],
        )

    def test_scaduti(self):
        oggi = date(2026, 12, 6)
        l1 = make_lotto("L1", scadenza=date(2026, 12, 5))
        l2 = make_lotto("L2", scadenza=date(2026, 12, 6))
        l3 = make_lotto(
            "L3",
            scadenza=date(2026, 12, 4),
            data_creazione=datetime(2026, 12, 1, 8),
            data_consumo=datetime(2026, 12, 2, 8),
        )
        l4 = make_lotto("L4", scadenza=date(2026, 12, 3))
        registro = self.registro_con(l1, l2, l3, l4)

        self.assertEqual([x.numero for x in registro.scaduti(oggi)], ["L4", "L1"])

    def test_in_scadenza_estremi_inclusi(self):
        oggi = date(2026, 12, 6)
        l1 = make_lotto("L1", scadenza=date(2026, 12, 6))
        l2 = make_lotto("L2", scadenza=date(2026, 12, 8))
        l3 = make_lotto("L3", scadenza=date(2026, 12, 9))
        l4 = make_lotto("L4", scadenza=date(2026, 12, 5))
        l5 = make_lotto(
            "L5",
            scadenza=date(2026, 12, 7),
            data_creazione=datetime(2026, 12, 1, 8),
            data_consumo=datetime(2026, 12, 2, 8),
        )
        registro = self.registro_con(l1, l2, l3, l4, l5)

        self.assertEqual(
            [x.numero for x in registro.in_scadenza(2, oggi)], ["L1", "L2"]
        )

    def test_lotti_con_materia(self):
        l1 = make_lotto(
            "L1",
            data_creazione=datetime(2026, 12, 1, 8),
            materie_prime={"farina": "MP-1"},
        )
        l2 = make_lotto(
            "L2",
            data_creazione=datetime(2026, 12, 3, 8),
            materie_prime={"farina": "MP-2"},
        )
        l3 = make_lotto(
            "L3",
            data_creazione=datetime(2026, 12, 2, 8),
            materie_prime={"farina": "MP-1", "acqua": "MP-3"},
        )
        registro = self.registro_con(l1, l2, l3)
        self.assertEqual(
            [x.numero for x in registro.lotti_con_materia("MP-1")], ["L3", "L1"]
        )
        self.assertEqual(registro.lotti_con_materia("MP-assente"), [])


class TestGenerazione(unittest.TestCase):
    def test_genera_numero_lotto(self):
        adesso = datetime(2026, 12, 5, 14, 30, 12)
        self.assertEqual(
            genera_numero_lotto(make_ricetta(), adesso), "Pasta05122026143012"
        )
        ricetta = Ricetta("Carbonara", Portata.PRIMO, 4, {}, [])
        self.assertEqual(
            genera_numero_lotto(ricetta, adesso), "Carbonara05122026143012"
        )

    def test_genera_scadenza(self):
        adesso = datetime(2026, 12, 31, 23, 59, 0)
        self.assertEqual(genera_scadenza(1, adesso), date(2027, 1, 1))
        self.assertEqual(genera_scadenza(0, adesso), date(2026, 12, 31))


class TestFileLotti(unittest.TestCase):
    def test_nome_file_lotto(self):
        self.assertEqual(
            nome_file_lotto(make_lotto("Carbonara05122026194746")),
            "carbonara05122026194746.json",
        )

    def test_salva_lotto(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp) / "nuova"
            lotto = make_lotto("N1")
            percorso = salva_lotto(lotto, cartella)

            self.assertEqual(percorso, cartella / "n1.json")
            self.assertTrue(percorso.exists())
            self.assertEqual(json.loads(percorso.read_text("utf-8")), lotto.a_dict())
            self.assertEqual(list(cartella.iterdir()), [percorso])

    def test_salva_lotto_rifiuta_esistente(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            salva_lotto(make_lotto("N1"), cartella)
            with self.assertRaises(FileExistsError):
                salva_lotto(make_lotto("N1", ricetta="Altra"), cartella)

    def test_salva_lotto_sovrascrive(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            salva_lotto(make_lotto("N1"), cartella)
            aggiornato = make_lotto(
                "N1", data_consumo=datetime(2026, 12, 6, 8, 0, 0)
            )
            salva_lotto(aggiornato, cartella, sovrascrivi=True)
            dati = json.loads((cartella / "n1.json").read_text("utf-8"))
            self.assertEqual(dati["data_consumo"], "2026-12-06T08:00:00")

    def test_carica_lotti_ordina_per_creazione(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            tardi = make_lotto(
                "N2", data_creazione=datetime(2026, 12, 5, 10, 0, 0)
            )
            presto = make_lotto(
                "N1", data_creazione=datetime(2026, 12, 1, 10, 0, 0)
            )
            salva_lotto(tardi, cartella)
            salva_lotto(presto, cartella)

            registro = carica_lotti(cartella)
            self.assertEqual([x.numero for x in registro.registro], ["N1", "N2"])

    def test_carica_lotti_ignora_file_non_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            (cartella / "note.txt").write_text("ciao", encoding="utf-8")
            self.assertEqual(carica_lotti(cartella).registro, [])

    def test_carica_lotti_cartella_mancante(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                carica_lotti(Path(tmp) / "inesistente")

    def test_carica_lotti_json_malformato_indica_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            (cartella / "rotto.json").write_text("{", encoding="utf-8")
            with self.assertRaises(ValueError) as ctx:
                carica_lotti(cartella)
            self.assertIn("rotto.json", str(ctx.exception))

    def test_carica_lotti_dato_non_valido_indica_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            (cartella / "brutto.json").write_text(
                json.dumps({"numero": "N1"}), encoding="utf-8"
            )
            with self.assertRaises(ValueError) as ctx:
                carica_lotti(cartella)
            self.assertIn("brutto.json", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
