import json
import os
import re
import unicodedata
from pathlib import Path

from ricetta import *

CARTELLA_RICETTE = "ricette"

class Ricettario:
    def __init__(self) -> None:
        self.ricette:dict[Portata, dict[str,Ricetta]] = {p: {} for p in Portata}  #inizializza dict per Portate

    def aggiungi(self, ricetta: Ricetta) -> None:
        self.ricette[ricetta.tipo][ricetta.titolo]=ricetta  #duplicati?

    def cerca(self, titolo: str) -> Ricetta | None:
        for portata in self.ricette.values():
            if titolo in portata:
                return portata[titolo]
        return None

    def per_portata(self, tipo: Portata) -> list[Ricetta]:
        return sorted(self.ricette[tipo].values(), key=lambda r: r.titolo.casefold())

def carica_ricettario(cartella: str | Path = CARTELLA_RICETTE) -> Ricettario:
    percorso = Path(cartella)
    if not percorso.is_dir():
        raise FileNotFoundError(f"cartella non trovata: {percorso}")

    ricettario = Ricettario()
    for file in sorted(percorso.glob("*.json")):
        try:
            with open(file, encoding="utf-8") as f:
                dati = json.load(f)
            ricetta = Ricetta.da_dict(dati)
        except ValueError as e:
            raise ValueError(f"{file.name}: {e}") from e
        ricettario.aggiungi(ricetta)
    return ricettario

def _slug(testo: str) -> str:
    senza_accenti = (
        unicodedata.normalize("NFKD", testo).encode("ascii", "ignore").decode("ascii")
    )
    slug = re.sub(r"[^a-z0-9]+", "-", senza_accenti.lower()).strip("-")
    return slug or "ricetta"


def nome_file(ricetta: Ricetta) -> str:
    return f"{ricetta.tipo.value}-{_slug(ricetta.titolo)}.json"


def salva_ricetta(
    ricetta: Ricetta,
    cartella: str | Path = CARTELLA_RICETTE,
    sovrascrivi: bool = False,
) -> Path:
    cartella = Path(cartella)
    cartella.mkdir(parents=True, exist_ok=True)
    percorso = cartella / nome_file(ricetta)
    if percorso.exists() and not sovrascrivi:
        raise FileExistsError(f"il file esiste già: {percorso}")

    temporaneo = percorso.with_name(percorso.name + ".tmp")
    with open(temporaneo, "w", encoding="utf-8") as f:
        json.dump(ricetta.a_dict(), f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(temporaneo, percorso)
    return percorso
