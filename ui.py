import math
import os
import subprocess
from collections.abc import Callable

from ricetta import Ingrediente, Portata, Ricetta
from ricettario import CARTELLA_RICETTE, Ricettario, salva_ricetta
from tracciabilita import CARTELLA_TRACCIABILITA, RegistroLotti


def pulisci_schermo():
    if os.name == 'nt':
        subprocess.run(['cmd', '/c', 'cls'], check=False)
    else:
        subprocess.run(['clear'], check=False)


def leggi_testo(prompt: str) -> str:
    while True:
        testo = input(prompt).strip()
        if testo:
            return testo
        print("Inserisci un valore.")


def leggi_intero(prompt: str, minimo: int = 1, massimo: int | None = None) -> int:
    while True:
        try:
            valore = int(input(prompt))
        except ValueError:
            print("Inserisci un numero intero.")
            continue
        if valore < minimo or (massimo is not None and valore > massimo):
            print("Valore fuori dall'intervallo consentito.")
            continue
        return valore

def leggi_decimale(prompt: str) -> float:
    while True:
        testo = input(prompt).strip().replace(",", ".")
        try:
            valore = float(testo)
        except ValueError:
            print("Inserisci un numero (es. 200 oppure 1,5).")
            continue
        if not math.isfinite(valore) or valore <= 0:
            print("Il valore deve essere maggiore di zero.")
            continue
        return valore


def conferma(prompt: str) -> bool:
    while True:
        risposta = input(f"{prompt} [s/n] ").strip().lower()
        if risposta in ("s", "si", "sì"):
            return True
        if risposta in ("n", "no"):
            return False
        print("Rispondi con s oppure n.")

def scegli_portata() -> Portata:
    portate = list(Portata)
    for i, portata in enumerate(portate, start=1):
        print(f"  {i}. {portata.value}")
    scelta = leggi_intero("Portata: ", minimo=1, massimo=len(portate))
    return portate[scelta - 1]


def cerca_ricetta(ricettario: Ricettario) -> None:
    pulisci_schermo()
    titolo = leggi_testo("Titolo: ")
    ricetta = ricettario.cerca(titolo)
    pulisci_schermo()
    if ricetta is None:
        print("Ricetta non trovata.")
        input("Premi Invio per continuare...")
    else:
        print(ricetta)
        input("Premi Invio per continuare...")


def visualizza_per_portata(ricettario: Ricettario) -> None:
    pulisci_schermo()
    tipo = scegli_portata()
    ricette = ricettario.per_portata(tipo)
    pulisci_schermo()
    if not ricette:
        print(f"Nessuna ricetta tra i {tipo.value}.")
        input("Premi Invio per continuare...")
        return
    for ricetta in ricette:
        print(f"- {ricetta.titolo}")
    input("Premi Invio per continuare...")


def adatta_ricetta(ricettario: Ricettario) -> None:
    pulisci_schermo()
    titolo = leggi_testo("Titolo: ")
    ricetta = ricettario.cerca(titolo)
    pulisci_schermo()
    if ricetta is None:
        print("Ricetta non trovata.")
        input("Premi Invio per continuare...")
        return
    n = leggi_intero(f"Per quante persone (ora {ricetta.persone})? ")
    pulisci_schermo()
    print(ricetta.adatta_a_npersone(n))
    input("Premi Invio per continuare...")


def crea_ricetta(ricettario: Ricettario) -> None:
    pulisci_schermo()
    titolo = leggi_testo("Titolo: ")
    pulisci_schermo()
    tipo = scegli_portata()
    pulisci_schermo()
    if any(r.titolo == titolo for r in ricettario.per_portata(tipo)):
        print(f"Esiste già '{titolo}' tra i {tipo.value}.")
        input("Premi Invio per continuare...")
        return
    persone = leggi_intero("Per quante persone: ")
    pulisci_schermo()
    ingredienti: dict[str, Ingrediente] = {}
    print("Ingredienti (invio sul nome per finire):")
    while True:
        nome = input("  Nome: ").strip()
        if not nome:
            if ingredienti:
                break
            print("  Serve almeno un ingrediente.")
            continue
        if nome in ingredienti:
            print("  Già inserito.")
            continue
        quantita = leggi_decimale("  Quantità: ")
        unita = input("  Unità (invio per nessuna, es. g, ml): ").strip()
        ingredienti[nome] = Ingrediente(quantita, unita)
    pulisci_schermo()
    procedimento: list[str] = []
    print("Procedimento (invio su riga vuota per finire):")
    while True:
        passo = input(f"  Passo {len(procedimento) + 1}: ").strip()
        if not passo:
            if procedimento:
                break
            print("  Serve almeno un passo.")
            continue
        procedimento.append(passo)
    pulisci_schermo()
    ricetta = Ricetta(titolo, tipo, persone, ingredienti, procedimento)
    print()
    print(ricetta)
    if not conferma("Salvare la ricetta?"):
        print("Ricetta scartata.")
        input("Premi Invio per continuare...")
        return

    try:
        percorso = salva_ricetta(ricetta, CARTELLA_RICETTE)
    except OSError as e:
        print(f"Impossibile salvare: {e}")
        input("Premi Invio per continuare...")
        return
    ricettario.aggiungi(ricetta)
    print(f"Ricetta salvata in {percorso}")
    input("Premi Invio per continuare...")

def crea_nuovo_lotto():
    pass

def cerca_lotti():
    pass

def visualizza_lotti_scaduti():
    pass

def visualizza_lotti_scadenza():
    pass

VOCI_TRACCIABILITA: dict[str, tuple[str, Callable]]={
    "1": ("Crea nuovo lotto", crea_nuovo_lotto),
    "2": ("Cerca tutti i lotti di una preparazione", cerca_lotti),
    "3": ("Visualizza lotti scaduti", visualizza_lotti_scaduti),
    "4": ("visualizza lotti in scadenza", visualizza_lotti_scadenza),
}

def menu_tracciabilita(registro_lotti:RegistroLotti):
    pass

VOCI_RICETTARIO: dict[str, tuple[str, Callable[[Ricettario], None]]] = {
    "1": ("Crea una nuova ricetta", crea_ricetta),
    "2": ("Cerca una ricetta", cerca_ricetta),
    "3": ("Visualizza per portata", visualizza_per_portata),
    "4": ("Adatta una ricetta a n persone", adatta_ricetta),
}


def menu_ricettario(ricettario: Ricettario) -> None:
    while True:
        pulisci_schermo()
        print("\n=== Ricettario ===")
        for chiave, (descrizione, _) in VOCI_RICETTARIO.items():
            print(f"{chiave}. {descrizione}")
        print("0. Indietro")
        try:
            scelta = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if scelta == "0":
            break
        voce = VOCI_RICETTARIO.get(scelta)
        if voce is None:
            print("Scelta non valida.")
            continue
        try:
            voce[1](ricettario)
        except KeyboardInterrupt:
            print("\nOperazione annullata.")


VOCI_MENU_PRINCIPALE: dict[str, tuple[str, Callable]] = {
    "1": ("Menu ricettario", menu_ricettario),
    "2": ("Menu tracciabilita", menu_tracciabilita),
}

def menu_principale(ricettario: Ricettario, registro_lotti:RegistroLotti) -> None:
    while True:
        pulisci_schermo()
        print("\n=== Menu principale ===")
        for chiave, (descrizione, _) in VOCI_MENU_PRINCIPALE.items():
            print(f"{chiave}. {descrizione}")
        print("0. Esci")
        try:
            scelta = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if scelta == "0":
            break
        voce = VOCI_MENU_PRINCIPALE.get(scelta)
        if voce is None:
            print("Scelta non valida.")
            continue
        argument=""
        if scelta==1:
            argument="ricettario"
        if scelta==2:
            argument="registro_lotti"
        try:
            voce[1](argument)
        except KeyboardInterrupt:
            print("\nOperazione annullata.")
