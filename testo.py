import re
import unicodedata


def slug(testo: str, predefinito: str = "elemento") -> str:
    senza_accenti = (
        unicodedata.normalize("NFKD", testo).encode("ascii", "ignore").decode("ascii")
    )
    risultato = re.sub(r"[^a-z0-9]+", "-", senza_accenti.lower()).strip("-")
    return risultato or predefinito


def chiave(testo: str) -> str:
    """Forma normalizzata per confrontare nomi: senza maiuscole e spazi doppi."""
    return " ".join(testo.casefold().split())
