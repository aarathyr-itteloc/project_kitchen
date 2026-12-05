import json
import os
import re
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path

from ricetta import Ricetta

CARTELLA_TRACCIABILITA = "tracciabilita"


class Lotto:
    def __init__(
        self,
        numero: str,
        scadenza: date,
        ricetta: str,
        data_creazione: datetime | None = None,
    ) -> None:
        self.numero: str = numero
        self.scadenza: date = scadenza
        self.ricetta: str = ricetta
        self.data_creazione: datetime = data_creazione or datetime.now()

    @classmethod
    def da_dict(cls, dati: dict) -> "Lotto":
        try:
            lotto = cls(
                numero=dati["numero"],
                scadenza=date.fromisoformat(dati["scadenza"]),
                ricetta=dati["ricetta"],
                data_creazione=datetime.fromisoformat(dati["data_creazione"]),
            )
        except (KeyError, TypeError) as e:
            raise ValueError(f"lotto non valido: {e!r}") from e
        if lotto.scadenza < lotto.data_creazione.date():
            raise ValueError(f"lotto {lotto.numero}: scadenza precedente alla creazione")
        return lotto

    def a_dict(self) -> dict:
        return {
            "numero": self.numero,
            "ricetta": self.ricetta,
            "data_creazione": self.data_creazione.isoformat(timespec="seconds"),
            "scadenza": self.scadenza.isoformat(),
        }


class RegistroLotti:
    def __init__(self) -> None:
        self.registro: list[Lotto] = []

    def aggiungi(self, lotto: Lotto) -> None:
        if any(l.numero == lotto.numero for l in self.registro):
            raise ValueError(f"numero lotto duplicato: {lotto.numero}")
        self.registro.append(lotto)

    def aggiungi_lotto(self, ricetta: Ricetta, giorni: int) -> Lotto:
        lotto = Lotto(
            genera_numero_lotto(ricetta),
            genera_scadenza(giorni),
            ricetta.titolo,
        )
        self.aggiungi(lotto)
        return lotto

    def registra_lotto(
        self,
        ricetta: Ricetta,
        giorni: int,
        cartella: str | Path = CARTELLA_TRACCIABILITA,
    ) -> Lotto:
        lotto = Lotto(
            genera_numero_lotto(ricetta),
            genera_scadenza(giorni),
            ricetta.titolo,
        )
        if any(l.numero == lotto.numero for l in self.registro):
            raise ValueError(f"numero lotto duplicato: {lotto.numero}")
        salva_lotto(lotto, cartella)
        self.registro.append(lotto)
        return lotto

    def lotti_di(self, ricetta: str) -> list[Lotto]:
        chiave = ricetta.strip().casefold()
        trovati = [l for l in self.registro if chiave in l.ricetta.casefold()]
        return sorted(trovati, key=lambda l: l.data_creazione, reverse=True)

    def scaduti(self, oggi: date | None = None) -> list[Lotto]:
        oggi = oggi or date.today()
        trovati = [l for l in self.registro if l.scadenza < oggi]
        return sorted(trovati, key=lambda l: l.scadenza)

    def in_scadenza(self, giorni: int, oggi: date | None = None) -> list[Lotto]:
        oggi = oggi or date.today()
        limite = oggi + timedelta(days=giorni)
        trovati = [l for l in self.registro if oggi <= l.scadenza <= limite]
        return sorted(trovati, key=lambda l: l.scadenza)

    def rimuovi(
            self,
            numero: str,
            cartella: str | Path = CARTELLA_TRACCIABILITA,
        ) -> Lotto:
            lotto = next((l for l in self.registro if l.numero == numero), None)
            if lotto is None:
                raise ValueError(f"lotto non trovato: {numero}")
            (Path(cartella) / nome_file_lotto(lotto)).unlink()
            self.registro.remove(lotto)
            return lotto

    def per_scadenza(self) -> list[Lotto]:
            return sorted(self.registro, key=lambda l: l.scadenza)

def genera_numero_lotto(ricetta: Ricetta) -> str:
    adesso = datetime.now()
    timestamp = adesso.strftime("%d%m%Y%H%M%S")
    return f"{ricetta.titolo}{timestamp}"


def genera_scadenza(giorni: int) -> date:
    return date.today() + timedelta(days=giorni)

def carica_lotti(cartella: str | Path = CARTELLA_TRACCIABILITA) -> RegistroLotti:
    percorso = Path(cartella)
    if not percorso.is_dir():
        raise FileNotFoundError(f"cartella non trovata: {percorso}")

    registro = RegistroLotti()
    for file in sorted(percorso.glob("*.json")):
        try:
            with open(file, encoding="utf-8") as f:
                dati = json.load(f)
            registro.aggiungi(Lotto.da_dict(dati))
        except ValueError as e:
            raise ValueError(f"{file.name}: {e}") from e

    registro.registro.sort(key=lambda lotto: lotto.data_creazione)
    return registro

def _slug(testo: str) -> str:
    senza_accenti = (
        unicodedata.normalize("NFKD", testo).encode("ascii", "ignore").decode("ascii")
    )
    slug = re.sub(r"[^a-z0-9]+", "-", senza_accenti.lower()).strip("-")
    return slug or "ricetta"

def nome_file_lotto(lotto: Lotto) -> str:
    return f"{_slug(lotto.numero)}.json"


def salva_lotto(lotto: Lotto, cartella: str | Path = CARTELLA_TRACCIABILITA) -> Path:
    cartella = Path(cartella)
    cartella.mkdir(parents=True, exist_ok=True)
    percorso = cartella / nome_file_lotto(lotto)
    if percorso.exists():
        raise FileExistsError(f"il lotto esiste già: {percorso}")

    temporaneo = percorso.with_name(percorso.name + ".tmp")
    with open(temporaneo, "w", encoding="utf-8") as f:
        json.dump(lotto.a_dict(), f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(temporaneo, percorso)
    return percorso
