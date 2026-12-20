import math
import os
import subprocess
from collections.abc import Callable
from datetime import date, datetime
from functools import partial

from materie_prime import MateriaPrima, RegistroMaterie
from ricetta import Ingrediente, Portata, Ricetta
from ricettario import CARTELLA_RICETTE, Ricettario, salva_ricetta
from tracciabilita import Lotto, RegistroLotti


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

def leggi_data(prompt: str, predefinita: date | None = None) -> date:
    while True:
        testo = input(prompt).strip()
        if not testo and predefinita is not None:
            return predefinita
        for formato in ("%d/%m/%Y", "%Y-%m-%d"):
            try:
                return datetime.strptime(testo, formato).date()
            except ValueError:
                pass
        print("Data non valida (es. 05/12/2026).")


def descrivi_materia(m: MateriaPrima, oggi: date | None = None) -> str:
    oggi = oggi or date.today()
    stato = "SCADUTA" if m.scaduta(oggi) else f"scade il {m.scadenza:%d/%m/%Y}"
    return (
        f"{m.codice} | {m.ingrediente} | {m.fornitore} | "
        f"lotto forn. {m.lotto_fornitore} | ricevuta {m.data_ricezione:%d/%m/%Y} | {stato}"
    )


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
    testo = leggi_testo("Titolo o ingrediente: ")
    ricette = ricettario.cerca_parziale(testo)
    pulisci_schermo()
    if not ricette:
        print("Ricetta non trovata.")
    elif len(ricette) == 1:
        print(ricette[0])
    else:
        print(f"Trovate {len(ricette)} ricette:")
        for i, ricetta in enumerate(ricette, start=1):
            print(f"{i}. {ricetta.titolo} ({ricetta.tipo.value})")
        scelta = leggi_intero(
            "Quale ricetta (0 per annullare)? ",
            minimo=0,
            massimo=len(ricette),
        )
        if scelta != 0:
            print()
            print(ricette[scelta - 1])
    pausa()


def visualizza_per_portata(ricettario: Ricettario) -> None:
    pulisci_schermo()
    tipo = scegli_portata()
    ricette = ricettario.per_portata(tipo)
    pulisci_schermo()
    if not ricette:
        print(f"Nessuna ricetta tra i {tipo.value}.")
        pausa()
        return
    for ricetta in ricette:
        print(f"- {ricetta.titolo}")
    pausa()


def adatta_ricetta(ricettario: Ricettario) -> None:
    pulisci_schermo()
    titolo = leggi_testo("Titolo: ")
    ricetta = ricettario.cerca(titolo)
    pulisci_schermo()
    if ricetta is None:
        print("Ricetta non trovata.")
        pausa()
        return
    n = leggi_intero(f"Per quante persone (ora {ricetta.persone})? ")
    pulisci_schermo()
    print(ricetta.adatta_a_npersone(n))
    pausa()


def crea_ricetta(ricettario: Ricettario) -> None:
    pulisci_schermo()
    titolo = leggi_testo("Titolo: ")
    pulisci_schermo()
    tipo = scegli_portata()
    pulisci_schermo()
    if any(r.titolo == titolo for r in ricettario.per_portata(tipo)):
        print(f"Esiste già '{titolo}' tra i {tipo.value}.")
        pausa()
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
        pausa()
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


def descrivi_lotto(lotto: Lotto, oggi: date | None = None) -> str:
    oggi = oggi or date.today()
    if lotto.data_consumo is not None:
        stato = f"consumato il {lotto.data_consumo:%d/%m/%Y %H:%M}"
    else:
        giorni = (lotto.scadenza - oggi).days
        if giorni < 0:
            stato = f"scaduto da {-giorni} g"
        elif giorni == 0:
            stato = "scade oggi"
        else:
            stato = f"scade tra {giorni} g"
    return (
        f"{lotto.numero} | {lotto.ricetta} | "
        f"creato {lotto.data_creazione:%d/%m/%Y %H:%M} | "
        f"scadenza {lotto.scadenza:%d/%m/%Y} ({stato})"
    )


def mostra_lotti(lotti: list[Lotto], se_vuoto: str) -> None:
    if not lotti:
        print(se_vuoto)
    for lotto in lotti:
        print(f"- {descrivi_lotto(lotto)}")
    pausa()


def crea_nuovo_lotto(
    ricettario: Ricettario,
    registro_lotti: RegistroLotti,
    registro_materie: RegistroMaterie,
) -> None:
    pulisci_schermo()
    titolo = leggi_testo("Ricetta: ")
    ricetta = ricettario.cerca(titolo)
    if ricetta is None:
        print("Ricetta non trovata.")
        pausa()
        return

    senza_scorte = [
        nome for nome in ricetta.ingredienti
        if not registro_materie.disponibili_per(nome)
    ]
    if senza_scorte:
        print("Mancano materie prime registrate (e non scadute) per:")
        for nome in senza_scorte:
            print(f"  - {nome}")
        print("Registra prima l'arrivo dal menu Materie prime.")
        pausa()
        return

    materie: dict[str, MateriaPrima] = {}
    for nome in ricetta.ingredienti:
        disponibili = registro_materie.disponibili_per(nome)
        if len(disponibili) == 1:
            materie[nome] = disponibili[0]
            print(f"{nome}: {descrivi_materia(disponibili[0])}")
            continue
        print(f"\n{nome}:")
        for i, materia in enumerate(disponibili, start=1):
            print(f"  {i}. {descrivi_materia(materia)}")
        scelta = leggi_intero(
            "Quale è stata usata (0 per annullare)? ",
            minimo=0,
            massimo=len(disponibili),
        )
        if scelta == 0:
            return
        materie[nome] = disponibili[scelta - 1]

    giorni = leggi_intero("\nGiorni di conservazione: ")
    if not conferma("Creare il lotto con queste materie prime?"):
        print("Operazione annullata.")
        pausa()
        return

    try:
        lotto = registro_lotti.registra_lotto(ricetta, giorni, materie)
    except (ValueError, OSError) as e:
        print(f"Impossibile creare il lotto: {e}")
    else:
        print(f"Lotto creato:\n{descrivi_lotto(lotto)}")
    pausa()


def cerca_lotti(registro_lotti: RegistroLotti) -> None:
    pulisci_schermo()
    titolo = leggi_testo("Preparazione: ")
    pulisci_schermo()
    mostra_lotti(registro_lotti.lotti_di(titolo), f"Nessun lotto per '{titolo}'.")


def avviso_scadenze(registro_lotti: RegistroLotti, oggi: date | None = None) -> bool:
    scaduti = registro_lotti.scaduti(oggi)
    in_scadenza = registro_lotti.in_scadenza(1, oggi)
    if not scaduti and not in_scadenza:
        return False
    print("=== Avvisi scadenze ===")
    if scaduti:
        print(f"Lotti scaduti ({len(scaduti)}):")
        for lotto in scaduti:
            print(f"  - {descrivi_lotto(lotto, oggi)}")
    if in_scadenza:
        print(f"Lotti in scadenza oggi o domani ({len(in_scadenza)}):")
        for lotto in in_scadenza:
            print(f"  - {descrivi_lotto(lotto, oggi)}")
    pausa()
    return True


def visualizza_lotti_scaduti(registro_lotti: RegistroLotti) -> None:
    pulisci_schermo()
    mostra_lotti(registro_lotti.scaduti(), "Nessun lotto scaduto.")


def visualizza_lotti_scadenza(registro_lotti: RegistroLotti) -> None:
    pulisci_schermo()
    giorni = leggi_intero("Entro quanti giorni (es. 3)? ")
    pulisci_schermo()
    mostra_lotti(
        registro_lotti.in_scadenza(giorni),
        f"Nessun lotto in scadenza nei prossimi {giorni} giorni.",
    )

def consuma_lotto(registro_lotti: RegistroLotti) -> None:
    pulisci_schermo()
    lotti = registro_lotti.disponibili()
    if not lotti:
        print("Nessun lotto disponibile.")
        pausa()
        return

    for i, lotto in enumerate(lotti, start=1):
        print(f"{i}. {descrivi_lotto(lotto)}")
    scelta = leggi_intero(
        "Numero del lotto consumato (0 per annullare): ",
        minimo=0,
        massimo=len(lotti),
    )
    if scelta == 0:
        return

    lotto = lotti[scelta - 1]
    if not conferma(f"Segnare come consumato il lotto {lotto.numero}?"):
        print("Operazione annullata.")
        pausa()
        return

    try:
        registro_lotti.consuma(lotto.numero)
    except (ValueError, OSError) as e:
        print(f"Impossibile registrare il consumo: {e}")
    else:
        print(f"Lotto {lotto.numero} consumato. Resta nello storico.")
    pausa()

def visualizza_lotti_consumati(registro_lotti: RegistroLotti) -> None:
    pulisci_schermo()
    mostra_lotti(registro_lotti.consumati(), "Nessun lotto consumato.")

def mostra_tutti_lotti(registro_lotti: RegistroLotti) -> None:
    pulisci_schermo()
    lotti = registro_lotti.per_scadenza()
    if lotti:
        print(f"Lotti nel registro: {len(lotti)}\n")
    mostra_lotti(lotti, "Nessun lotto nel registro.")

def registra_arrivo_materia(registro_materie: RegistroMaterie) -> None:
    pulisci_schermo()
    ingrediente = leggi_testo("Ingrediente: ")
    fornitore = leggi_testo("Fornitore: ")
    lotto_fornitore = leggi_testo("Lotto del fornitore: ")
    ricezione = leggi_data("Data di ricezione (invio per oggi): ", date.today())
    scadenza = leggi_data("Scadenza (GG/MM/AAAA): ")
    try:
        materia = registro_materie.registra(
            ingrediente, fornitore, lotto_fornitore, ricezione, scadenza
        )
    except (ValueError, OSError) as e:
        print(f"Impossibile registrare: {e}")
    else:
        print(f"Registrata:\n{descrivi_materia(materia)}")
    pausa()


def mostra_materie_prime(registro_materie: RegistroMaterie) -> None:
    pulisci_schermo()
    materie = registro_materie.tutte()
    if not materie:
        print("Nessuna materia prima registrata.")
    for materia in materie:
        print(f"- {descrivi_materia(materia)}")
    pausa()


def rintraccia_da_fornitore(
    registro_materie: RegistroMaterie, registro_lotti: RegistroLotti
) -> None:
    pulisci_schermo()
    codice = leggi_testo("Lotto del fornitore: ")
    materie = registro_materie.per_lotto_fornitore(codice)
    if not materie:
        print(f"Nessuna materia prima con lotto fornitore '{codice}'.")
        pausa()
        return
    for materia in materie:
        print(descrivi_materia(materia))
        lotti = registro_lotti.lotti_con_materia(materia.codice)
        if not lotti:
            print("  Non usata in nessun lotto di produzione.")
        for lotto in lotti:
            print(f"  - {descrivi_lotto(lotto)}")
        print()
    pausa()

def mostra_provenienza_lotto(
    registro_lotti: RegistroLotti, registro_materie: RegistroMaterie
) -> None:
    pulisci_schermo()
    lotti = registro_lotti.per_scadenza()
    if not lotti:
        print("Nessun lotto nel registro.")
        pausa()
        return
    for i, lotto in enumerate(lotti, start=1):
        print(f"{i}. {descrivi_lotto(lotto)}")
    scelta = leggi_intero("Quale lotto (0 per annullare)? ", minimo=0, massimo=len(lotti))
    if scelta == 0:
        return

    lotto = lotti[scelta - 1]
    pulisci_schermo()
    print(descrivi_lotto(lotto))
    if not lotto.materie_prime:
        print("Nessuna materia prima registrata (lotto precedente al collegamento).")
    for ingrediente, codice in lotto.materie_prime.items():
        materia = registro_materie.trova(codice)
        dettaglio = descrivi_materia(materia) if materia else f"{codice} (non trovata)"
        print(f"  - {ingrediente}: {dettaglio}")
    pausa()

def pausa() -> None:
    try:
        input("Premi Invio per continuare...")
    except (EOFError, KeyboardInterrupt):
        print()


def esegui_menu(
    titolo: str,
    voci: dict[str, tuple[str, Callable[[], None]]],
    uscita: str,
) -> None:
    while True:
        pulisci_schermo()
        print(f"=== {titolo} ===")
        for tasto, (descrizione, _) in voci.items():
            print(f"{tasto}. {descrizione}")
        print(f"0. {uscita}")
        try:
            scelta = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if scelta == "0":
            break
        voce = voci.get(scelta)
        if voce is None:
            print("Scelta non valida.")
            pausa()
            continue
        try:
            voce[1]()
        except KeyboardInterrupt:
            print("\nOperazione annullata.")
            pausa()


def menu_ricettario(ricettario: Ricettario) -> None:
    voci = {
        "1": ("Crea una nuova ricetta", partial(crea_ricetta, ricettario)),
        "2": ("Cerca una ricetta", partial(cerca_ricetta, ricettario)),
        "3": ("Visualizza per portata", partial(visualizza_per_portata, ricettario)),
        "4": ("Adatta una ricetta a n persone", partial(adatta_ricetta, ricettario)),
    }
    esegui_menu("Ricettario", voci, "Indietro")


def menu_tracciabilita(ricettario: Ricettario, registro_lotti: RegistroLotti, registro_materie: RegistroMaterie) -> None:
    voci = {
        "1": ("Crea nuovo lotto", partial(crea_nuovo_lotto, ricettario, registro_lotti, registro_materie)),
        "2": ("Mostra tutti i lotti", partial(mostra_tutti_lotti, registro_lotti)),
        "3": ("Cerca tutti i lotti di una preparazione", partial(cerca_lotti, registro_lotti)),
        "4": ("Visualizza lotti scaduti", partial(visualizza_lotti_scaduti, registro_lotti)),
        "5": ("Visualizza lotti in scadenza", partial(visualizza_lotti_scadenza, registro_lotti)),
        "6": ("Consuma un lotto", partial(consuma_lotto, registro_lotti)),
        "7": ("Storico lotti consumati", partial(visualizza_lotti_consumati, registro_lotti)),
        "8": ("Provenienza di un lotto", partial(mostra_provenienza_lotto, registro_lotti, registro_materie)),
        }
    esegui_menu("Tracciabilità", voci, "Indietro")

def menu_materie_prime(
    registro_materie: RegistroMaterie, registro_lotti: RegistroLotti
) -> None:
    voci = {
        "1": ("Registra arrivo materia prima", partial(registra_arrivo_materia, registro_materie)),
        "2": ("Mostra materie prime", partial(mostra_materie_prime, registro_materie)),
        "3": ("Rintraccia lotti da lotto fornitore", partial(rintraccia_da_fornitore, registro_materie, registro_lotti)),
    }
    esegui_menu("Materie prime", voci, "Indietro")

def menu_principale(
    ricettario: Ricettario,
    registro_lotti: RegistroLotti,
    registro_materie: RegistroMaterie,
) -> None:
    voci = {
        "1": ("Menu ricettario", partial(menu_ricettario, ricettario)),
        "2": ("Menu tracciabilità", partial(menu_tracciabilita, ricettario, registro_lotti, registro_materie)),
        "3": ("Menu materie prime", partial(menu_materie_prime, registro_materie, registro_lotti)),
    }
    esegui_menu("Menu principale", voci, "Esci")
