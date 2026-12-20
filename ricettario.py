import json
import os
from pathlib import Path

from ricetta import *
from testo import chiave, slug

CARTELLA_RICETTE = "ricette"

class Ricettario:
    def __init__(self) -> None:
        self.ricette:dict[Portata, dict[str,Ricetta]] = {p: {} for p in Portata}  #inizializza dict per Portate

    def aggiungi(self, ricetta: Ricetta) -> None:
        portata = self.ricette[ricetta.tipo]
        if ricetta.titolo in portata:
            raise ValueError(f"ricetta già presente: {ricetta.titolo}")
        portata[ricetta.titolo] = ricetta

    def cerca(self, titolo: str) -> Ricetta | None:
        for portata in self.ricette.values():
            if titolo in portata:
                return portata[titolo]
        return None

    def cerca_parziale(self, testo: str) -> list[Ricetta]:
        """Ricette il cui titolo o uno degli ingredienti contiene il testo."""
        cercata = chiave(testo)
        if not cercata:
            return []
        trovate = [
            ricetta
            for portata in self.ricette.values()
            for ricetta in portata.values()
            if cercata in chiave(ricetta.titolo)
            or any(cercata in chiave(nome) for nome in ricetta.ingredienti)
        ]
        return sorted(trovate, key=lambda r: r.titolo.casefold())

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

def nome_file(ricetta: Ricetta) -> str:
    return f"{ricetta.tipo.value}-{slug(ricetta.titolo, 'ricetta')}.json"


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
