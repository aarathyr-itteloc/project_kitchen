from ricettario import Ricettario, carica_ricettario
from tracciabilita import RegistroLotti, carica_lotti
from ui import menu_principale, pulisci_schermo


def main() -> None:
    ricettario:Ricettario = carica_ricettario()
    registro_lotti:RegistroLotti = carica_lotti()
    menu_principale(ricettario,registro_lotti)
    pulisci_schermo()


if __name__ == "__main__":
    main()
