import unittest
from unittest import mock

import main


class TestMain(unittest.TestCase):
    def test_avvio_crea_cartelle_carica_dati_e_avvia_menu(self):
        materie = object()
        ricettario = object()
        lotti = object()

        with (
            mock.patch.object(main, "Path") as path_cls,
            mock.patch.object(main, "carica_materie", return_value=materie) as carica_materie,
            mock.patch.object(main, "carica_ricettario", return_value=ricettario) as carica_ricettario,
            mock.patch.object(main, "carica_lotti", return_value=lotti) as carica_lotti,
            mock.patch.object(main, "avviso_scadenze") as avviso,
            mock.patch.object(main, "menu_principale") as menu,
            mock.patch.object(main, "pulisci_schermo") as pulisci,
        ):
            main.main()

        self.assertEqual(
            [c.args[0] for c in path_cls.call_args_list],
            [
                main.CARTELLA_MATERIE,
                main.CARTELLA_RICETTE,
                main.CARTELLA_TRACCIABILITA,
            ],
        )
        path_cls.return_value.mkdir.assert_called_with(exist_ok=True)
        self.assertEqual(path_cls.return_value.mkdir.call_count, 3)
        carica_materie.assert_called_once_with(main.CARTELLA_MATERIE)
        carica_ricettario.assert_called_once_with()
        carica_lotti.assert_called_once_with()
        avviso.assert_called_once_with(lotti)
        menu.assert_called_once_with(ricettario, lotti, materie)
        pulisci.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
