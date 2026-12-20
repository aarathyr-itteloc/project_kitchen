import io
import unittest
from contextlib import redirect_stdout
from datetime import date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import ui
from materie_prime import MateriaPrima, RegistroMaterie
from ricetta import Ingrediente, Portata, Ricetta
from ricettario import Ricettario
from tracciabilita import Lotto, RegistroLotti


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


def make_materia(
    codice="MP-farina-06122026-1",
    ingrediente="Farina",
    fornitore="Mulino",
    lotto_fornitore="L1",
    ricezione=None,
    scadenza=None,
):
    if ricezione is None:
        ricezione = date(2020, 1, 1)
    if scadenza is None:
        scadenza = date(2099, 1, 1)
    return MateriaPrima(
        codice, ingrediente, fornitore, lotto_fornitore, ricezione, scadenza
    )


def make_lotto(
    numero="L1",
    scadenza=None,
    ricetta="Carbonara",
    data_creazione=None,
    data_consumo=None,
    materie_prime=None,
):
    if scadenza is None:
        scadenza = date(2099, 1, 1)
    if data_creazione is None:
        data_creazione = datetime(2026, 12, 5, 10, 0, 0)
    return Lotto(
        numero,
        scadenza,
        ricetta,
        data_creazione=data_creazione,
        data_consumo=data_consumo,
        materie_prime=materie_prime,
    )


def fake_inputs(*values):
    iteratore = iter(values)

    def _input(prompt=""):
        try:
            return next(iteratore)
        except StopIteration:
            raise AssertionError(f"input inatteso per il prompt {prompt!r}")

    return _input


class UITestCase(unittest.TestCase):
    def setUp(self):
        patcher_clear = mock.patch.object(ui, "pulisci_schermo")
        self.pulisci = patcher_clear.start()
        self.addCleanup(patcher_clear.stop)

        patcher_pausa = mock.patch.object(ui, "pausa")
        self.pausa = patcher_pausa.start()
        self.addCleanup(patcher_pausa.stop)

    def esegui(self, func, inputs, *args, **kwargs):
        out = io.StringIO()
        with (
            mock.patch("builtins.input", side_effect=fake_inputs(*inputs)),
            redirect_stdout(out),
        ):
            risultato = func(*args, **kwargs)
        return risultato, out.getvalue()


class TestPulisciSchermo(unittest.TestCase):
    def test_posix(self):
        with (
            mock.patch.object(ui, "os", SimpleNamespace(name="posix")),
            mock.patch.object(ui.subprocess, "run") as run,
        ):
            ui.pulisci_schermo()
        run.assert_called_once_with(["clear"], check=False)

    def test_windows(self):
        with (
            mock.patch.object(ui, "os", SimpleNamespace(name="nt")),
            mock.patch.object(ui.subprocess, "run") as run,
        ):
            ui.pulisci_schermo()
        run.assert_called_once_with(["cmd", "/c", "cls"], check=False)


class TestInputHelpers(UITestCase):
    def test_leggi_testo_ripete_fino_a_valore_non_vuoto(self):
        risultato, out = self.esegui(ui.leggi_testo, ["", "   ", "  ciao  "], "Testo: ")
        self.assertEqual(risultato, "ciao")
        self.assertEqual(out.count("Inserisci un valore."), 2)

    def test_leggi_intero_ripete_fino_a_valore_valido(self):
        risultato, out = self.esegui(
            ui.leggi_intero, ["abc", "0", "6", "3"], "Numero: ", 1, 5
        )
        self.assertEqual(risultato, 3)
        self.assertEqual(out.count("Inserisci un numero intero."), 1)
        self.assertEqual(out.count("Valore fuori dall'intervallo consentito."), 2)

    def test_leggi_intero_senza_massimo(self):
        risultato, out = self.esegui(ui.leggi_intero, ["-1", "0"], "Numero: ", minimo=0)
        self.assertEqual(risultato, 0)
        self.assertIn("Valore fuori dall'intervallo consentito.", out)

    def test_leggi_decimale(self):
        risultato, out = self.esegui(
            ui.leggi_decimale, ["x", "0", "-2", "inf", "nan", "1,5"], "Quantità: "
        )
        self.assertEqual(risultato, 1.5)
        self.assertEqual(out.count("Inserisci un numero"), 1)
        self.assertEqual(out.count("Il valore deve essere maggiore di zero."), 4)

    def test_leggi_decimale_numero_intero(self):
        risultato, _ = self.esegui(ui.leggi_decimale, ["200"], "Quantità: ")
        self.assertEqual(risultato, 200.0)

    def test_leggi_data_usa_predefinita_con_invio(self):
        predefinita = date(2026, 12, 5)
        risultato, _ = self.esegui(ui.leggi_data, [""], "Data: ", predefinita)
        self.assertEqual(risultato, predefinita)

    def test_leggi_data_formati_accettati(self):
        for testo, attesa in [
            ("05/12/2026", date(2026, 12, 5)),
            ("2026-12-05", date(2026, 12, 5)),
        ]:
            with self.subTest(testo=testo):
                risultato, _ = self.esegui(ui.leggi_data, [testo], "Data: ")
                self.assertEqual(risultato, attesa)

    def test_leggi_data_ripete_se_non_valida(self):
        risultato, out = self.esegui(
            ui.leggi_data, ["31/02/2026", "", "2026-12-05"], "Data: "
        )
        self.assertEqual(risultato, date(2026, 12, 5))
        self.assertEqual(out.count("Data non valida"), 2)


class TestDescrizioniEConferme(UITestCase):
    def test_descrivi_materia_non_scaduta(self):
        materia = make_materia(
            ricezione=date(2026, 12, 1), scadenza=date(2026, 12, 15)
        )
        testo = ui.descrivi_materia(materia, date(2026, 12, 6))
        self.assertIn("MP-farina-06122026-1", testo)
        self.assertIn("Farina", testo)
        self.assertIn("Mulino", testo)
        self.assertIn("lotto forn. L1", testo)
        self.assertIn("ricevuta 01/12/2026", testo)
        self.assertIn("scade il 15/12/2026", testo)

    def test_descrivi_materia_scaduta(self):
        materia = make_materia(
            ricezione=date(2026, 12, 1), scadenza=date(2026, 12, 5)
        )
        testo = ui.descrivi_materia(materia, date(2026, 12, 6))
        self.assertIn("SCADUTA", testo)
        self.assertNotIn("scade il", testo)

    def test_descrivi_lotto_consumato(self):
        lotto = make_lotto(
            numero="N1",
            scadenza=date(2026, 12, 15),
            ricetta="Carbonara",
            data_creazione=datetime(2026, 12, 5, 10, 0, 0),
            data_consumo=datetime(2026, 12, 5, 23, 27, 49),
        )
        testo = ui.descrivi_lotto(lotto, date(2026, 12, 6))
        self.assertEqual(
            testo,
            "N1 | Carbonara | creato 05/12/2026 10:00 | "
            "scadenza 15/12/2026 (consumato il 05/12/2026 23:27)",
        )

    def test_descrivi_lotto_scaduto(self):
        lotto = make_lotto(
            scadenza=date(2026, 12, 2),
            data_creazione=datetime(2026, 12, 1, 10, 0, 0),
        )
        self.assertIn("(scaduto da 4 g)", ui.descrivi_lotto(lotto, date(2026, 12, 6)))

    def test_descrivi_lotto_scade_oggi(self):
        lotto = make_lotto(scadenza=date(2026, 12, 6))
        self.assertIn("(scade oggi)", ui.descrivi_lotto(lotto, date(2026, 12, 6)))

    def test_descrivi_lotto_scade_tra_giorni(self):
        lotto = make_lotto(scadenza=date(2026, 12, 9))
        self.assertIn("(scade tra 3 g)", ui.descrivi_lotto(lotto, date(2026, 12, 6)))

    def test_conferma_risposte_affermative(self):
        for risposta in ("s", "si", "sì", "Sì"):
            with self.subTest(risposta=risposta):
                risultato, _ = self.esegui(ui.conferma, [risposta], "Continuare? ")
                self.assertTrue(risultato)

    def test_conferma_risposte_negative(self):
        for risposta in ("n", "no", "No"):
            with self.subTest(risposta=risposta):
                risultato, _ = self.esegui(ui.conferma, [risposta], "Continuare? ")
                self.assertFalse(risultato)

    def test_conferma_ripete_su_risposta_non_valida(self):
        risultato, out = self.esegui(ui.conferma, ["boh", "s"], "Continuare? ")
        self.assertTrue(risultato)
        self.assertIn("Rispondi con s oppure n.", out)

    def test_scegli_portata(self):
        risultato, out = self.esegui(ui.scegli_portata, ["2"])
        self.assertEqual(risultato, Portata.PRIMO)
        for portata in Portata:
            self.assertIn(portata.value, out)

    def test_scegli_portata_ripete_se_fuori_intervallo(self):
        risultato, out = self.esegui(ui.scegli_portata, ["9", "5"])
        self.assertEqual(risultato, Portata.DOLCE)
        self.assertIn("Valore fuori dall'intervallo consentito.", out)

    def test_mostra_lotti_vuoto(self):
        self.esegui(ui.mostra_lotti, [], [], "Nessun lotto.")
        self.pausa.assert_called_once()

    def test_mostra_lotti_con_elementi(self):
        lotto = make_lotto("N1")
        _, out = self.esegui(ui.mostra_lotti, [], [lotto], "Nessun lotto.")
        self.assertIn(f"- {ui.descrivi_lotto(lotto)}", out)
        self.assertNotIn("Nessun lotto.", out)
        self.pausa.assert_called_once()

    def test_avviso_scadenze_senza_lotti(self):
        registro = RegistroLotti()
        registro.aggiungi(make_lotto("L1", scadenza=date(2026, 12, 8)))
        mostrato, out = self.esegui(
            ui.avviso_scadenze, [], registro, date(2026, 12, 6)
        )
        self.assertFalse(mostrato)
        self.assertEqual(out, "")
        self.pausa.assert_not_called()

    def test_avviso_scadenze_scaduti_e_in_scadenza(self):
        oggi = date(2026, 12, 6)
        registro = RegistroLotti()
        scaduto = make_lotto("L1", scadenza=date(2026, 12, 4))
        oggi_lotto = make_lotto("L2", scadenza=oggi)
        domani = make_lotto("L3", scadenza=date(2026, 12, 7))
        futuro = make_lotto("L4", scadenza=date(2026, 12, 8))
        for lotto in (scaduto, oggi_lotto, domani, futuro):
            registro.aggiungi(lotto)

        mostrato, out = self.esegui(ui.avviso_scadenze, [], registro, oggi)

        self.assertTrue(mostrato)
        self.assertIn("Lotti scaduti (1):", out)
        self.assertIn("L1", out)
        self.assertIn("Lotti in scadenza oggi o domani (2):", out)
        self.assertIn("L2", out)
        self.assertIn("L3", out)
        self.assertNotIn("L4", out)
        self.pausa.assert_called_once()


class TestMenuRicettarioUI(UITestCase):
    def setUp(self):
        super().setUp()
        self.ricettario = Ricettario()

    def test_cerca_ricetta_trovata(self):
        ricetta = make_ricetta()
        self.ricettario.aggiungi(ricetta)
        _, out = self.esegui(ui.cerca_ricetta, ["Carbonara"], self.ricettario)
        self.assertIn("Ricetta: Carbonara", out)
        self.assertIn("Tipo: primo", out)
        self.pulisci.assert_called()
        self.pausa.assert_called_once()

    def test_cerca_ricetta_non_trovata(self):
        _, out = self.esegui(ui.cerca_ricetta, ["Pizza"], self.ricettario)
        self.assertIn("Ricetta non trovata.", out)
        self.pausa.assert_called_once()

    def test_cerca_ricetta_parziale_per_titolo(self):
        ricetta = make_ricetta("Carbonara")
        self.ricettario.aggiungi(ricetta)
        _, out = self.esegui(ui.cerca_ricetta, ["bona"], self.ricettario)
        self.assertIn("Ricetta: Carbonara", out)
        self.pausa.assert_called_once()

    def test_cerca_ricetta_parziale_per_ingrediente(self):
        ricetta = make_ricetta(
            "Carbonara",
            ingredienti={"Guanciale": Ingrediente(150, "g")},
        )
        self.ricettario.aggiungi(ricetta)
        _, out = self.esegui(ui.cerca_ricetta, ["guanc"], self.ricettario)
        self.assertIn("Ricetta: Carbonara", out)
        self.pausa.assert_called_once()

    def test_cerca_ricetta_piu_risultati_e_scelta(self):
        self.ricettario.aggiungi(make_ricetta("Carbonara"))
        self.ricettario.aggiungi(make_ricetta("Gricia"))
        _, out = self.esegui(
            ui.cerca_ricetta,
            ["a", "0"],
            self.ricettario,
        )
        self.assertIn("Trovate 2 ricette:", out)
        self.assertNotIn("Ricetta:", out)
        self.pausa.assert_called_once()

    def test_visualizza_per_portata_vuota(self):
        _, out = self.esegui(ui.visualizza_per_portata, ["1"], self.ricettario)
        self.assertIn("Nessuna ricetta tra i antipasto.", out)
        self.assertEqual(self.pulisci.call_count, 2)
        self.pausa.assert_called_once()

    def test_visualizza_per_portata_ordinata(self):
        self.ricettario.aggiungi(make_ricetta("Zuppa", Portata.PRIMO))
        self.ricettario.aggiungi(make_ricetta("Anatra", Portata.PRIMO))
        _, out = self.esegui(ui.visualizza_per_portata, ["2"], self.ricettario)
        self.assertLess(out.index("- Anatra"), out.index("- Zuppa"))
        self.assertNotIn("Nessuna ricetta", out)
        self.pausa.assert_called_once()

    def test_adatta_ricetta_non_trovata(self):
        _, out = self.esegui(ui.adatta_ricetta, ["Pizza"], self.ricettario)
        self.assertIn("Ricetta non trovata.", out)
        self.pausa.assert_called_once()

    def test_adatta_ricetta(self):
        ricetta = make_ricetta()
        self.ricettario.aggiungi(ricetta)
        _, out = self.esegui(ui.adatta_ricetta, ["Carbonara", "8"], self.ricettario)
        self.assertIn("Persone: 8", out)
        self.assertIn("spaghetti: 800 g", out)
        self.assertEqual(ricetta.persone, 4)
        self.assertEqual(ricetta.ingredienti["spaghetti"].quantita, 400)
        self.pausa.assert_called_once()

    def test_crea_ricetta_duplicata(self):
        self.ricettario.aggiungi(make_ricetta())
        with mock.patch.object(ui, "salva_ricetta") as salva:
            _, out = self.esegui(
                ui.crea_ricetta, ["Carbonara", "2"], self.ricettario
            )
        self.assertIn("Esiste già 'Carbonara' tra i primo.", out)
        salva.assert_not_called()
        self.pausa.assert_called_once()

    def test_crea_ricetta_scartata(self):
        inputs = [
            "Pasta", "2", "2",
            "Spaghetti", "200", "g", "",
            "Cuoci", "",
            "n",
        ]
        with mock.patch.object(ui, "salva_ricetta") as salva:
            _, out = self.esegui(ui.crea_ricetta, inputs, self.ricettario)
        self.assertIn("Ricetta scartata.", out)
        salva.assert_not_called()
        self.assertIsNone(self.ricettario.cerca("Pasta"))
        self.pausa.assert_called_once()

    def test_crea_ricetta_salvata(self):
        inputs = [
            "Pasta", "2", "2",
            "Spaghetti", "200", "g", "",
            "Cuoci", "",
            "s", "",
        ]
        percorso = Path("ricette/primo-pasta.json")
        with mock.patch.object(
            ui, "salva_ricetta", return_value=percorso
        ) as salva:
            _, out = self.esegui(ui.crea_ricetta, inputs, self.ricettario)

        salva.assert_called_once()
        ricetta_salvata, cartella = salva.call_args.args
        self.assertEqual(cartella, ui.CARTELLA_RICETTE)
        self.assertEqual(ricetta_salvata.titolo, "Pasta")
        self.assertEqual(ricetta_salvata.tipo, Portata.PRIMO)
        self.assertEqual(ricetta_salvata.persone, 2)
        self.assertEqual(
            ricetta_salvata.ingredienti, {"Spaghetti": Ingrediente(200, "g")}
        )
        self.assertEqual(ricetta_salvata.procedimento, ["Cuoci"])
        self.assertIs(self.ricettario.cerca("Pasta"), ricetta_salvata)
        self.assertIn("Ricetta salvata in ricette/primo-pasta.json", out)
        self.pulisci.assert_called()

    def test_crea_ricetta_ripete_su_ingredienti_e_passi_vuoti(self):
        inputs = [
            "Minestra", "2", "1",
            "", "Acqua", "1", "l", "Acqua", "",
            "", "Bolli", "",
            "n",
        ]
        with mock.patch.object(ui, "salva_ricetta") as salva:
            _, out = self.esegui(ui.crea_ricetta, inputs, self.ricettario)
        self.assertIn("  Serve almeno un ingrediente.", out)
        self.assertIn("  Già inserito.", out)
        self.assertIn("  Serve almeno un passo.", out)
        self.assertIn("Ricetta scartata.", out)
        salva.assert_not_called()

    def test_crea_ricetta_errore_salvataggio(self):
        inputs = [
            "Pasta", "2", "2",
            "Spaghetti", "200", "g", "",
            "Cuoci", "",
            "s", "",
        ]
        with mock.patch.object(
            ui, "salva_ricetta", side_effect=OSError("disco pieno")
        ) as salva:
            _, out = self.esegui(ui.crea_ricetta, inputs, self.ricettario)
        salva.assert_called_once()
        self.assertIn("Impossibile salvare: disco pieno", out)
        self.assertIsNone(self.ricettario.cerca("Pasta"))


class TestMenuTracciabilitaUI(UITestCase):
    def setUp(self):
        super().setUp()
        self.ricettario = Ricettario()
        self.ricettario.aggiungi(
            make_ricetta(
                "Pasta",
                Portata.PRIMO,
                2,
                ingredienti={
                    "Farina": Ingrediente(100, "g"),
                    "Acqua": Ingrediente(50, "ml"),
                },
            )
        )
        farina = make_materia("MP-farina-06122026-1", "Farina")
        acqua = make_materia("MP-acqua-06122026-1", "Acqua")
        self.registro_materie = RegistroMaterie()
        self.registro_materie.aggiungi(farina)
        self.registro_materie.aggiungi(acqua)
        self.farina = farina
        self.acqua = acqua
        self.registro_lotti = RegistroLotti()

    def test_crea_nuovo_lotto_ricetta_non_trovata(self):
        _, out = self.esegui(
            ui.crea_nuovo_lotto,
            ["Pizza"],
            self.ricettario,
            self.registro_lotti,
            self.registro_materie,
        )
        self.assertIn("Ricetta non trovata.", out)
        self.pausa.assert_called_once()

    def test_crea_nuovo_lotto_materie_mancanti(self):
        registro_materie = RegistroMaterie()
        registro_materie.aggiungi(make_materia())
        _, out = self.esegui(
            ui.crea_nuovo_lotto,
            ["Pasta"],
            self.ricettario,
            self.registro_lotti,
            registro_materie,
        )
        self.assertIn("Mancano materie prime registrate (e non scadute) per:", out)
        self.assertIn("  - Acqua", out)
        self.pausa.assert_called_once()
        self.assertEqual(self.registro_lotti.registro, [])

    def test_crea_nuovo_lotto_con_materia_unica(self):
        with mock.patch("tracciabilita.salva_lotto", return_value=Path("x.json")) as salva:
            _, out = self.esegui(
                ui.crea_nuovo_lotto,
                ["Pasta", "3", "s"],
                self.ricettario,
                self.registro_lotti,
                self.registro_materie,
            )

        salva.assert_called_once()
        self.assertIn(f"Farina: {ui.descrivi_materia(self.farina)}", out)
        self.assertIn(f"Acqua: {ui.descrivi_materia(self.acqua)}", out)
        self.assertIn("Lotto creato:", out)
        self.assertEqual(len(self.registro_lotti.registro), 1)
        lotto = self.registro_lotti.registro[0]
        self.assertEqual(lotto.ricetta, "Pasta")
        self.assertEqual(
            lotto.materie_prime,
            {"Farina": "MP-farina-06122026-1", "Acqua": "MP-acqua-06122026-1"},
        )
        self.assertEqual(
            lotto.scadenza, lotto.data_creazione.date() + timedelta(days=3)
        )
        self.pausa.assert_called_once()

    def test_crea_nuovo_lotto_piu_scelte_annulla_zero(self):
        self.ricettario = Ricettario()
        self.ricettario.aggiungi(
            make_ricetta(
                "Pasta",
                Portata.PRIMO,
                2,
                ingredienti={"Farina": Ingrediente(100, "g")},
            )
        )
        presto = make_materia(
            "MP-farina-presto", "Farina", scadenza=date(2099, 1, 1)
        )
        tardi = make_materia(
            "MP-farina-tardi", "Farina", scadenza=date(2099, 2, 1)
        )
        registro_materie = RegistroMaterie()
        registro_materie.aggiungi(tardi)
        registro_materie.aggiungi(presto)

        _, out = self.esegui(
            ui.crea_nuovo_lotto,
            ["Pasta", "0"],
            self.ricettario,
            self.registro_lotti,
            registro_materie,
        )
        self.assertIn(f"  1. {ui.descrivi_materia(presto)}", out)
        self.assertIn(f"  2. {ui.descrivi_materia(tardi)}", out)
        self.assertLess(
            out.index(ui.descrivi_materia(presto)),
            out.index(ui.descrivi_materia(tardi)),
        )
        self.pausa.assert_not_called()
        self.assertEqual(self.registro_lotti.registro, [])

    def test_crea_nuovo_lotto_piu_scelte_conferma_negata(self):
        self.ricettario = Ricettario()
        self.ricettario.aggiungi(
            make_ricetta(
                "Pasta",
                Portata.PRIMO,
                2,
                ingredienti={"Farina": Ingrediente(100, "g")},
            )
        )
        registro_materie = RegistroMaterie()
        registro_materie.aggiungi(
            make_materia("MP-farina-1", "Farina", scadenza=date(2099, 1, 1))
        )
        registro_materie.aggiungi(
            make_materia("MP-farina-2", "Farina", scadenza=date(2099, 2, 1))
        )
        with mock.patch("tracciabilita.salva_lotto") as salva:
            _, out = self.esegui(
                ui.crea_nuovo_lotto,
                ["Pasta", "2", "3", "n"],
                self.ricettario,
                self.registro_lotti,
                registro_materie,
            )
        self.assertIn("Operazione annullata.", out)
        salva.assert_not_called()
        self.pausa.assert_called_once()
        self.assertEqual(self.registro_lotti.registro, [])

    def test_crea_nuovo_lotto_errore_registrazione(self):
        for errore in (ValueError("scaduta"), OSError("disco")):
            with self.subTest(errore=errore):
                self.pausa.reset_mock()
                with mock.patch.object(
                    self.registro_lotti, "registra_lotto", side_effect=errore
                ):
                    _, out = self.esegui(
                        ui.crea_nuovo_lotto,
                        ["Pasta", "3", "s"],
                        self.ricettario,
                        self.registro_lotti,
                        self.registro_materie,
                    )
                self.assertIn(
                    f"Impossibile creare il lotto: {errore}", out
                )
                self.pausa.assert_called_once()

    def test_cerca_lotti(self):
        lotto = make_lotto("N1", ricetta="Carbonara")
        self.registro_lotti.aggiungi(lotto)
        _, out = self.esegui(ui.cerca_lotti, ["carbon"], self.registro_lotti)
        self.assertIn(f"- {ui.descrivi_lotto(lotto)}", out)
        self.pausa.assert_called_once()

    def test_cerca_lotti_nessun_risultato(self):
        _, out = self.esegui(ui.cerca_lotti, ["zzz"], self.registro_lotti)
        self.assertIn("Nessun lotto per 'zzz'.", out)
        self.pausa.assert_called_once()

    def test_visualizza_lotti_scaduti_vuoto(self):
        _, out = self.esegui(ui.visualizza_lotti_scaduti, [], self.registro_lotti)
        self.assertIn("Nessun lotto scaduto.", out)
        self.pausa.assert_called_once()

    def test_visualizza_lotti_scaduti(self):
        lotto = make_lotto(
            "N1",
            scadenza=date.today() - timedelta(days=1),
            data_creazione=datetime.now() - timedelta(days=2),
        )
        self.registro_lotti.aggiungi(lotto)
        _, out = self.esegui(ui.visualizza_lotti_scaduti, [], self.registro_lotti)
        self.assertIn(f"- {ui.descrivi_lotto(lotto)}", out)
        self.pausa.assert_called_once()

    def test_visualizza_lotti_scadenza_vuoto(self):
        _, out = self.esegui(
            ui.visualizza_lotti_scadenza, ["3"], self.registro_lotti
        )
        self.assertIn("Nessun lotto in scadenza nei prossimi 3 giorni.", out)
        self.pausa.assert_called_once()

    def test_visualizza_lotti_scadenza(self):
        lotto = make_lotto(
            "N1",
            scadenza=date.today() + timedelta(days=1),
            data_creazione=datetime.now() - timedelta(days=1),
        )
        self.registro_lotti.aggiungi(lotto)
        _, out = self.esegui(
            ui.visualizza_lotti_scadenza, ["3"], self.registro_lotti
        )
        self.assertIn(f"- {ui.descrivi_lotto(lotto)}", out)
        self.pausa.assert_called_once()

    def test_consuma_lotto_nessun_disponibile(self):
        _, out = self.esegui(ui.consuma_lotto, [], self.registro_lotti)
        self.assertIn("Nessun lotto disponibile.", out)
        self.pausa.assert_called_once()

    def test_consuma_lotto_annulla_zero(self):
        lotto = make_lotto("N1")
        self.registro_lotti.aggiungi(lotto)
        with mock.patch.object(self.registro_lotti, "consuma") as consuma:
            _, out = self.esegui(ui.consuma_lotto, ["0"], self.registro_lotti)
        self.assertIn(f"1. {ui.descrivi_lotto(lotto)}", out)
        consuma.assert_not_called()
        self.pausa.assert_not_called()

    def test_consuma_lotto_conferma_negata(self):
        lotto = make_lotto("N1")
        self.registro_lotti.aggiungi(lotto)
        with mock.patch.object(self.registro_lotti, "consuma") as consuma:
            _, out = self.esegui(ui.consuma_lotto, ["1", "n"], self.registro_lotti)
        self.assertIn("Operazione annullata.", out)
        consuma.assert_not_called()
        self.pausa.assert_called_once()

    def test_consuma_lotto(self):
        lotto = make_lotto("N1")
        self.registro_lotti.aggiungi(lotto)
        with mock.patch.object(
            self.registro_lotti, "consuma", return_value=lotto
        ) as consuma:
            _, out = self.esegui(ui.consuma_lotto, ["1", "s"], self.registro_lotti)
        consuma.assert_called_once_with("N1")
        self.assertIn("Lotto N1 consumato. Resta nello storico.", out)
        self.pausa.assert_called_once()

    def test_consuma_lotto_errore(self):
        lotto = make_lotto("N1")
        self.registro_lotti.aggiungi(lotto)
        for errore in (ValueError("già consumato"), OSError("disco")):
            with self.subTest(errore=errore):
                self.pausa.reset_mock()
                with mock.patch.object(
                    self.registro_lotti, "consuma", side_effect=errore
                ):
                    _, out = self.esegui(
                        ui.consuma_lotto, ["1", "s"], self.registro_lotti
                    )
                self.assertIn(
                    f"Impossibile registrare il consumo: {errore}", out
                )
                self.pausa.assert_called_once()

    def test_visualizza_lotti_consumati_vuoto(self):
        _, out = self.esegui(
            ui.visualizza_lotti_consumati, [], self.registro_lotti
        )
        self.assertIn("Nessun lotto consumato.", out)
        self.pausa.assert_called_once()

    def test_visualizza_lotti_consumati(self):
        lotto = make_lotto(
            "N1", data_consumo=datetime(2026, 12, 6, 8, 0, 0)
        )
        self.registro_lotti.aggiungi(lotto)
        _, out = self.esegui(
            ui.visualizza_lotti_consumati, [], self.registro_lotti
        )
        self.assertIn(f"- {ui.descrivi_lotto(lotto)}", out)
        self.pausa.assert_called_once()

    def test_mostra_tutti_lotti_vuoto(self):
        _, out = self.esegui(ui.mostra_tutti_lotti, [], self.registro_lotti)
        self.assertIn("Nessun lotto nel registro.", out)
        self.pausa.assert_called_once()

    def test_mostra_tutti_lotti(self):
        l1 = make_lotto("N1", scadenza=date(2026, 12, 9))
        l2 = make_lotto("N2", scadenza=date(2026, 12, 8))
        self.registro_lotti.aggiungi(l1)
        self.registro_lotti.aggiungi(l2)
        _, out = self.esegui(ui.mostra_tutti_lotti, [], self.registro_lotti)
        self.assertIn("Lotti nel registro: 2", out)
        self.assertLess(out.index(l2.numero), out.index(l1.numero))
        self.pausa.assert_called_once()

    def test_mostra_provenienza_lotto_vuoto(self):
        _, out = self.esegui(
            ui.mostra_provenienza_lotto,
            [],
            self.registro_lotti,
            self.registro_materie,
        )
        self.assertIn("Nessun lotto nel registro.", out)
        self.pausa.assert_called_once()

    def test_mostra_provenienza_lotto_annulla_zero(self):
        lotto = make_lotto("N1")
        self.registro_lotti.aggiungi(lotto)
        _, out = self.esegui(
            ui.mostra_provenienza_lotto,
            ["0"],
            self.registro_lotti,
            self.registro_materie,
        )
        self.assertIn(f"1. {ui.descrivi_lotto(lotto)}", out)
        self.pausa.assert_not_called()

    def test_mostra_provenienza_lotto_senza_materie(self):
        lotto = make_lotto("N1")
        self.registro_lotti.aggiungi(lotto)
        _, out = self.esegui(
            ui.mostra_provenienza_lotto,
            ["1"],
            self.registro_lotti,
            self.registro_materie,
        )
        self.assertIn(
            "Nessuna materia prima registrata (lotto precedente al collegamento).",
            out,
        )
        self.pausa.assert_called_once()

    def test_mostra_provenienza_lotto_con_materie(self):
        lotto = make_lotto(
            "N1",
            materie_prime={
                "Farina": self.farina.codice,
                "Acqua": "MP-assente-1",
            },
        )
        self.registro_lotti.aggiungi(lotto)
        _, out = self.esegui(
            ui.mostra_provenienza_lotto,
            ["1"],
            self.registro_lotti,
            self.registro_materie,
        )
        self.assertIn(
            f"  - Farina: {ui.descrivi_materia(self.farina)}", out
        )
        self.assertIn("  - Acqua: MP-assente-1 (non trovata)", out)
        self.pausa.assert_called_once()


class TestMenuMateriePrimeUI(UITestCase):
    def test_registra_arrivo_materia(self):
        registro = RegistroMaterie()
        with mock.patch(
            "materie_prime.salva_materia", return_value=Path("x.json")
        ) as salva:
            _, out = self.esegui(
                ui.registra_arrivo_materia,
                ["Farina", "Mulino", "L1", "", "31/12/2099"],
                registro,
            )

        salva.assert_called_once()
        self.assertEqual(len(registro.materie), 1)
        materia = registro.materie[0]
        self.assertEqual(materia.ingrediente, "Farina")
        self.assertEqual(materia.fornitore, "Mulino")
        self.assertEqual(materia.lotto_fornitore, "L1")
        self.assertEqual(materia.data_ricezione, date.today())
        self.assertEqual(materia.scadenza, date(2099, 12, 31))
        self.assertTrue(materia.codice.startswith("MP-farina-"))
        self.assertIn("Registrata:", out)
        self.assertIn("Farina", out)
        self.pausa.assert_called_once()

    def test_registra_arrivo_materia_dati_non_validi(self):
        registro = RegistroMaterie()
        with mock.patch("materie_prime.salva_materia") as salva:
            _, out = self.esegui(
                ui.registra_arrivo_materia,
                ["Farina", "Mulino", "L1", "", "01/01/2020"],
                registro,
            )
        salva.assert_not_called()
        self.assertEqual(registro.materie, [])
        self.assertIn("Impossibile registrare:", out)
        self.assertIn("scadenza precedente alla ricezione", out)
        self.pausa.assert_called_once()

    def test_registra_arrivo_materia_errore_salvataggio(self):
        registro = RegistroMaterie()
        with mock.patch(
            "materie_prime.salva_materia", side_effect=OSError("disco pieno")
        ):
            _, out = self.esegui(
                ui.registra_arrivo_materia,
                ["Farina", "Mulino", "L1", "", "31/12/2099"],
                registro,
            )
        self.assertEqual(registro.materie, [])
        self.assertIn("Impossibile registrare: disco pieno", out)
        self.pausa.assert_called_once()

    def test_mostra_materie_prime_vuoto(self):
        _, out = self.esegui(
            ui.mostra_materie_prime, [], RegistroMaterie()
        )
        self.assertIn("Nessuna materia prima registrata.", out)
        self.pausa.assert_called_once()

    def test_mostra_materie_prime(self):
        registro = RegistroMaterie()
        registro.aggiungi(make_materia("MP-farina-1", "Farina"))
        registro.aggiungi(
            make_materia("MP-acqua-1", "Acqua", ricezione=date(2026, 12, 2))
        )
        _, out = self.esegui(ui.mostra_materie_prime, [], registro)
        self.assertIn("- ", out)
        self.assertIn("MP-farina-1", out)
        self.assertIn("MP-acqua-1", out)
        self.pausa.assert_called_once()

    def test_rintraccia_da_fornitore_nessuna_materia(self):
        _, out = self.esegui(
            ui.rintraccia_da_fornitore,
            ["L999"],
            RegistroMaterie(),
            RegistroLotti(),
        )
        self.assertIn("Nessuna materia prima con lotto fornitore 'L999'.", out)
        self.pausa.assert_called_once()

    def test_rintraccia_da_fornitore_senza_lotti(self):
        registro_materie = RegistroMaterie()
        materia = make_materia(lotto_fornitore="L1")
        registro_materie.aggiungi(materia)
        _, out = self.esegui(
            ui.rintraccia_da_fornitore,
            ["l1"],
            registro_materie,
            RegistroLotti(),
        )
        self.assertIn(ui.descrivi_materia(materia), out)
        self.assertIn("  Non usata in nessun lotto di produzione.", out)
        self.pausa.assert_called_once()

    def test_rintraccia_da_fornitore_con_lotti(self):
        registro_materie = RegistroMaterie()
        materia = make_materia(lotto_fornitore="L1")
        registro_materie.aggiungi(materia)
        registro_lotti = RegistroLotti()
        lotto = make_lotto(
            "N1", materie_prime={"Farina": materia.codice}
        )
        registro_lotti.aggiungi(lotto)
        _, out = self.esegui(
            ui.rintraccia_da_fornitore,
            ["L1"],
            registro_materie,
            registro_lotti,
        )
        self.assertIn(ui.descrivi_materia(materia), out)
        self.assertIn(f"  - {ui.descrivi_lotto(lotto)}", out)
        self.pausa.assert_called_once()


class TestEseguiMenu(UITestCase):
    def test_scelta_non_valida_e_uscita(self):
        voci = {"1": ("Fai", lambda: None)}
        _, out = self.esegui(ui.esegui_menu, ["x", "0"], "Titolo", voci, "Esci")
        self.assertIn("=== Titolo ===", out)
        self.assertIn("1. Fai", out)
        self.assertIn("0. Esci", out)
        self.assertIn("Scelta non valida.", out)
        self.assertEqual(self.pulisci.call_count, 2)
        self.pausa.assert_called_once()

    def test_esegue_voce_scelta(self):
        azione = mock.Mock()
        altra = mock.Mock()
        voci = {"1": ("Azione", azione), "2": ("Altra", altra)}
        self.esegui(ui.esegui_menu, ["1", "0"], "T", voci, "Esci")
        azione.assert_called_once_with()
        altra.assert_not_called()

    def test_eof_all_ingresso_termina_senza_errori(self):
        out = io.StringIO()
        with (
            mock.patch("builtins.input", side_effect=EOFError),
            redirect_stdout(out),
        ):
            ui.esegui_menu("T", {}, "Esci")
        self.assertTrue(out.getvalue().endswith("\n"))
        self.assertEqual(self.pulisci.call_count, 1)
        self.pausa.assert_not_called()

    def test_interruzione_durante_azione_viene_gestita(self):
        azione = mock.Mock(side_effect=KeyboardInterrupt)
        voci = {"1": ("Azione", azione)}
        _, out = self.esegui(ui.esegui_menu, ["1", "0"], "T", voci, "Esci")
        self.assertIn("Operazione annullata.", out)
        azione.assert_called_once()
        self.pausa.assert_called_once()
        self.assertEqual(self.pulisci.call_count, 2)


class TestFunzioniMenu(UITestCase):
    def test_menu_ricettario(self):
        ricettario = Ricettario()
        with (
            mock.patch.object(ui, "esegui_menu") as esegui_menu,
            mock.patch.multiple(
                ui,
                crea_ricetta=mock.DEFAULT,
                cerca_ricetta=mock.DEFAULT,
                visualizza_per_portata=mock.DEFAULT,
                adatta_ricetta=mock.DEFAULT,
            ) as mocks,
        ):
            ui.menu_ricettario(ricettario)

        esegui_menu.assert_called_once()
        titolo, voci, uscita = esegui_menu.call_args.args
        self.assertEqual(titolo, "Ricettario")
        self.assertEqual(uscita, "Indietro")
        self.assertEqual(set(voci), {"1", "2", "3", "4"})
        self.assertEqual(voci["1"][0], "Crea una nuova ricetta")
        voci["1"][1]()
        mocks["crea_ricetta"].assert_called_once_with(ricettario)
        voci["2"][1]()
        mocks["cerca_ricetta"].assert_called_once_with(ricettario)
        voci["3"][1]()
        mocks["visualizza_per_portata"].assert_called_once_with(ricettario)
        voci["4"][1]()
        mocks["adatta_ricetta"].assert_called_once_with(ricettario)

    def test_menu_tracciabilita(self):
        ricettario = Ricettario()
        registro_lotti = RegistroLotti()
        registro_materie = RegistroMaterie()
        with (
            mock.patch.object(ui, "esegui_menu") as esegui_menu,
            mock.patch.multiple(
                ui,
                crea_nuovo_lotto=mock.DEFAULT,
                mostra_tutti_lotti=mock.DEFAULT,
                cerca_lotti=mock.DEFAULT,
                visualizza_lotti_scaduti=mock.DEFAULT,
                visualizza_lotti_scadenza=mock.DEFAULT,
                consuma_lotto=mock.DEFAULT,
                visualizza_lotti_consumati=mock.DEFAULT,
                mostra_provenienza_lotto=mock.DEFAULT,
            ) as mocks,
        ):
            ui.menu_tracciabilita(ricettario, registro_lotti, registro_materie)

        esegui_menu.assert_called_once()
        titolo, voci, uscita = esegui_menu.call_args.args
        self.assertEqual(titolo, "Tracciabilità")
        self.assertEqual(uscita, "Indietro")
        self.assertEqual(set(voci), {"1", "2", "3", "4", "5", "6", "7", "8"})
        voci["1"][1]()
        mocks["crea_nuovo_lotto"].assert_called_once_with(
            ricettario, registro_lotti, registro_materie
        )
        voci["2"][1]()
        mocks["mostra_tutti_lotti"].assert_called_once_with(registro_lotti)
        voci["3"][1]()
        mocks["cerca_lotti"].assert_called_once_with(registro_lotti)
        voci["4"][1]()
        mocks["visualizza_lotti_scaduti"].assert_called_once_with(registro_lotti)
        voci["5"][1]()
        mocks["visualizza_lotti_scadenza"].assert_called_once_with(registro_lotti)
        voci["6"][1]()
        mocks["consuma_lotto"].assert_called_once_with(registro_lotti)
        voci["7"][1]()
        mocks["visualizza_lotti_consumati"].assert_called_once_with(registro_lotti)
        voci["8"][1]()
        mocks["mostra_provenienza_lotto"].assert_called_once_with(
            registro_lotti, registro_materie
        )

    def test_menu_materie_prime(self):
        registro_materie = RegistroMaterie()
        registro_lotti = RegistroLotti()
        with (
            mock.patch.object(ui, "esegui_menu") as esegui_menu,
            mock.patch.multiple(
                ui,
                registra_arrivo_materia=mock.DEFAULT,
                mostra_materie_prime=mock.DEFAULT,
                rintraccia_da_fornitore=mock.DEFAULT,
            ) as mocks,
        ):
            ui.menu_materie_prime(registro_materie, registro_lotti)

        esegui_menu.assert_called_once()
        titolo, voci, uscita = esegui_menu.call_args.args
        self.assertEqual(titolo, "Materie prime")
        self.assertEqual(uscita, "Indietro")
        self.assertEqual(set(voci), {"1", "2", "3"})
        voci["1"][1]()
        mocks["registra_arrivo_materia"].assert_called_once_with(registro_materie)
        voci["2"][1]()
        mocks["mostra_materie_prime"].assert_called_once_with(registro_materie)
        voci["3"][1]()
        mocks["rintraccia_da_fornitore"].assert_called_once_with(
            registro_materie, registro_lotti
        )

    def test_menu_principale(self):
        ricettario = Ricettario()
        registro_lotti = RegistroLotti()
        registro_materie = RegistroMaterie()
        with (
            mock.patch.object(ui, "esegui_menu") as esegui_menu,
            mock.patch.multiple(
                ui,
                menu_ricettario=mock.DEFAULT,
                menu_tracciabilita=mock.DEFAULT,
                menu_materie_prime=mock.DEFAULT,
            ) as mocks,
        ):
            ui.menu_principale(ricettario, registro_lotti, registro_materie)

        esegui_menu.assert_called_once()
        titolo, voci, uscita = esegui_menu.call_args.args
        self.assertEqual(titolo, "Menu principale")
        self.assertEqual(uscita, "Esci")
        self.assertEqual(set(voci), {"1", "2", "3"})
        voci["1"][1]()
        mocks["menu_ricettario"].assert_called_once_with(ricettario)
        voci["2"][1]()
        mocks["menu_tracciabilita"].assert_called_once_with(
            ricettario, registro_lotti, registro_materie
        )
        voci["3"][1]()
        mocks["menu_materie_prime"].assert_called_once_with(
            registro_materie, registro_lotti
        )


class TestPausa(unittest.TestCase):
    def test_attende_invio(self):
        out = io.StringIO()
        with (
            mock.patch("builtins.input") as input_mock,
            redirect_stdout(out),
        ):
            ui.pausa()
        input_mock.assert_called_once_with("Premi Invio per continuare...")
        self.assertEqual(out.getvalue(), "")

    def test_eof_e_interrupt_non_sollevano(self):
        for eccezione in (EOFError, KeyboardInterrupt):
            with self.subTest(eccezione=eccezione):
                out = io.StringIO()
                with (
                    mock.patch("builtins.input", side_effect=eccezione),
                    redirect_stdout(out),
                ):
                    ui.pausa()
                self.assertEqual(out.getvalue(), "\n")


if __name__ == "__main__":
    unittest.main()
