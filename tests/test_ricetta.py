import dataclasses
import unittest

from ricetta import Ingrediente, Portata, Ricetta


class TestPortata(unittest.TestCase):
    def test_valori(self):
        self.assertEqual(
            [p.value for p in Portata],
            ["antipasto", "primo", "secondo", "contorno", "dolce"],
        )


class TestIngrediente(unittest.TestCase):
    def test_quantita_negativa_rifiutata(self):
        with self.assertRaises(ValueError):
            Ingrediente(-1)

    def test_quantita_zero_accettata(self):
        ingrediente = Ingrediente(0, "g")
        self.assertEqual(ingrediente.quantita, 0)

    def test_e_immutabile(self):
        ingrediente = Ingrediente(100, "g")
        with self.assertRaises(dataclasses.FrozenInstanceError):
            ingrediente.quantita = 200

    def test_scala_e_arrotonda_a_due_decimali(self):
        self.assertEqual(Ingrediente(100, "g").scala(1 / 3), Ingrediente(33.33, "g"))
        self.assertEqual(Ingrediente(400, "g").scala(2), Ingrediente(800, "g"))

    def test_scala_preserva_unita(self):
        self.assertEqual(Ingrediente(2, "uova").scala(3).unita, "uova")

    def test_scala_negativa_produce_errore(self):
        with self.assertRaises(ValueError):
            Ingrediente(100, "g").scala(-1)

    def test_str_con_unita(self):
        self.assertEqual(str(Ingrediente(400.0, "g")), "400 g")
        self.assertEqual(str(Ingrediente(1.5, "kg")), "1.5 kg")

    def test_str_senza_unita(self):
        self.assertEqual(str(Ingrediente(4, "")), "4")


class TestRicetta(unittest.TestCase):
    def make_ricetta(self):
        return Ricetta(
            "Carbonara",
            Portata.PRIMO,
            4,
            {
                "spaghetti": Ingrediente(400, "g"),
                "uova": Ingrediente(4, ""),
            },
            ["Rosola il guanciale", "Cuoci la pasta"],
        )

    def test_persone_non_positive_rifiutate(self):
        for persone in (0, -2):
            with self.subTest(persone=persone):
                with self.assertRaises(ValueError):
                    Ricetta("X", Portata.PRIMO, persone, {}, [])

    def test_adatta_a_npersone(self):
        ricetta = self.make_ricetta()
        adattata = ricetta.adatta_a_npersone(8)

        self.assertEqual(adattata.titolo, "Carbonara")
        self.assertEqual(adattata.tipo, Portata.PRIMO)
        self.assertEqual(adattata.persone, 8)
        self.assertEqual(adattata.ingredienti["spaghetti"], Ingrediente(800, "g"))
        self.assertEqual(adattata.ingredienti["uova"], Ingrediente(8, ""))
        # l'originale non cambia
        self.assertEqual(ricetta.persone, 4)
        self.assertEqual(ricetta.ingredienti["spaghetti"], Ingrediente(400, "g"))

    def test_adatta_copia_il_procedimento(self):
        ricetta = self.make_ricetta()
        adattata = ricetta.adatta_a_npersone(2)
        adattata.procedimento.append("Extra")
        self.assertEqual(len(ricetta.procedimento), 2)

    def test_adatta_numero_non_valido(self):
        for n in (0, -1):
            with self.subTest(n=n):
                with self.assertRaises(ValueError):
                    self.make_ricetta().adatta_a_npersone(n)

    def test_da_dict(self):
        dati = {
            "titolo": "Carbonara",
            "tipo": "primo",
            "persone": 4,
            "ingredienti": {
                "spaghetti": {"quantita": 400, "unita": "g"},
                "uova": {"quantita": 4},
            },
            "procedimento": ["Cuoci"],
        }
        ricetta = Ricetta.da_dict(dati)
        self.assertEqual(ricetta.titolo, "Carbonara")
        self.assertEqual(ricetta.tipo, Portata.PRIMO)
        self.assertEqual(ricetta.ingredienti["spaghetti"], Ingrediente(400.0, "g"))
        self.assertEqual(ricetta.ingredienti["uova"], Ingrediente(4.0, ""))

    def test_da_dict_non_valido(self):
        dati_validi = {
            "titolo": "X",
            "tipo": "primo",
            "persone": 2,
            "ingredienti": {},
            "procedimento": [],
        }
        casi = [
            None,
            {},
            {"titolo": "X"},
            {**dati_validi, "tipo": "sconosciuto"},
            {**dati_validi, "persone": 0},
            {**dati_validi, "ingredienti": "non-un-dict"},
            {**dati_validi, "ingredienti": {"a": {"quantita": "abc"}}},
            {**dati_validi, "ingredienti": {"a": {"unita": "g"}}},
        ]
        for dati in casi:
            with self.subTest(dati=dati):
                with self.assertRaises(ValueError):
                    Ricetta.da_dict(dati)

    def test_a_dict_e_roundtrip(self):
        ricetta = self.make_ricetta()
        dati = ricetta.a_dict()
        self.assertEqual(dati["tipo"], "primo")
        self.assertEqual(
            dati["ingredienti"]["spaghetti"], {"quantita": 400.0, "unita": "g"}
        )
        ricaricata = Ricetta.da_dict(dati)
        self.assertEqual(ricaricata.a_dict(), dati)

    def test_str(self):
        testo = str(self.make_ricetta())
        self.assertIn("Ricetta: Carbonara", testo)
        self.assertIn("Tipo: primo", testo)
        self.assertIn("Persone: 4", testo)
        self.assertIn("  - spaghetti: 400 g", testo)
        self.assertIn("  - uova: 4", testo)
        self.assertIn("  1. Rosola il guanciale", testo)
        self.assertIn("  2. Cuoci la pasta", testo)

    def test_repr(self):
        self.assertIn("Ricetta(titolo='Carbonara'", repr(self.make_ricetta()))


if __name__ == "__main__":
    unittest.main()
