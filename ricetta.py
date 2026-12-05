from dataclasses import dataclass
from enum import Enum


class Portata(Enum):
    ANTIPASTO = "antipasto"
    PRIMO="primo"
    SECONDO="secondo"
    CONTORNO = "contorno"
    DOLCE = "dolce"

@dataclass(frozen=True)
class Ingrediente:
    quantita: float
    unita: str = ""  # stringa vuota per i conteggi (es. 2 uova)

    def __post_init__(self) -> None:
        if self.quantita < 0:
            raise ValueError("la quantità non può essere negativa")

    def scala(self, fattore: float) -> "Ingrediente":
        return Ingrediente(round(self.quantita * fattore, 2), self.unita)

    def __str__(self) -> str:
        return f"{self.quantita:g} {self.unita}".strip()


class Ricetta:
    def __init__(
        self,
        titolo: str,
        tipo: Portata,
        persone: int,
        ingredienti: dict[str, Ingrediente],
        procedimento: list[str],
    ) -> None:
        if persone <= 0:
            raise ValueError("il numero di persone deve essere maggiore di zero")
        self.titolo = titolo
        self.tipo = tipo
        self.persone = persone
        self.ingredienti = ingredienti
        self.procedimento = procedimento

    @classmethod
    def da_dict(cls, dati: dict) -> "Ricetta":
        try:
            ingredienti = {
                nome: Ingrediente(float(v["quantita"]), v.get("unita", ""))
                for nome, v in dati["ingredienti"].items()
            }
            return cls(
                titolo=dati["titolo"],
                tipo=Portata(dati["tipo"]),
                persone=dati["persone"],
                ingredienti=ingredienti,
                procedimento=dati["procedimento"],
            )
        except (KeyError, TypeError, AttributeError) as e:
            raise ValueError(f"ricetta non valida: {e!r}") from e

    def a_dict(self) -> dict:
        return {
            "titolo": self.titolo,
            "tipo": self.tipo.value,
            "persone": self.persone,
            "ingredienti": {
                nome: {"quantita": ing.quantita, "unita": ing.unita}
                for nome, ing in self.ingredienti.items()
            },
            "procedimento": list(self.procedimento),
        }

    def adatta_a_npersone(self, n: int) -> "Ricetta":
        if n <= 0:
            raise ValueError("il numero di persone deve essere maggiore di zero")
        fattore = n / self.persone
        return Ricetta(
            titolo=self.titolo,
            tipo=self.tipo,
            persone=n,
            ingredienti={nome: ing.scala(fattore) for nome, ing in self.ingredienti.items()},
            procedimento=list(self.procedimento),
        )

    def __repr__(self) -> str:
        return (
            f"Ricetta(titolo={self.titolo!r}, tipo={self.tipo!r}, "
            f"persone={self.persone!r}, ingredienti={self.ingredienti!r}, "
            f"procedimento={self.procedimento!r})"
        )

    def __str__(self) -> str:
        righe = [
            f"Ricetta: {self.titolo}",
            f"Tipo: {self.tipo.value}",
            f"Persone: {self.persone}",
            "Ingredienti:",
        ]
        for nome, ing in self.ingredienti.items():
            righe.append(f"  - {nome}: {ing}")
        righe.append("Procedimento:")
        for n, passo in enumerate(self.procedimento, start=1):
            righe.append(f"  {n}. {passo}")
        return "\n".join(righe)
