import json
import os
import re
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path

from materie_prime import MateriaPrima
from ricetta import Ricetta
from testo import chiave

CARTELLA_TRACCIABILITA = "tracciabilita"


class Lotto:
    def __init__(
        self,
        numero: str,
        scadenza: date,
        ricetta: str,
        data_creazione: datetime | None = None,
        data_consumo: datetime | None = None,
        materie_prime: dict[str, str] | None = None,
    ) -> None:
        self.numero: str = numero
        self.scadenza: date = scadenza
        self.ricetta: str = ricetta
        self.data_creazione: datetime = data_creazione or datetime.now()
        self.data_consumo: datetime | None = data_consumo
        self.materie_prime: dict[str, str] = dict(materie_prime or {})

    @property
    def consumato(self) -> bool:
        return self.data_consumo is not None

    @classmethod
    def da_dict(cls, dati: dict) -> "Lotto":
        materie = dati.get("materie_prime", {}) if isinstance(dati, dict) else {}
        if not isinstance(materie, dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in materie.items()
        ):
            raise ValueError("materie_prime deve associare nomi di ingredienti a codici")
        try:
            consumo = dati.get("data_consumo")
            lotto = cls(
                numero=dati["numero"],
                scadenza=date.fromisoformat(dati["scadenza"]),
                ricetta=dati["ricetta"],
                data_creazione=datetime.fromisoformat(dati["data_creazione"]),
                data_consumo=datetime.fromisoformat(consumo) if consumo is not None else None,
                materie_prime=materie,
            )
        except (KeyError, TypeError, AttributeError) as e:
            raise ValueError(f"lotto non valido: {e!r}") from e
        if lotto.scadenza < lotto.data_creazione.date():
            raise ValueError(f"lotto {lotto.numero}: scadenza precedente alla creazione")
        if lotto.data_consumo is not None and lotto.data_consumo < lotto.data_creazione:
            raise ValueError(f"lotto {lotto.numero}: consumo precedente alla creazione")
        return lotto

    def a_dict(self) -> dict:
        return {
            "numero": self.numero,
            "ricetta": self.ricetta,
            "data_creazione": self.data_creazione.isoformat(timespec="seconds"),
            "scadenza": self.scadenza.isoformat(),
            "data_consumo": (
                self.data_consumo.isoformat(timespec="seconds")
                if self.data_consumo is not None
                else None
            ),
            "materie_prime": dict(self.materie_prime),
        }


class RegistroLotti:
    def __init__(self) -> None:
        self.registro: list[Lotto] = []

    def aggiungi(self, lotto: Lotto) -> None:
        if any(x.numero == lotto.numero for x in self.registro):
            raise ValueError(f"numero lotto duplicato: {lotto.numero}")
        self.registro.append(lotto)

    def registra_lotto(
        self,
        ricetta: Ricetta,
        giorni: int,
        materie: dict[str, MateriaPrima],
        cartella: str | Path = CARTELLA_TRACCIABILITA,
    ) -> Lotto:
        mancanti = [nome for nome in ricetta.ingredienti if nome not in materie]
        if mancanti:
             raise ValueError(f"materie prime mancanti: {', '.join(mancanti)}")
        oggi = date.today()
        for nome, materia in materie.items():
             if nome not in ricetta.ingredienti:
                 raise ValueError(f"ingrediente non previsto dalla ricetta: {nome}")
             if chiave(materia.ingrediente) != chiave(nome):
                 raise ValueError(
                     f"{materia.codice} è '{materia.ingrediente}', non '{nome}'"
                 )
             if materia.scaduta(oggi):
                 raise ValueError(f"materia prima scaduta: {materia.codice}")
        lotto = Lotto(
            genera_numero_lotto(ricetta),
            genera_scadenza(giorni),
            ricetta.titolo,
            materie_prime={nome: m.codice for nome, m in materie.items()},
        )
        if any(x.numero == lotto.numero for x in self.registro):
            raise ValueError(f"numero lotto duplicato: {lotto.numero}")
        salva_lotto(lotto, cartella)
        self.registro.append(lotto)
        return lotto

    def consuma(
        self,
        numero: str,
        cartella: str | Path = CARTELLA_TRACCIABILITA,
        quando: datetime | None = None,
    ) -> Lotto:
        lotto = next((x for x in self.registro if x.numero == numero), None)
        if lotto is None:
            raise ValueError(f"lotto non trovato: {numero}")
        if lotto.consumato:
            raise ValueError(f"lotto già consumato: {numero}")

        momento = (quando or datetime.now()).replace(microsecond=0)
        if momento < lotto.data_creazione.replace(microsecond=0):
            raise ValueError("il consumo non può precedere la creazione")

        percorso = Path(cartella) / nome_file_lotto(lotto)
        if not percorso.exists():
            raise FileNotFoundError(f"file del lotto non trovato: {percorso}")

        lotto.data_consumo = momento
        try:
            salva_lotto(lotto, cartella, sovrascrivi=True)
        except OSError:
            lotto.data_consumo = None
            raise
        return lotto

    def disponibili(self) -> list[Lotto]:
        trovati = [x for x in self.registro if not x.consumato]
        return sorted(trovati, key=lambda x: x.scadenza)

    def consumati(self) -> list[Lotto]:
        trovati = [x for x in self.registro if x.consumato]
        return sorted(
            trovati,
            key=lambda x: x.data_consumo or x.data_creazione,
            reverse=True,
        )

    def per_scadenza(self, includi_consumati: bool = True) -> list[Lotto]:
        lotti = [x for x in self.registro if includi_consumati or not x.consumato]
        return sorted(lotti, key=lambda x: x.scadenza)

    def lotti_di(self, ricetta: str, includi_consumati: bool = True) -> list[Lotto]:
        chiave = ricetta.strip().casefold()
        trovati = [
            x
            for x in self.registro
            if chiave in x.ricetta.casefold() and (includi_consumati or not x.consumato)
        ]
        return sorted(trovati, key=lambda x: x.data_creazione, reverse=True)

    def scaduti(self, oggi: date | None = None) -> list[Lotto]:
        oggi = oggi or date.today()
        trovati = [x for x in self.registro if not x.consumato and x.scadenza < oggi]
        return sorted(trovati, key=lambda x: x.scadenza)

    def in_scadenza(self, giorni: int, oggi: date | None = None) -> list[Lotto]:
        oggi = oggi or date.today()
        limite = oggi + timedelta(days=giorni)
        trovati = [
            x
            for x in self.registro
            if not x.consumato and oggi <= x.scadenza <= limite
        ]
        return sorted(trovati, key=lambda x: x.scadenza)

    def lotti_con_materia(self, codice: str) -> list[Lotto]:
        trovati = [x for x in self.registro if codice in x.materie_prime.values()]
        return sorted(trovati, key=lambda x: x.data_creazione, reverse=True)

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


def salva_lotto(
    lotto: Lotto,
    cartella: str | Path = CARTELLA_TRACCIABILITA,
    sovrascrivi: bool = False,
) -> Path:
    cartella = Path(cartella)
    cartella.mkdir(parents=True, exist_ok=True)
    percorso = cartella / nome_file_lotto(lotto)
    if percorso.exists() and not sovrascrivi:
        raise FileExistsError(f"il lotto esiste già: {percorso}")

    temporaneo = percorso.with_name(percorso.name + ".tmp")
    with open(temporaneo, "w", encoding="utf-8") as f:
        json.dump(lotto.a_dict(), f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(temporaneo, percorso)
    return percorso
