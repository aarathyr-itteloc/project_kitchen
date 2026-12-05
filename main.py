from ricettario import carica_ricettario
from ui import avvia


def main() -> None:
    ricettario = carica_ricettario()
    avvia(ricettario)


if __name__ == "__main__":
    main()
