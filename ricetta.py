from enum import Enum


class Portata(Enum):
    ANTIPASTO = "antipasto"
    PRIMO="primo"
    SECONDO="secondo"
    CONTORNO = "contorno"
    DOLCE = "dolce"

class Ricetta:
    def __init__(self, tipo:Portata,persone :int,  ingredienti: dict[str, int], procedimento:list[str]) -> None:
        self.tipo=tipo
        self.persone=persone
        self.ingredienti=ingredienti
        self.procedimento=procedimento
