import json
import tempfile
import unittest
from pathlib import Path

from ricetta import Ingrediente, Portata, Ricetta
from ricettario import (
    Ricettario,
    carica_ricettario,
    nome_file,
    salva_ricetta,
)


def make_ricetta(
    titolo="Carbonara",
    tipo=Portata.PRIMO,
    persone=4,
    ingredienti=None,
    procedimento=None,
):
    return Ricetta(
        titolo,
        tipo,
        persone,
        ingredienti if ingredienti is not None else {"spaghetti": Ingrediente(400, "g")},
        procedimento if procedimento is not None else ["Cuoci"],
    )


class TestRicettario(unittest.TestCase):
    def test_vuoto_ha_tutte_le_portate(self):
        ricettario = Ricettario()
        self.assertEqual(set(ricettario.ricette), set(Portata))
        for portata in Portata:
            self.assertEqual(ricettario.ricette[portata], {})

    def test_aggiungi_e_cerca(self):
        ricettario = Ricettario()
        ricetta = make_ricetta()
        ricettario.aggiungi(ricetta)
        self.assertIs(ricettario.cerca("Carbonara"), ricetta)
        self.assertIsNone(ricettario.cerca("Inesistente"))

    def test_aggiungi_rifiuta_duplicato(self):
        ricettario = Ricettario()
        ricettario.aggiungi(make_ricetta())
        with self.assertRaises(ValueError):
            ricettario.aggiungi(make_ricetta(persone=2))

    def test_cerca_in_qualsiasi_portata(self):
        ricettario = Ricettario()
        dolce = make_ricetta("Tiramisù", Portata.DOLCE)
        ricettario.aggiungi(dolce)
        self.assertIs(ricettario.cerca("Tiramisù"), dolce)

    def test_per_portata_ordina_senza_distinguere_maiuscole(self):
        ricettario = Ricettario()
        for titolo in ("Zuppa", "amici", "Bistecca"):
            ricettario.aggiungi(make_ricetta(titolo, Portata.ANTIPASTO))
        titoli = [r.titolo for r in ricettario.per_portata(Portata.ANTIPASTO)]
        self.assertEqual(titoli, ["amici", "Bistecca", "Zuppa"])

    def test_per_portata_vuota(self):
        self.assertEqual(Ricettario().per_portata(Portata.DOLCE), [])

    def test_cerca_parziale_per_titolo_senza_maiuscole(self):
        ricettario = Ricettario()
        carbonara = make_ricetta("Carbonara", Portata.PRIMO)
        tiramisu = make_ricetta("Tiramisù", Portata.DOLCE)
        ricettario.aggiungi(carbonara)
        ricettario.aggiungi(tiramisu)
        self.assertEqual(ricettario.cerca_parziale("BONA"), [carbonara])
        self.assertEqual(ricettario.cerca_parziale("tirami"), [tiramisu])

    def test_cerca_parziale_per_ingrediente(self):
        ricettario = Ricettario()
        carbonara = make_ricetta(
            "Carbonara",
            Portata.PRIMO,
            ingredienti={"spaghetti": Ingrediente(400, "g")},
        )
        tiramisu = make_ricetta(
            "Tiramisù",
            Portata.DOLCE,
            ingredienti={"Savoiardi": Ingrediente(200, "g")},
        )
        ricettario.aggiungi(carbonara)
        ricettario.aggiungi(tiramisu)
        self.assertEqual(ricettario.cerca_parziale("spaghet"), [carbonara])
        self.assertEqual(ricettario.cerca_parziale("savoi"), [tiramisu])

    def test_cerca_parziale_ordina_e_non_duplica(self):
        ricettario = Ricettario()
        b = make_ricetta("Biscotti", Portata.DOLCE, ingredienti={"zucchero": Ingrediente(100, "g")})
        a = make_ricetta("Anelli", Portata.DOLCE, ingredienti={"zucchero": Ingrediente(100, "g")})
        ricettario.aggiungi(b)
        ricettario.aggiungi(a)
        self.assertEqual(ricettario.cerca_parziale("zucchero"), [a, b])
        self.assertEqual(ricettario.cerca_parziale("  "), [])


class TestFileRicette(unittest.TestCase):
    def test_nome_file(self):
        self.assertEqual(
            nome_file(make_ricetta("Crème Brûlée", Portata.DOLCE)),
            "dolce-creme-brulee.json",
        )
        self.assertEqual(
            nome_file(make_ricetta("!!!", Portata.PRIMO)),
            "primo-ricetta.json",
        )

    def test_salva_ricetta_crea_cartella_e_scrive_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp) / "nuova"
            ricetta = make_ricetta()
            percorso = salva_ricetta(ricetta, cartella)

            self.assertEqual(percorso, cartella / "primo-carbonara.json")
            self.assertTrue(percorso.exists())
            dati = json.loads(percorso.read_text(encoding="utf-8"))
            self.assertEqual(dati, ricetta.a_dict())
            self.assertEqual(list(cartella.iterdir()), [percorso])

    def test_salva_ricetta_rifiuta_esistente_senza_sovrascrivi(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            prima = make_ricetta(persone=4)
            salva_ricetta(prima, cartella)

            seconda = make_ricetta(persone=2)
            with self.assertRaises(FileExistsError):
                salva_ricetta(seconda, cartella)

            dati = json.loads((cartella / "primo-carbonara.json").read_text("utf-8"))
            self.assertEqual(dati["persone"], 4)

    def test_salva_ricetta_sovrascrive(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            salva_ricetta(make_ricetta(persone=4), cartella)
            seconda = make_ricetta(persone=2)
            salva_ricetta(seconda, cartella, sovrascrivi=True)

            dati = json.loads((cartella / "primo-carbonara.json").read_text("utf-8"))
            self.assertEqual(dati, seconda.a_dict())

    def test_carica_ricettario(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            carbonara = make_ricetta("Carbonara", Portata.PRIMO)
            tiramisu = make_ricetta("Tiramisù", Portata.DOLCE)
            salva_ricetta(carbonara, cartella)
            salva_ricetta(tiramisu, cartella)

            caricato = carica_ricettario(cartella)

            self.assertEqual(caricato.cerca("Carbonara").a_dict(), carbonara.a_dict())
            self.assertEqual(caricato.cerca("Tiramisù").a_dict(), tiramisu.a_dict())
            self.assertEqual(
                [r.titolo for r in caricato.per_portata(Portata.PRIMO)],
                ["Carbonara"],
            )

    def test_carica_ricettario_ignora_file_non_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            (cartella / "note.txt").write_text("non un json", encoding="utf-8")
            self.assertEqual(carica_ricettario(cartella).per_portata(Portata.PRIMO), [])

    def test_carica_ricettario_cartella_mancante(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                carica_ricettario(Path(tmp) / "inesistente")

    def test_carica_ricettario_json_malformato_indica_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            (cartella / "rotto.json").write_text("{non valido", encoding="utf-8")
            with self.assertRaises(ValueError) as ctx:
                carica_ricettario(cartella)
            self.assertIn("rotto.json", str(ctx.exception))

    def test_carica_ricettario_ricetta_non_valida_indica_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            (cartella / "brutta.json").write_text(
                json.dumps({"titolo": "X"}), encoding="utf-8"
            )
            with self.assertRaises(ValueError) as ctx:
                carica_ricettario(cartella)
            self.assertIn("brutta.json", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
