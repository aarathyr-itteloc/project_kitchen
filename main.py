from pathlib import Path

from materie_prime import CARTELLA_MATERIE, carica_materie
from ricettario import CARTELLA_RICETTE, Ricettario, carica_ricettario
from tracciabilita import CARTELLA_TRACCIABILITA, RegistroLotti, carica_lotti
from ui import avviso_scadenze, menu_principale, pulisci_schermo


def main() -> None:
    Path(CARTELLA_MATERIE).mkdir(exist_ok=True)
    registro_materie = carica_materie(CARTELLA_MATERIE)
    Path(CARTELLA_RICETTE).mkdir(exist_ok=True)
    ricettario:Ricettario = carica_ricettario()
    Path(CARTELLA_TRACCIABILITA).mkdir(exist_ok=True)
    registro_lotti:RegistroLotti = carica_lotti()
    avviso_scadenze(registro_lotti)
    menu_principale(ricettario,registro_lotti,registro_materie)
    pulisci_schermo()


if __name__ == "__main__":
    main()
