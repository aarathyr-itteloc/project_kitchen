import unittest

from testo import chiave, slug


class TestSlug(unittest.TestCase):
    def test_minuscole_e_spazi(self):
        self.assertEqual(slug("Pasta alla Carbonara"), "pasta-alla-carbonara")

    def test_accenti_rimossi(self):
        self.assertEqual(slug("Caffè e Crème brûlée"), "caffe-e-creme-brulee")

    def test_simboli_e_punteggiatura(self):
        self.assertEqual(slug("  Spaghetti (n. 5)!  "), "spaghetti-n-5")

    def test_trattini_multipli_collassati(self):
        self.assertEqual(slug("a___b   c"), "a-b-c")

    def test_solo_numeri(self):
        self.assertEqual(slug("123 456"), "123-456")

    def test_stringa_vuota_usa_predefinito(self):
        self.assertEqual(slug(""), "elemento")
        self.assertEqual(slug("   ---"), "elemento")

    def test_predefinito_personalizzato(self):
        self.assertEqual(slug("!!!", "ricetta"), "ricetta")


class TestChiave(unittest.TestCase):
    def test_casefold(self):
        self.assertEqual(chiave("Guanciale"), "guanciale")
        self.assertEqual(chiave("UOVA FRESCHE"), "uova fresche")

    def test_spazi_normalizzati(self):
        self.assertEqual(chiave("  olio   extra   vergine "), "olio extra vergine")

    def test_stringa_vuota(self):
        self.assertEqual(chiave("   "), "")

    def test_accenti_preservati(self):
        self.assertEqual(chiave("Caffè"), "caffè")


if __name__ == "__main__":
    unittest.main()
