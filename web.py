"""Interfaccia web per ricettario, tracciabilità e materie prime.

Usa solo la libreria standard e riusa il dominio esistente senza modificarlo.
Avvio: ``python3 web.py --porta 8000``
"""

from __future__ import annotations

import html
import math
import threading
import traceback
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

from materie_prime import (
    CARTELLA_MATERIE,
    MateriaPrima,
    carica_materie,
)
from ricetta import Ingrediente, Portata, Ricetta
from ricettario import (
    CARTELLA_RICETTE,
    carica_ricettario,
    salva_ricetta,
)
from testo import chiave
from tracciabilita import (
    CARTELLA_TRACCIABILITA,
    Lotto,
    carica_lotti,
)


CSS = """
:root {
  --bg: #f7f4ef;
  --card: #ffffff;
  --ink: #23201c;
  --muted: #6b645b;
  --accent: #9a4b1f;
  --accent-dark: #7a3a16;
  --border: #e2dcd3;
  --verde: #1f6b2a;
  --verde-bg: #e6f4e8;
  --arancio: #8a5200;
  --arancio-bg: #fdf0d8;
  --rosso: #9b2626;
  --rosso-bg: #fbe7e7;
  --grigio: #55504a;
  --grigio-bg: #ece8e2;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  background: var(--bg);
  color: var(--ink);
  line-height: 1.5;
}
header {
  background: #2f2a24;
  color: #fff;
  padding: 0.75rem 1rem;
}
header .contenitore, main, footer .contenitore {
  max-width: 1000px;
  margin: 0 auto;
}
header .contenitore {
  display: flex;
  align-items: center;
  gap: 1.5rem;
  flex-wrap: wrap;
}
.brand {
  font-weight: 700;
  color: #fff;
  text-decoration: none;
  font-size: 1.15rem;
}
nav {
  display: flex;
  gap: 0.35rem;
  flex-wrap: wrap;
}
nav a {
  color: #f0e9df;
  text-decoration: none;
  padding: 0.35rem 0.7rem;
  border-radius: 6px;
}
nav a:hover, nav a.attivo {
  background: #4a4137;
  color: #fff;
}
main {
  padding: 1.5rem 1rem 3rem;
}
h1, h2, h3 { line-height: 1.25; }
h1 { margin: 0 0 0.5rem; font-size: 1.7rem; }
h2 { font-size: 1.25rem; margin-top: 1.7rem; }
a { color: var(--accent); }
.card {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 1.2rem;
  margin-bottom: 1.2rem;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
  gap: 1rem;
  margin-bottom: 1.2rem;
}
.stat {
  display: block;
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 1rem;
  text-decoration: none;
  color: var(--ink);
}
.stat:hover { border-color: var(--accent); }
.stat .numero { display: block; font-size: 1.8rem; font-weight: 700; }
.stat .etichetta { color: var(--muted); font-size: 0.9rem; }
.titolo-pagina {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  margin-bottom: 1rem;
}
.titolo-pagina h1 { margin: 0; }
.azioni {
  display: flex;
  gap: 0.6rem;
  flex-wrap: wrap;
  align-items: center;
  margin: 0.8rem 0;
}
a.bottone, button {
  display: inline-block;
  font: inherit;
  font-weight: 600;
  padding: 0.5rem 0.9rem;
  border: 1px solid var(--accent);
  border-radius: 7px;
  background: var(--accent);
  color: #fff;
  text-decoration: none;
  cursor: pointer;
}
a.bottone:hover, button:hover { background: var(--accent-dark); }
a.bottone.secondario, button.secondario {
  background: #fff;
  color: var(--accent);
}
a.bottone.secondario:hover, button.secondario:hover { background: #f6eee7; }
.tabella-scorrevole { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
th, td {
  text-align: left;
  padding: 0.6rem 0.5rem;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
}
th {
  color: var(--muted);
  font-size: 0.8rem;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}
tr:last-child td { border-bottom: none; }
.badge {
  display: inline-block;
  padding: 0.12rem 0.5rem;
  border-radius: 999px;
  font-size: 0.8rem;
  font-weight: 600;
  white-space: nowrap;
}
.badge.verde { color: var(--verde); background: var(--verde-bg); }
.badge.arancio { color: var(--arancio); background: var(--arancio-bg); }
.badge.rosso { color: var(--rosso); background: var(--rosso-bg); }
.badge.grigio { color: var(--grigio); background: var(--grigio-bg); }
.avviso {
  padding: 0.8rem 1rem;
  border-radius: 8px;
  margin-bottom: 1rem;
  border: 1px solid;
}
.avviso ul { margin: 0.4rem 0 0; }
.successo { background: #edf7ed; border-color: #b8dcb8; color: #1f5d24; }
.errore { background: #fdeeee; border-color: #f0baba; color: #8a2020; }
form .campo { margin-bottom: 1rem; }
.campo label, .campo .etichetta-campo {
  display: block;
  font-weight: 600;
  margin-bottom: 0.25rem;
}
input, select, textarea {
  width: 100%;
  padding: 0.55rem 0.65rem;
  border: 1px solid #cfc7bc;
  border-radius: 7px;
  font: inherit;
  background: #fff;
  color: var(--ink);
}
textarea { min-height: 130px; resize: vertical; }
input:focus, select:focus, textarea:focus {
  outline: 2px solid #e0b894;
  border-color: var(--accent);
}
.riga-campi {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1rem;
}
.filtri {
  display: flex;
  gap: 0.4rem;
  flex-wrap: wrap;
  margin-bottom: 1rem;
}
.filtri a {
  padding: 0.3rem 0.7rem;
  border: 1px solid var(--border);
  border-radius: 999px;
  text-decoration: none;
  color: var(--ink);
  background: var(--card);
  font-size: 0.9rem;
}
.filtri a:hover { border-color: var(--accent); }
.filtri a.attivo {
  background: var(--accent);
  border-color: var(--accent);
  color: #fff;
}
.ricerca {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
  align-items: end;
  margin-bottom: 1rem;
}
.ricerca .campo { flex: 1 1 240px; margin-bottom: 0; }
.muted { color: var(--muted); }
.vuoto { color: var(--muted); font-style: italic; }
.griglia-ricette {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
  gap: 0.8rem;
}
.scheda-ricetta {
  display: block;
  padding: 0.85rem 1rem;
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 9px;
  text-decoration: none;
  color: var(--ink);
}
.scheda-ricetta:hover { border-color: var(--accent); }
.scheda-ricetta strong { display: block; }
.scheda-ricetta .meta { color: var(--muted); font-size: 0.85rem; }
.riga-ingrediente td { padding: 0.4rem 0.3rem; }
.riga-ingrediente input { min-width: 100px; }
.inline { display: inline; }
footer {
  padding: 1rem;
  color: var(--muted);
  font-size: 0.85rem;
  text-align: center;
}
@media (max-width: 600px) {
  .titolo-pagina { align-items: flex-start; }
  th, td { padding: 0.5rem 0.35rem; }
}
"""


def esc(valore: object) -> str:
    return html.escape(str(valore), quote=True)


def url_percorso(percorso: str, **parametri: object) -> str:
    if parametri:
        return f"{percorso}?{urlencode(parametri)}"
    return percorso


def link_ricetta(ricetta: Ricetta) -> str:
    return esc(
        url_percorso("/ricetta", tipo=ricetta.tipo.value, titolo=ricetta.titolo)
    )


def link_lotto(lotto: Lotto) -> str:
    return esc(url_percorso("/lotto", numero=lotto.numero))


def data_it(valore: date | datetime) -> str:
    return valore.strftime("%d/%m/%Y")


def data_ora_it(valore: datetime) -> str:
    return valore.strftime("%d/%m/%Y %H:%M")


def campo_singolo(modulo: dict[str, list[str]], nome: str, predefinito: str = "") -> str:
    valori = modulo.get(nome)
    return valori[0] if valori else predefinito


def campo_lista(modulo: dict[str, list[str]], nome: str) -> list[str]:
    return modulo.get(nome, [])


def parse_intero(testo: str, minimo: int = 1) -> int:
    try:
        valore = int(str(testo).strip())
    except (TypeError, ValueError) as e:
        raise ValueError("inserisci un numero intero") from e
    if valore < minimo:
        raise ValueError(f"il valore deve essere almeno {minimo}")
    return valore


def parse_data(testo: str) -> date:
    testo = testo.strip()
    for formato in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(testo, formato).date()
        except ValueError:
            pass
    raise ValueError("data non valida (usa AAAA-MM-GG oppure GG/MM/AAAA)")


class DatiWeb:
    """Stato dell'applicazione condiviso dall'interfaccia web."""

    def __init__(
        self,
        cartella_ricette: str | Path = CARTELLA_RICETTE,
        cartella_tracciabilita: str | Path = CARTELLA_TRACCIABILITA,
        cartella_materie: str | Path = CARTELLA_MATERIE,
    ) -> None:
        self.cartella_ricette = Path(cartella_ricette)
        self.cartella_tracciabilita = Path(cartella_tracciabilita)
        self.cartella_materie = Path(cartella_materie)
        # ThreadingHTTPServer gestisce più connessioni in parallelo (i browser
        # aprono connessioni speculative inattive): il lock serializza l'accesso
        # ai dati condivisi tra le richieste.
        self.lock = threading.RLock()
        for cartella in (
            self.cartella_materie,
            self.cartella_ricette,
            self.cartella_tracciabilita,
        ):
            cartella.mkdir(parents=True, exist_ok=True)
        self.materie = carica_materie(self.cartella_materie)
        self.ricettario = carica_ricettario(self.cartella_ricette)
        self.lotti = carica_lotti(self.cartella_tracciabilita)


def stato_lotto(lotto: Lotto, oggi: date | None = None) -> tuple[str, str]:
    oggi = oggi or date.today()
    if lotto.consumato and lotto.data_consumo is not None:
        return f"consumato il {data_ora_it(lotto.data_consumo)}", "grigio"
    giorni = (lotto.scadenza - oggi).days
    if giorni < 0:
        return f"scaduto da {-giorni} g", "rosso"
    if giorni == 0:
        return "scade oggi", "arancio"
    if giorni == 1:
        return "scade domani", "arancio"
    return f"scade tra {giorni} g", "verde"


def badge(testo: str, classe: str) -> str:
    return f'<span class="badge {classe}">{esc(testo)}</span>'


def tabella_lotti(lotti: list[Lotto], se_vuoto: str) -> str:
    if not lotti:
        return f'<p class="vuoto">{esc(se_vuoto)}</p>'
    righe = []
    for lotto in lotti:
        testo_stato, classe_stato = stato_lotto(lotto)
        righe.append(
            "<tr>"
            f'<td><a href="{link_lotto(lotto)}">{esc(lotto.numero)}</a></td>'
            f"<td>{esc(lotto.ricetta)}</td>"
            f"<td>{data_ora_it(lotto.data_creazione)}</td>"
            f"<td>{data_it(lotto.scadenza)}</td>"
            f"<td>{badge(testo_stato, classe_stato)}</td>"
            "</tr>"
        )
    return (
        '<div class="tabella-scorrevole"><table>'
        "<thead><tr>"
        "<th>Numero</th><th>Preparazione</th><th>Creato</th>"
        "<th>Scadenza</th><th>Stato</th>"
        "</tr></thead>"
        f"<tbody>{''.join(righe)}</tbody>"
        "</table></div>"
    )


def pagina(
    titolo: str,
    contenuto: str,
    attivo: str = "",
    msg: str = "",
    errore: str = "",
) -> str:
    voci_nav = [
        ("", "Dashboard", "/"),
        ("ricette", "Ricettario", "/ricette"),
        ("lotti", "Lotti", "/lotti"),
        ("materie", "Materie prime", "/materie"),
        ("rintraccia", "Rintraccia", "/rintraccia"),
    ]
    voci_html = []
    for chiave_nav, etichetta, percorso in voci_nav:
        classe = ' class="attivo"' if chiave_nav == attivo else ""
        voci_html.append(
            f'<a href="{percorso}"{classe}>{esc(etichetta)}</a>'
        )
    nav = "".join(voci_html)
    avvisi = ""
    if msg:
        avvisi += f'<div class="avviso successo">{esc(msg)}</div>'
    if errore:
        avvisi += f'<div class="avviso errore">{esc(errore)}</div>'
    return f"""<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(titolo)} — Ricettario e tracciabilità</title>
<style>{CSS}</style>
</head>
<body>
<header>
  <div class="contenitore">
    <a class="brand" href="/">Ricettario &amp; Tracciabilità</a>
    <nav>{nav}</nav>
  </div>
</header>
<main>
{avvisi}
{contenuto}
</main>
<footer><div class="contenitore">Ricettario e tracciabilità dei lotti</div></footer>
</body>
</html>"""


def pagina_errore(codice: int, messaggio: str) -> str:
    contenuto = (
        f"<h1>Errore {codice}</h1>"
        f'<div class="card"><p>{esc(messaggio)}</p>'
        '<p><a class="bottone secondario" href="/">Torna alla dashboard</a></p></div>'
    )
    return pagina(f"Errore {codice}", contenuto)


def pagina_dashboard(dati: DatiWeb, msg: str = "", errore: str = "") -> str:
    scaduti = dati.lotti.scaduti()
    in_scadenza = dati.lotti.in_scadenza(1)
    disponibili = dati.lotti.disponibili()
    contenuto = f"""
<div class="titolo-pagina">
  <h1>Dashboard</h1>
  <div class="azioni">
    <a class="bottone" href="/lotto/nuovo">Nuovo lotto</a>
    <a class="bottone secondario" href="/ricette/nuova">Nuova ricetta</a>
    <a class="bottone secondario" href="/materie/nuova">Registra materia prima</a>
  </div>
</div>
<div class="grid">
  <a class="stat" href="/ricette"><span class="numero">{sum(len(r) for r in dati.ricettario.ricette.values())}</span><span class="etichetta">Ricette</span></a>
  <a class="stat" href="/lotti?filtro=disponibili"><span class="numero">{len(disponibili)}</span><span class="etichetta">Lotti disponibili</span></a>
  <a class="stat" href="/lotti?filtro=scadenza&amp;giorni=1"><span class="numero">{len(in_scadenza)}</span><span class="etichetta">In scadenza oggi/domani</span></a>
  <a class="stat" href="/lotti?filtro=scaduti"><span class="numero">{len(scaduti)}</span><span class="etichetta">Lotti scaduti</span></a>
  <a class="stat" href="/materie"><span class="numero">{len(dati.materie.materie)}</span><span class="etichetta">Materie prime</span></a>
</div>
<div class="card">
  <h2 style="margin-top:0">Avvisi scadenze</h2>
  <h3>Lotti scaduti</h3>
  {tabella_lotti(scaduti, "Nessun lotto scaduto.")}
  <h3>Lotti in scadenza oggi e domani</h3>
  {tabella_lotti(in_scadenza, "Nessun lotto in scadenza oggi o domani.")}
</div>
"""
    return pagina("Dashboard", contenuto, "", msg, errore)


def pagina_ricette(dati: DatiWeb, q: str = "", msg: str = "", errore: str = "") -> str:
    testa = """
<div class="titolo-pagina">
  <h1>Ricettario</h1>
  <a class="bottone" href="/ricette/nuova">Nuova ricetta</a>
</div>
<form class="ricerca" method="get" action="/ricette">
  <div class="campo">
    <label for="q">Cerca per titolo o ingrediente</label>
    <input id="q" name="q" value="%s" placeholder="es. carbonara oppure guanciale">
  </div>
  <button type="submit">Cerca</button>
</form>
""" % esc(q)

    if q.strip():
        ricette = dati.ricettario.cerca_parziale(q)
        if not ricette:
            corpo = f'<p class="vuoto">Nessuna ricetta trovata per “{esc(q)}”.</p>'
        else:
            schede = "".join(
                f'<a class="scheda-ricetta" href="{link_ricetta(r)}">'
                f"<strong>{esc(r.titolo)}</strong>"
                f'<span class="meta">{esc(r.tipo.value)} · {r.persone} persone</span>'
                "</a>"
                for r in ricette
            )
            corpo = (
                f"<h2>Risultati per “{esc(q)}” ({len(ricette)})</h2>"
                f'<div class="griglia-ricette">{schede}</div>'
            )
        return pagina("Ricerca ricette", testa + corpo, "ricette", msg, errore)

    sezioni = []
    for portata in Portata:
        ricette = dati.ricettario.per_portata(portata)
        if not ricette:
            continue
        schede = "".join(
            f'<a class="scheda-ricetta" href="{link_ricetta(r)}">'
            f"<strong>{esc(r.titolo)}</strong>"
            f'<span class="meta">{r.persone} persone · '
            f"{len(r.ingredienti)} ingredienti</span>"
            "</a>"
            for r in ricette
        )
        sezioni.append(
            f"<h2>{esc(portata.value.capitalize())}</h2>"
            f'<div class="griglia-ricette">{schede}</div>'
        )
    if not sezioni:
        sezioni.append(
            '<div class="card"><p class="vuoto">Nessuna ricetta registrata.</p></div>'
        )
    return pagina("Ricettario", testa + "".join(sezioni), "ricette", msg, errore)


def trova_ricetta(dati: DatiWeb, tipo_valore: str, titolo: str) -> Ricetta | None:
    try:
        tipo = Portata(tipo_valore)
    except ValueError:
        return None
    return dati.ricettario.ricette.get(tipo, {}).get(titolo)


def pagina_ricetta(
    ricetta: Ricetta,
    n_persone: int | None = None,
    msg: str = "",
    errore: str = "",
) -> str:
    visualizzata = ricetta
    nota_adattamento = ""
    if n_persone is not None and n_persone != ricetta.persone:
        try:
            visualizzata = ricetta.adatta_a_npersone(n_persone)
            nota_adattamento = (
                f'<p class="avviso successo">Quantità adattate per {n_persone} '
                f"persone; la ricetta originale è per {ricetta.persone}.</p>"
            )
        except ValueError as e:
            errore = errore or f"Impossibile adattare la ricetta: {e}"

    righe_ingredienti = "".join(
        f"<tr><td>{esc(nome)}</td><td>{esc(str(ing))}</td></tr>"
        for nome, ing in visualizzata.ingredienti.items()
    )
    passi = "".join(f"<li>{esc(passo)}</li>" for passo in visualizzata.procedimento)
    contenuto = f"""
<p><a href="/ricette">&larr; Tutte le ricette</a></p>
<div class="card">
  <h1>{esc(ricetta.titolo)}</h1>
  <p>{badge(ricetta.tipo.value, "grigio")} &nbsp; {ricetta.persone} persone</p>
  {nota_adattamento}
  <h2>Ingredienti</h2>
  <div class="tabella-scorrevole"><table>
    <thead><tr><th>Ingrediente</th><th>Quantità</th></tr></thead>
    <tbody>{righe_ingredienti}</tbody>
  </table></div>
  <h2>Procedimento</h2>
  <ol>{passi}</ol>
</div>
<div class="card">
  <h2 style="margin-top:0">Adatta a un altro numero di persone</h2>
  <form class="ricerca" method="get" action="/ricetta">
    <input type="hidden" name="tipo" value="{esc(ricetta.tipo.value)}">
    <input type="hidden" name="titolo" value="{esc(ricetta.titolo)}">
    <div class="campo">
      <label for="persone">Persone</label>
      <input id="persone" name="persone" type="number" min="1" value="{ricetta.persone}">
    </div>
    <button type="submit">Adatta</button>
  </form>
</div>
<div class="azioni">
  <a class="bottone" href="/lotto/nuovo">Crea un lotto da una ricetta</a>
</div>
"""
    return pagina(ricetta.titolo, contenuto, "ricette", msg, errore)


def valori_predefiniti_ricetta() -> dict:
    return {
        "titolo": "",
        "tipo": Portata.PRIMO.value,
        "persone": "4",
        "ingredienti": [("", "", "")],
        "procedimento": "",
    }


def parse_nuova_ricetta(modulo: dict[str, list[str]]) -> tuple[Ricetta | None, list[str], dict]:
    titolo = campo_singolo(modulo, "titolo").strip()
    tipo_testo = campo_singolo(modulo, "tipo", Portata.PRIMO.value).strip()
    persone_testo = campo_singolo(modulo, "persone").strip()
    nomi = campo_lista(modulo, "nome_ingrediente")
    quantita = campo_lista(modulo, "quantita_ingrediente")
    unita = campo_lista(modulo, "unita_ingrediente")
    procedimento_testo = campo_singolo(modulo, "procedimento")

    numero_righe = max(len(nomi), len(quantita), len(unita), 1)
    righe: list[tuple[str, str, str]] = []
    for i in range(numero_righe):
        righe.append(
            (
                nomi[i].strip() if i < len(nomi) else "",
                quantita[i].strip() if i < len(quantita) else "",
                unita[i].strip() if i < len(unita) else "",
            )
        )

    valori = {
        "titolo": titolo,
        "tipo": tipo_testo,
        "persone": persone_testo,
        "ingredienti": righe,
        "procedimento": procedimento_testo,
    }
    errori: list[str] = []

    if not titolo:
        errori.append("Inserisci il titolo della ricetta.")
    try:
        tipo = Portata(tipo_testo)
    except ValueError:
        tipo = Portata.PRIMO
        errori.append("Scegli una portata valida.")
    try:
        persone = parse_intero(persone_testo)
    except ValueError as e:
        persone = 1
        errori.append(f"Numero di persone non valido: {e}.")

    ingredienti: dict[str, Ingrediente] = {}
    nomi_visti: set[str] = set()
    for nome, quant_testo, unita_testo in righe:
        if not nome and not quant_testo and not unita_testo:
            continue
        if not nome:
            errori.append("Ogni ingrediente deve avere un nome.")
            continue
        nome_chiave = chiave(nome)
        if nome_chiave in nomi_visti:
            errori.append(f"Ingrediente duplicato: {nome}.")
            continue
        try:
            valore = float(quant_testo.replace(",", "."))
        except ValueError:
            errori.append(f"Quantità non valida per {nome}: '{quant_testo}'.")
            continue
        if not math.isfinite(valore) or valore <= 0:
            errori.append(f"La quantità di {nome} deve essere maggiore di zero.")
            continue
        nomi_visti.add(nome_chiave)
        ingredienti[nome] = Ingrediente(valore, unita_testo)
    if not ingredienti:
        errori.append("Inserisci almeno un ingrediente.")

    procedimento = [
        riga.strip() for riga in procedimento_testo.splitlines() if riga.strip()
    ]
    if not procedimento:
        errori.append("Inserisci almeno un passo del procedimento.")

    if errori:
        return None, errori, valori
    try:
        ricetta = Ricetta(titolo, tipo, persone, ingredienti, procedimento)
    except ValueError as e:
        return None, [str(e)], valori
    return ricetta, [], valori


def pagina_nuova_ricetta(
    valori: dict,
    errori: list[str] | None = None,
    msg: str = "",
    errore: str = "",
) -> str:
    errori = errori or []
    avviso_errori = ""
    if errori:
        voci = "".join(f"<li>{esc(x)}</li>" for x in errori)
        avviso_errori = (
            f'<div class="avviso errore"><strong>Controlla i dati:</strong>'
            f"<ul>{voci}</ul></div>"
        )

    opzioni_portate = "".join(
        f'<option value="{esc(p.value)}"'
        f'{" selected" if p.value == valori["tipo"] else ""}>{esc(p.value)}</option>'
        for p in Portata
    )
    righe_ingredienti = []
    for nome, quantita, unita in valori["ingredienti"]:
        righe_ingredienti.append(
            '<tr class="riga-ingrediente">'
            f'<td><input name="nome_ingrediente" value="{esc(nome)}" placeholder="es. farina"></td>'
            f'<td><input name="quantita_ingrediente" inputmode="decimal" value="{esc(quantita)}" placeholder="es. 200"></td>'
            f'<td><input name="unita_ingrediente" value="{esc(unita)}" placeholder="es. g"></td>'
            '<td><button type="button" class="secondario rimuovi">Rimuovi</button></td>'
            "</tr>"
        )
    contenuto = f"""
<p><a href="/ricette">&larr; Ricettario</a></p>
<div class="titolo-pagina"><h1>Nuova ricetta</h1></div>
{avviso_errori}
<form method="post" action="/ricette/nuova" class="card">
  <div class="campo">
    <label for="titolo">Titolo</label>
    <input id="titolo" name="titolo" required value="{esc(valori["titolo"])}">
  </div>
  <div class="riga-campi">
    <div class="campo">
      <label for="tipo">Portata</label>
      <select id="tipo" name="tipo">{opzioni_portate}</select>
    </div>
    <div class="campo">
      <label for="persone">Persone</label>
      <input id="persone" name="persone" type="number" min="1" required value="{esc(valori["persone"])}">
    </div>
  </div>
  <h2>Ingredienti</h2>
  <div class="tabella-scorrevole">
    <table>
      <thead><tr><th>Nome</th><th>Quantità</th><th>Unità</th><th></th></tr></thead>
      <tbody id="righe-ingredienti">{"".join(righe_ingredienti)}</tbody>
    </table>
  </div>
  <div class="azioni">
    <button type="button" class="secondario" id="aggiungi-ingrediente">Aggiungi ingrediente</button>
  </div>
  <div class="campo">
    <label for="procedimento">Procedimento (un passo per riga)</label>
    <textarea id="procedimento" name="procedimento" required>{esc(valori["procedimento"])}</textarea>
  </div>
  <button type="submit">Salva ricetta</button>
</form>
<script>
(function () {{
  var corpo = document.getElementById("righe-ingredienti");
  document.getElementById("aggiungi-ingrediente").addEventListener("click", function () {{
    var riga = corpo.querySelector("tr").cloneNode(true);
    riga.querySelectorAll("input").forEach(function (campo) {{ campo.value = ""; }});
    corpo.appendChild(riga);
  }});
  corpo.addEventListener("click", function (evento) {{
    if (evento.target.classList.contains("rimuovi") && corpo.rows.length > 1) {{
      evento.target.closest("tr").remove();
    }}
  }});
}})();
</script>
"""
    return pagina("Nuova ricetta", contenuto, "ricette", msg, errore)


def pagina_lotti(
    dati: DatiWeb,
    filtro: str = "tutti",
    giorni: int = 3,
    q: str = "",
    msg: str = "",
    errore: str = "",
) -> str:
    filtri_validi = ("tutti", "disponibili", "scaduti", "scadenza", "consumati")
    if filtro not in filtri_validi:
        filtro = "tutti"

    if q.strip():
        lotti = dati.lotti.lotti_di(q)
        titolo_sezione = f"Lotti per preparazione “{q}”"
    elif filtro == "disponibili":
        lotti = dati.lotti.disponibili()
        titolo_sezione = "Lotti disponibili"
    elif filtro == "scaduti":
        lotti = dati.lotti.scaduti()
        titolo_sezione = "Lotti scaduti"
    elif filtro == "scadenza":
        lotti = dati.lotti.in_scadenza(giorni)
        titolo_sezione = f"Lotti in scadenza nei prossimi {giorni} giorni"
    elif filtro == "consumati":
        lotti = dati.lotti.consumati()
        titolo_sezione = "Storico lotti consumati"
    else:
        lotti = dati.lotti.per_scadenza()
        titolo_sezione = "Tutti i lotti"

    voci_filtro = [
        ("tutti", "Tutti"),
        ("disponibili", "Disponibili"),
        ("scaduti", "Scaduti"),
        ("scadenza", "In scadenza"),
        ("consumati", "Consumati"),
    ]
    filtri_html = []
    for valore, etichetta in voci_filtro:
        classe = " class=\"attivo\"" if valore == filtro and not q.strip() else ""
        indirizzo = esc(url_percorso("/lotti", filtro=valore, giorni=giorni))
        filtri_html.append(
            f'<a href="{indirizzo}"{classe}>{esc(etichetta)}</a>'
        )
    link_filtri = "".join(filtri_html)

    modulo_giorni = ""
    if filtro == "scadenza" and not q.strip():
        modulo_giorni = f"""
<form class="ricerca" method="get" action="/lotti">
  <input type="hidden" name="filtro" value="scadenza">
  <div class="campo">
    <label for="giorni">Entro quanti giorni</label>
    <input id="giorni" name="giorni" type="number" min="0" value="{giorni}">
  </div>
  <button type="submit">Aggiorna</button>
</form>
"""
    contenuto = f"""
<div class="titolo-pagina">
  <h1>Tracciabilità lotti</h1>
  <a class="bottone" href="/lotto/nuovo">Nuovo lotto</a>
</div>
<form class="ricerca" method="get" action="/lotti">
  <div class="campo">
    <label for="q">Cerca per preparazione</label>
    <input id="q" name="q" value="{esc(q)}" placeholder="es. carbonara">
  </div>
  <button type="submit">Cerca</button>
</form>
<div class="filtri">{link_filtri}</div>
{modulo_giorni}
<div class="card">
  <h2 style="margin-top:0">{esc(titolo_sezione)}</h2>
  {tabella_lotti(lotti, "Nessun lotto da mostrare.")}
</div>
"""
    return pagina("Lotti", contenuto, "lotti", msg, errore)


def pagina_lotto(dati: DatiWeb, lotto: Lotto, msg: str = "", errore: str = "") -> str:
    testo_stato, classe_stato = stato_lotto(lotto)
    ricetta = dati.ricettario.cerca(lotto.ricetta)
    link_r = (
        f'<a href="{link_ricetta(ricetta)}">{esc(ricetta.titolo)}</a>'
        if ricetta is not None
        else esc(lotto.ricetta)
    )

    righe_provenienza = []
    for ingrediente, codice in lotto.materie_prime.items():
        materia = dati.materie.trova(codice)
        if materia is None:
            dettaglio = f"{esc(codice)} (materia prima non trovata)"
        else:
            testo_m, classe_m = (
                ("SCADUTA", "rosso")
                if materia.scaduta()
                else (f"scade il {data_it(materia.scadenza)}", "verde")
            )
            dettaglio = (
                f"{esc(materia.codice)} — {esc(materia.ingrediente)} — "
                f"fornitore {esc(materia.fornitore)} — lotto fornitore "
                f"{esc(materia.lotto_fornitore)} — ricevuta "
                f"{data_it(materia.data_ricezione)} — "
                f"{badge(testo_m, classe_m)}"
            )
        righe_provenienza.append(
            f"<tr><td>{esc(ingrediente)}</td><td>{dettaglio}</td></tr>"
        )

    if righe_provenienza:
        provenienza = (
            '<div class="tabella-scorrevole"><table>'
            "<thead><tr><th>Ingrediente</th><th>Materia prima usata</th></tr></thead>"
            f"<tbody>{''.join(righe_provenienza)}</tbody></table></div>"
        )
    else:
        provenienza = (
            '<p class="vuoto">Nessuna materia prima registrata '
            "(lotto precedente al collegamento).</p>"
        )

    if lotto.consumato and lotto.data_consumo is not None:
        azione_consumo = (
            f'<p>Lotto consumato il {data_ora_it(lotto.data_consumo)}.</p>'
        )
    else:
        azione_consumo = f"""
<form method="post" action="/lotto/consuma" class="inline">
  <input type="hidden" name="numero" value="{esc(lotto.numero)}">
  <button type="submit">Segna come consumato</button>
</form>
"""

    contenuto = f"""
<p><a href="/lotti">&larr; Tutti i lotti</a></p>
<div class="card">
  <h1>{esc(lotto.numero)}</h1>
  <p>{badge(testo_stato, classe_stato)}</p>
  <table>
    <tbody>
      <tr><th>Preparazione</th><td>{link_r}</td></tr>
      <tr><th>Creato</th><td>{data_ora_it(lotto.data_creazione)}</td></tr>
      <tr><th>Scadenza</th><td>{data_it(lotto.scadenza)}</td></tr>
      <tr><th>Stato</th><td>{esc(testo_stato)}</td></tr>
    </tbody>
  </table>
  <h2>Provenienza</h2>
  {provenienza}
  <div class="azioni">{azione_consumo}</div>
</div>
"""
    return pagina(lotto.numero, contenuto, "lotti", msg, errore)


def pagina_nuovo_lotto_ricetta(
    dati: DatiWeb,
    ricetta_scelta: str = "",
    giorni: str = "3",
    errori: list[str] | None = None,
    msg: str = "",
    errore: str = "",
) -> str:
    errori = errori or []
    avviso_errori = ""
    if errori:
        voci = "".join(f"<li>{esc(x)}</li>" for x in errori)
        avviso_errori = (
            f'<div class="avviso errore"><strong>Controlla i dati:</strong>'
            f"<ul>{voci}</ul></div>"
        )

    opzioni = []
    for portata in Portata:
        ricette = dati.ricettario.per_portata(portata)
        if not ricette:
            continue
        voci = []
        for ricetta in ricette:
            riferimento = f"{ricetta.tipo.value}|{ricetta.titolo}"
            selected = " selected" if riferimento == ricetta_scelta else ""
            voci.append(
                f'<option value="{esc(riferimento)}"{selected}>'
                f"{esc(ricetta.titolo)}</option>"
            )
        opzioni.append(
            f'<optgroup label="{esc(portata.value.capitalize())}">'
            f"{''.join(voci)}</optgroup>"
        )

    if not opzioni:
        contenuto = """
<div class="titolo-pagina"><h1>Nuovo lotto</h1></div>
<div class="card">
  <p class="vuoto">Nessuna ricetta disponibile.</p>
  <p>Prima di creare un lotto serve una ricetta.</p>
  <a class="bottone" href="/ricette/nuova">Nuova ricetta</a>
</div>
"""
        return pagina("Nuovo lotto", contenuto, "lotti", msg, errore)

    contenuto = f"""
<p><a href="/lotti">&larr; Tutti i lotti</a></p>
<div class="titolo-pagina"><h1>Nuovo lotto</h1></div>
{avviso_errori}
<form method="post" action="/lotto/nuovo" class="card">
  <input type="hidden" name="passo" value="ricetta">
  <div class="campo">
    <label for="ricetta">Ricetta</label>
    <select id="ricetta" name="ricetta" required>{''.join(opzioni)}</select>
  </div>
  <div class="campo">
    <label for="giorni">Giorni di conservazione</label>
    <input id="giorni" name="giorni" type="number" min="1" required value="{esc(giorni)}">
  </div>
  <p class="muted">Per ogni ingrediente servirà una materia prima registrata e non scaduta.</p>
  <button type="submit">Scegli le materie prime</button>
</form>
"""
    return pagina("Nuovo lotto", contenuto, "lotti", msg, errore)


def pagina_nuovo_lotto_materie(
    dati: DatiWeb,
    ricetta: Ricetta,
    giorni: int,
    selezioni: dict[int, str] | None = None,
    errori: list[str] | None = None,
) -> str:
    selezioni = selezioni or {}
    errori = errori or []
    avviso_errori = ""
    if errori:
        voci = "".join(f"<li>{esc(x)}</li>" for x in errori)
        avviso_errori = (
            f'<div class="avviso errore"><strong>Controlla i dati:</strong>'
            f"<ul>{voci}</ul></div>"
        )

    righe = []
    for i, (nome, ingrediente) in enumerate(ricetta.ingredienti.items()):
        disponibili = dati.materie.disponibili_per(nome)
        scelta = selezioni.get(i, "")
        if not scelta and len(disponibili) == 1:
            scelta = disponibili[0].codice
        opzioni = []
        if len(disponibili) > 1:
            opzioni.append('<option value="">— scegli una materia prima —</option>')
        for materia in disponibili:
            selected = " selected" if materia.codice == scelta else ""
            etichetta = (
                f"{materia.codice} — {materia.fornitore} — "
                f"lotto fornitore {materia.lotto_fornitore} — "
                f"scade il {data_it(materia.scadenza)}"
            )
            opzioni.append(
                f'<option value="{esc(materia.codice)}"{selected}>'
                f"{esc(etichetta)}</option>"
            )
        righe.append(
            f'<tr><td><strong>{esc(nome)}</strong><br>'
            f'<span class="muted">{esc(str(ingrediente))}</span></td>'
            f'<td><select name="materia_{i}" required>{"".join(opzioni)}</select></td></tr>'
        )

    contenuto = f"""
<p><a href="/lotto/nuovo">&larr; Cambia ricetta</a></p>
<div class="titolo-pagina"><h1>Nuovo lotto: {esc(ricetta.titolo)}</h1></div>
{avviso_errori}
<form method="post" action="/lotto/nuovo" class="card">
  <input type="hidden" name="passo" value="crea">
  <input type="hidden" name="tipo" value="{esc(ricetta.tipo.value)}">
  <input type="hidden" name="titolo" value="{esc(ricetta.titolo)}">
  <input type="hidden" name="giorni" value="{giorni}">
  <p>Giorni di conservazione: <strong>{giorni}</strong></p>
  <div class="tabella-scorrevole">
    <table>
      <thead><tr><th>Ingrediente</th><th>Materia prima usata</th></tr></thead>
      <tbody>{"".join(righe)}</tbody>
    </table>
  </div>
  <div class="azioni">
    <button type="submit">Crea lotto</button>
    <a class="bottone secondario" href="/lotto/nuovo">Annulla</a>
  </div>
</form>
"""
    return pagina("Nuovo lotto", contenuto, "lotti")


def pagina_materie(dati: DatiWeb, msg: str = "", errore: str = "") -> str:
    materie = dati.materie.tutte()
    if not materie:
        tabella = '<p class="vuoto">Nessuna materia prima registrata.</p>'
    else:
        righe = []
        for m in materie:
            testo_stato, classe_stato = (
                ("scaduta", "rosso")
                if m.scaduta()
                else (f"scade il {data_it(m.scadenza)}", "verde")
            )
            righe.append(
                "<tr>"
                f"<td>{esc(m.codice)}</td>"
                f"<td>{esc(m.ingrediente)}</td>"
                f"<td>{esc(m.fornitore)}</td>"
                f"<td>{esc(m.lotto_fornitore)}</td>"
                f"<td>{data_it(m.data_ricezione)}</td>"
                f"<td>{badge(testo_stato, classe_stato)}</td>"
                "</tr>"
            )
        tabella = (
            '<div class="tabella-scorrevole"><table>'
            "<thead><tr><th>Codice</th><th>Ingrediente</th><th>Fornitore</th>"
            "<th>Lotto fornitore</th><th>Ricevuta</th><th>Scadenza</th></tr></thead>"
            f"<tbody>{''.join(righe)}</tbody></table></div>"
        )
    contenuto = f"""
<div class="titolo-pagina">
  <h1>Materie prime</h1>
  <div class="azioni">
    <a class="bottone" href="/materie/nuova">Registra arrivo</a>
    <a class="bottone secondario" href="/rintraccia">Rintraccia</a>
  </div>
</div>
<div class="card">{tabella}</div>
"""
    return pagina("Materie prime", contenuto, "materie", msg, errore)


def valori_predefiniti_materia() -> dict:
    return {
        "ingrediente": "",
        "fornitore": "",
        "lotto_fornitore": "",
        "data_ricezione": date.today().isoformat(),
        "scadenza": "",
    }


def parse_nuova_materia(
    modulo: dict[str, list[str]],
) -> tuple[dict | None, list[str], dict]:
    valori = {
        "ingrediente": campo_singolo(modulo, "ingrediente").strip(),
        "fornitore": campo_singolo(modulo, "fornitore").strip(),
        "lotto_fornitore": campo_singolo(modulo, "lotto_fornitore").strip(),
        "data_ricezione": campo_singolo(modulo, "data_ricezione").strip(),
        "scadenza": campo_singolo(modulo, "scadenza").strip(),
    }
    errori: list[str] = []
    for chiave_campo, etichetta in (
        ("ingrediente", "ingrediente"),
        ("fornitore", "fornitore"),
        ("lotto_fornitore", "lotto del fornitore"),
    ):
        if not valori[chiave_campo]:
            errori.append(f"Inserisci il {etichetta}.")
    ricezione = None
    scadenza = None
    try:
        ricezione = parse_data(valori["data_ricezione"])
    except ValueError as e:
        errori.append(f"Data di ricezione: {e}.")
    try:
        scadenza = parse_data(valori["scadenza"])
    except ValueError as e:
        errori.append(f"Scadenza: {e}.")
    if errori:
        return None, errori, valori
    return (
        {
            "ingrediente": valori["ingrediente"],
            "fornitore": valori["fornitore"],
            "lotto_fornitore": valori["lotto_fornitore"],
            "data_ricezione": ricezione,
            "scadenza": scadenza,
        },
        [],
        valori,
    )


def pagina_nuova_materia(
    valori: dict,
    errori: list[str] | None = None,
    msg: str = "",
    errore: str = "",
) -> str:
    errori = errori or []
    avviso_errori = ""
    if errori:
        voci = "".join(f"<li>{esc(x)}</li>" for x in errori)
        avviso_errori = (
            f'<div class="avviso errore"><strong>Controlla i dati:</strong>'
            f"<ul>{voci}</ul></div>"
        )
    contenuto = f"""
<p><a href="/materie">&larr; Materie prime</a></p>
<div class="titolo-pagina"><h1>Registra arrivo materia prima</h1></div>
{avviso_errori}
<form method="post" action="/materie/nuova" class="card">
  <div class="riga-campi">
    <div class="campo">
      <label for="ingrediente">Ingrediente</label>
      <input id="ingrediente" name="ingrediente" required value="{esc(valori["ingrediente"])}">
    </div>
    <div class="campo">
      <label for="fornitore">Fornitore</label>
      <input id="fornitore" name="fornitore" required value="{esc(valori["fornitore"])}">
    </div>
    <div class="campo">
      <label for="lotto_fornitore">Lotto del fornitore</label>
      <input id="lotto_fornitore" name="lotto_fornitore" required value="{esc(valori["lotto_fornitore"])}">
    </div>
  </div>
  <div class="riga-campi">
    <div class="campo">
      <label for="data_ricezione">Data di ricezione</label>
      <input id="data_ricezione" name="data_ricezione" type="date" required value="{esc(valori["data_ricezione"])}">
    </div>
    <div class="campo">
      <label for="scadenza">Scadenza</label>
      <input id="scadenza" name="scadenza" type="date" required value="{esc(valori["scadenza"])}">
    </div>
  </div>
  <button type="submit">Registra</button>
</form>
"""
    return pagina("Nuova materia prima", contenuto, "materie", msg, errore)


def pagina_rintraccia(
    dati: DatiWeb, codice: str = "", msg: str = "", errore: str = ""
) -> str:
    testa = """
<p><a href="/materie">&larr; Materie prime</a></p>
<div class="titolo-pagina"><h1>Rintraccia lotti dal lotto del fornitore</h1></div>
<form class="ricerca" method="get" action="/rintraccia">
  <div class="campo">
    <label for="codice">Lotto del fornitore</label>
    <input id="codice" name="codice" value="%s" placeholder="es. L2345">
  </div>
  <button type="submit">Rintraccia</button>
</form>
""" % esc(codice)

    risultato = ""
    if codice.strip():
        materie = dati.materie.per_lotto_fornitore(codice)
        if not materie:
            risultato = (
                f'<div class="card"><p class="vuoto">Nessuna materia prima con '
                f"lotto fornitore “{esc(codice)}”.</p></div>"
            )
        else:
            blocchi = []
            for materia in materie:
                lotti = dati.lotti.lotti_con_materia(materia.codice)
                stato_m = "SCADUTA" if materia.scaduta() else (
                    f"scade il {data_it(materia.scadenza)}"
                )
                blocchi.append(
                    '<div class="card">'
                    f"<h2 style=\"margin-top:0\">{esc(materia.codice)} — "
                    f"{esc(materia.ingrediente)}</h2>"
                    f"<p>Fornitore: {esc(materia.fornitore)} · "
                    f"Lotto fornitore: {esc(materia.lotto_fornitore)} · "
                    f"Ricevuta: {data_it(materia.data_ricezione)} · "
                    f"{esc(stato_m)}</p>"
                    "<h3>Lotti di produzione che la contengono</h3>"
                    f"{tabella_lotti(lotti, 'Non usata in nessun lotto di produzione.')}"
                    "</div>"
                )
            risultato = "".join(blocchi)
    return pagina("Rintraccia", testa + risultato, "rintraccia", msg, errore)


def intero_o_default(valore: str, predefinito: int, minimo: int = 0) -> int:
    try:
        numero = int(str(valore).strip())
    except (TypeError, ValueError):
        return predefinito
    return numero if numero >= minimo else predefinito


class Gestore(BaseHTTPRequestHandler):
    server_version = "RicettarioWeb/1.0"
    # Evita che una connessione inattiva resti appesa per sempre.
    timeout = 10

    @property
    def dati(self) -> DatiWeb:
        return self.server.dati  # type: ignore[attr-defined]

    def log_message(self, format: str, *args: object) -> None:
        super().log_message(format, *args)

    def invia_html(self, contenuto: str, stato: int = 200) -> None:
        corpo = contenuto.encode("utf-8")
        self.send_response(stato)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(corpo)

    def reindirizza(self, destinazione: str) -> None:
        self.send_response(303)
        self.send_header("Location", destinazione)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def query_singoli(self, parsed) -> dict[str, str]:
        grezza = parse_qs(parsed.query, keep_blank_values=True)
        return {chiave_q: valori[0] for chiave_q, valori in grezza.items()}

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        q = self.query_singoli(parsed)
        percorso = parsed.path
        msg = q.get("msg", "")
        errore = q.get("errore", "")
        try:
            with self.dati.lock:
                self.gestisci_get(percorso, q, msg, errore)
        except Exception:
            traceback.print_exc()
            self.invia_html(
                pagina_errore(500, "Si è verificato un errore interno."), stato=500
            )

    def gestisci_get(
        self, percorso: str, q: dict[str, str], msg: str, errore: str
    ) -> None:
        if percorso == "/":
            self.invia_html(pagina_dashboard(self.dati, msg, errore))
        elif percorso == "/ricette":
            self.invia_html(
                pagina_ricette(self.dati, q.get("q", ""), msg, errore)
            )
        elif percorso == "/ricette/nuova":
            self.invia_html(
                pagina_nuova_ricetta(valori_predefiniti_ricetta(), [], msg, errore)
            )
        elif percorso == "/ricetta":
            self.gestisci_dettaglio_ricetta(q, msg, errore)
        elif percorso == "/lotti":
            filtro = q.get("filtro", "tutti")
            giorni = intero_o_default(q.get("giorni", "3"), 3, minimo=0)
            self.invia_html(
                pagina_lotti(
                    self.dati,
                    filtro,
                    giorni,
                    q.get("q", ""),
                    msg,
                    errore,
                )
            )
        elif percorso == "/lotto/nuovo":
            self.invia_html(pagina_nuovo_lotto_ricetta(self.dati, msg=msg, errore=errore))
        elif percorso == "/lotto":
            self.gestisci_dettaglio_lotto(q, msg, errore)
        elif percorso == "/materie":
            self.invia_html(pagina_materie(self.dati, msg, errore))
        elif percorso == "/materie/nuova":
            self.invia_html(
                pagina_nuova_materia(valori_predefiniti_materia(), [], msg, errore)
            )
        elif percorso == "/rintraccia":
            self.invia_html(
                pagina_rintraccia(self.dati, q.get("codice", ""), msg, errore)
            )
        else:
            self.invia_html(
                pagina_errore(404, "Pagina non trovata."), stato=404
            )

    def gestisci_dettaglio_ricetta(
        self, q: dict[str, str], msg: str, errore: str
    ) -> None:
        ricetta = trova_ricetta(self.dati, q.get("tipo", ""), q.get("titolo", ""))
        if ricetta is None:
            self.invia_html(pagina_errore(404, "Ricetta non trovata."), stato=404)
            return
        n_persone = None
        persone_testo = q.get("persone", "").strip()
        if persone_testo:
            try:
                n_persone = parse_intero(persone_testo)
            except ValueError as e:
                errore = errore or f"Numero di persone non valido: {e}."
        self.invia_html(pagina_ricetta(ricetta, n_persone, msg, errore))

    def gestisci_dettaglio_lotto(
        self, q: dict[str, str], msg: str, errore: str
    ) -> None:
        numero = q.get("numero", "")
        lotto = next(
            (x for x in self.dati.lotti.registro if x.numero == numero), None
        )
        if lotto is None:
            self.invia_html(pagina_errore(404, "Lotto non trovato."), stato=404)
            return
        self.invia_html(pagina_lotto(self.dati, lotto, msg, errore))

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        percorso = parsed.path
        try:
            lunghezza = int(self.headers.get("Content-Length", "0") or "0")
            if lunghezza < 0 or lunghezza > 1_000_000:
                self.invia_html(pagina_errore(413, "Richiesta troppo grande."), 413)
                return
            try:
                corpo = self.rfile.read(lunghezza).decode("utf-8")
            except UnicodeDecodeError:
                self.invia_html(pagina_errore(400, "Dati non validi."), 400)
                return
            modulo = parse_qs(corpo, keep_blank_values=True)
            with self.dati.lock:
                if percorso == "/ricette/nuova":
                    self.gestisci_nuova_ricetta(modulo)
                elif percorso == "/lotto/nuovo":
                    self.gestisci_nuovo_lotto(modulo)
                elif percorso == "/lotto/consuma":
                    self.gestisci_consumo_lotto(modulo)
                elif percorso == "/materie/nuova":
                    self.gestisci_nuova_materia(modulo)
                else:
                    self.invia_html(pagina_errore(404, "Pagina non trovata."), 404)
        except Exception:
            traceback.print_exc()
            self.invia_html(
                pagina_errore(500, "Si è verificato un errore interno."), 500
            )

    def gestisci_nuova_ricetta(self, modulo: dict[str, list[str]]) -> None:
        ricetta, errori, valori = parse_nuova_ricetta(modulo)
        if ricetta is not None and not errori:
            if any(
                r.titolo == ricetta.titolo
                for r in self.dati.ricettario.per_portata(ricetta.tipo)
            ):
                errori.append(
                    f"Esiste già '{ricetta.titolo}' tra i {ricetta.tipo.value}."
                )
        if errori or ricetta is None:
            self.invia_html(pagina_nuova_ricetta(valori, errori), 400)
            return
        try:
            salva_ricetta(ricetta, self.dati.cartella_ricette)
        except OSError as e:
            self.invia_html(
                pagina_nuova_ricetta(valori, [f"Impossibile salvare: {e}"]), 400
            )
            return
        self.dati.ricettario.aggiungi(ricetta)
        self.reindirizza(
            url_percorso(
                "/ricetta",
                tipo=ricetta.tipo.value,
                titolo=ricetta.titolo,
                msg="Ricetta creata.",
            )
        )

    def gestisci_nuovo_lotto(self, modulo: dict[str, list[str]]) -> None:
        passo = campo_singolo(modulo, "passo", "ricetta")
        if passo == "crea":
            self.gestisci_creazione_lotto(modulo)
        else:
            self.gestisci_scelta_materie_lotto(modulo)

    def gestisci_scelta_materie_lotto(self, modulo: dict[str, list[str]]) -> None:
        riferimento = campo_singolo(modulo, "ricetta")
        giorni_testo = campo_singolo(modulo, "giorni", "3")
        tipo_valore, _, titolo = riferimento.partition("|")
        ricetta = trova_ricetta(self.dati, tipo_valore, titolo)
        errori: list[str] = []
        if ricetta is None:
            errori.append("Scegli una ricetta valida.")
        try:
            giorni = parse_intero(giorni_testo)
        except ValueError as e:
            giorni = 3
            errori.append(f"Giorni di conservazione non validi: {e}.")
        if ricetta is not None:
            senza_scorte = [
                nome
                for nome in ricetta.ingredienti
                if not self.dati.materie.disponibili_per(nome)
            ]
            if senza_scorte:
                elenco = ", ".join(senza_scorte)
                errori.append(
                    "Mancano materie prime registrate e non scadute per: "
                    f"{elenco}. Registra prima l'arrivo dal menu Materie prime."
                )
        if errori or ricetta is None:
            self.invia_html(
                pagina_nuovo_lotto_ricetta(
                    self.dati, riferimento, giorni_testo, errori
                ),
                400,
            )
            return
        self.invia_html(pagina_nuovo_lotto_materie(self.dati, ricetta, giorni))

    def gestisci_creazione_lotto(self, modulo: dict[str, list[str]]) -> None:
        tipo_valore = campo_singolo(modulo, "tipo")
        titolo = campo_singolo(modulo, "titolo")
        giorni_testo = campo_singolo(modulo, "giorni")
        ricetta = trova_ricetta(self.dati, tipo_valore, titolo)
        if ricetta is None:
            self.invia_html(
                pagina_nuovo_lotto_ricetta(
                    self.dati, errori=["Ricetta non trovata."]
                ),
                400,
            )
            return
        errori: list[str] = []
        try:
            giorni = parse_intero(giorni_testo)
        except ValueError as e:
            self.invia_html(
                pagina_nuovo_lotto_ricetta(
                    self.dati, errori=[f"Giorni di conservazione non validi: {e}."]
                ),
                400,
            )
            return

        materie: dict[str, MateriaPrima] = {}
        selezioni: dict[int, str] = {}
        for i, nome in enumerate(ricetta.ingredienti):
            codice = campo_singolo(modulo, f"materia_{i}")
            selezioni[i] = codice
            disponibili = self.dati.materie.disponibili_per(nome)
            materia = next((m for m in disponibili if m.codice == codice), None)
            if materia is None:
                errori.append(f"Scegli una materia prima valida per {nome}.")
            else:
                materie[nome] = materia

        if not errori:
            for nome in ricetta.ingredienti:
                if not self.dati.materie.disponibili_per(nome):
                    errori.append(f"Nessuna materia prima disponibile per {nome}.")
        if errori:
            self.invia_html(
                pagina_nuovo_lotto_materie(
                    self.dati, ricetta, giorni, selezioni, errori
                ),
                400,
            )
            return

        try:
            lotto = self.dati.lotti.registra_lotto(
                ricetta,
                giorni,
                materie,
                cartella=self.dati.cartella_tracciabilita,
            )
        except (ValueError, OSError) as e:
            self.invia_html(
                pagina_nuovo_lotto_materie(
                    self.dati,
                    ricetta,
                    giorni,
                    selezioni,
                    [f"Impossibile creare il lotto: {e}"],
                ),
                400,
            )
            return
        self.reindirizza(
            url_percorso(
                "/lotto", numero=lotto.numero, msg="Lotto creato correttamente."
            )
        )

    def gestisci_consumo_lotto(self, modulo: dict[str, list[str]]) -> None:
        numero = campo_singolo(modulo, "numero").strip()
        try:
            self.dati.lotti.consuma(
                numero, cartella=self.dati.cartella_tracciabilita
            )
        except (ValueError, OSError) as e:
            self.reindirizza(
                url_percorso(
                    "/lotto",
                    numero=numero,
                    errore=f"Impossibile consumare il lotto: {e}",
                )
            )
            return
        self.reindirizza(
            url_percorso(
                "/lotto", numero=numero, msg="Lotto segnato come consumato."
            )
        )

    def gestisci_nuova_materia(self, modulo: dict[str, list[str]]) -> None:
        dati_materia, errori, valori = parse_nuova_materia(modulo)
        if errori or dati_materia is None:
            self.invia_html(pagina_nuova_materia(valori, errori), 400)
            return
        try:
            materia = self.dati.materie.registra(
                **dati_materia, cartella=self.dati.cartella_materie
            )
        except (ValueError, OSError) as e:
            self.invia_html(
                pagina_nuova_materia(valori, [f"Impossibile registrare: {e}"]),
                400,
            )
            return
        self.reindirizza(
            url_percorso(
                "/materie",
                msg=f"Materia prima registrata: {materia.codice}.",
            )
        )


class ServerWeb(ThreadingHTTPServer):
    allow_reuse_address = True

    def __init__(self, indirizzo: tuple[str, int], dati: DatiWeb) -> None:
        self.dati = dati
        super().__init__(indirizzo, Gestore)


def crea_server(
    host: str = "127.0.0.1", porta: int = 8000, dati: DatiWeb | None = None
) -> ServerWeb:
    return ServerWeb((host, porta), dati or DatiWeb())


def main(argv: list[str] | None = None) -> None:
    import argparse

    parser = argparse.ArgumentParser(
        description="Interfaccia web per ricettario e tracciabilità dei lotti."
    )
    parser.add_argument("--host", default="127.0.0.1", help="indirizzo di ascolto")
    parser.add_argument("--porta", type=int, default=8000, help="porta HTTP")
    args = parser.parse_args(argv)

    dati = DatiWeb()
    server = crea_server(args.host, args.porta, dati)
    host, porta = server.server_address[:2]
    print(f"Interfaccia web disponibile su http://{host}:{porta}")
    print("Premi Ctrl+C per terminare.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nArresto del server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
