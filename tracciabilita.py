import json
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
