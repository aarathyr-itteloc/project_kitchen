from ricettario import Ricettario, carica_ricettario
from tracciabilita import RegistroLotti, carica_lotti
from ui import menu_principale


def main() -> None:
    ricettario:Ricettario = carica_ricettario()
    registro_lotti:RegistroLotti = carica_lotti()
    menu_principale(ricettario,registro_lotti)


if __name__ == "__main__":
    main()
