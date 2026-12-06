import json
import os
from datetime import date
from pathlib import Path

from testo import chiave, slug

CARTELLA_MATERIE = "materie_prime"


class MateriaPrima:
    def __init__(
        self,
        codice: str,
        ingrediente: str,
        fornitore: str,
        lotto_fornitore: str,
        data_ricezione: date,
        scadenza: date,
    ) -> None:
        campi = {
            "codice": codice,
            "ingrediente": ingrediente,
            "fornitore": fornitore,
            "lotto_fornitore": lotto_fornitore,
        }
        for nome, valore in campi.items():
            if not valore.strip():
                raise ValueError(f"{nome} vuoto")
        if scadenza < data_ricezione:
            raise ValueError(f"{codice}: scadenza precedente alla ricezione")
        self.codice = codice.strip()
        self.ingrediente = ingrediente.strip()
        self.fornitore = fornitore.strip()
        self.lotto_fornitore = lotto_fornitore.strip()
        self.data_ricezione = data_ricezione
        self.scadenza = scadenza

    def scaduta(self, oggi: date | None = None) -> bool:
        return self.scadenza < (oggi or date.today())

    @classmethod
    def da_dict(cls, dati: dict) -> "MateriaPrima":
        try:
            return cls(
                codice=dati["codice"],
                ingrediente=dati["ingrediente"],
                fornitore=dati["fornitore"],
                lotto_fornitore=dati["lotto_fornitore"],
                data_ricezione=date.fromisoformat(dati["data_ricezione"]),
                scadenza=date.fromisoformat(dati["scadenza"]),
            )
        except (KeyError, TypeError, AttributeError) as e:
            raise ValueError(f"materia prima non valida: {e!r}") from e

    def a_dict(self) -> dict:
        return {
            "codice": self.codice,
            "ingrediente": self.ingrediente,
            "fornitore": self.fornitore,
            "lotto_fornitore": self.lotto_fornitore,
            "data_ricezione": self.data_ricezione.isoformat(),
            "scadenza": self.scadenza.isoformat(),
        }


class RegistroMaterie:
    def __init__(self) -> None:
        self.materie: list[MateriaPrima] = []

    def aggiungi(self, materia: MateriaPrima) -> None:
        if any(m.codice == materia.codice for m in self.materie):
            raise ValueError(f"codice materia prima duplicato: {materia.codice}")
        self.materie.append(materia)

    def registra(
        self,
        ingrediente: str,
        fornitore: str,
        lotto_fornitore: str,
        data_ricezione: date,
        scadenza: date,
        cartella: str | Path = CARTELLA_MATERIE,
    ) -> MateriaPrima:
        codice = genera_codice(
            ingrediente, data_ricezione, {m.codice for m in self.materie}
        )
        materia = MateriaPrima(
            codice, ingrediente, fornitore, lotto_fornitore, data_ricezione, scadenza
        )
        salva_materia(materia, cartella)
        self.aggiungi(materia)
        return materia

    def trova(self, codice: str) -> MateriaPrima | None:
        return next((m for m in self.materie if m.codice == codice), None)

    def disponibili_per(
        self, ingrediente: str, oggi: date | None = None
    ) -> list[MateriaPrima]:
        oggi = oggi or date.today()
        k = chiave(ingrediente)
        trovate = [
            m for m in self.materie
            if chiave(m.ingrediente) == k and not m.scaduta(oggi)
        ]
        return sorted(trovate, key=lambda m: m.scadenza)

    def per_lotto_fornitore(self, lotto_fornitore: str) -> list[MateriaPrima]:
        k = chiave(lotto_fornitore)
        trovate = [m for m in self.materie if chiave(m.lotto_fornitore) == k]
        return sorted(trovate, key=lambda m: m.data_ricezione, reverse=True)

    def tutte(self) -> list[MateriaPrima]:
        return sorted(self.materie, key=lambda m: m.data_ricezione, reverse=True)


def genera_codice(ingrediente: str, data_ricezione: date, esistenti: set[str]) -> str:
    base = f"MP-{slug(ingrediente, 'ingrediente')}-{data_ricezione:%d%m%Y}"
    n = 1
    while f"{base}-{n}" in esistenti:
        n += 1
    return f"{base}-{n}"


def nome_file_materia(materia: MateriaPrima) -> str:
    return f"{slug(materia.codice)}.json"


def salva_materia(
    materia: MateriaPrima,
    cartella: str | Path = CARTELLA_MATERIE,
    sovrascrivi: bool = False,
) -> Path:
    cartella = Path(cartella)
    cartella.mkdir(parents=True, exist_ok=True)
    percorso = cartella / nome_file_materia(materia)
    if percorso.exists() and not sovrascrivi:
        raise FileExistsError(f"la materia prima esiste già: {percorso}")

    temporaneo = percorso.with_name(percorso.name + ".tmp")
    with open(temporaneo, "w", encoding="utf-8") as f:
        json.dump(materia.a_dict(), f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(temporaneo, percorso)
    return percorso


def carica_materie(cartella: str | Path = CARTELLA_MATERIE) -> RegistroMaterie:
    percorso = Path(cartella)
    if not percorso.is_dir():
        raise FileNotFoundError(f"cartella non trovata: {percorso}")

    registro = RegistroMaterie()
    for file in sorted(percorso.glob("*.json")):
        try:
            with open(file, encoding="utf-8") as f:
                dati = json.load(f)
            registro.aggiungi(MateriaPrima.da_dict(dati))
        except ValueError as e:
            raise ValueError(f"{file.name}: {e}") from e
    return registro
