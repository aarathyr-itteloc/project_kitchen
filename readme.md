# Ricettario e tracciabilità

Applicazione da terminale e da browser in Python per gestire un **ricettario** e la **tracciabilità dei lotti** di produzione, con il collegamento alle **materie prime** usate.

> **Stato del progetto:** questo è un punto di partenza, non un prodotto finito. Il nucleo funziona e ha dei test, ma la struttura è pensata per crescere in un progetto più ampio. Le funzionalità ancora da aggiungere sono nella sezione [TODO](#todo).

## Funzionalità

### Ricettario

- **Crea una nuova ricetta** in modo guidato: titolo, portata, numero di persone, ingredienti (quantità decimale e unità di misura) e procedimento. Prima del salvataggio mostra un riepilogo e chiede conferma.
- **Cerca una ricetta** per titolo o per ingrediente, anche con testo parziale (senza distinguere maiuscole).
- **Visualizza le ricette per portata** (antipasto, primo, secondo, contorno, dolce), in ordine alfabetico.
- **Adatta una ricetta a *n* persone**: calcola le quantità per un altro numero di persone, senza modificare la ricetta originale.

### Tracciabilità dei lotti

- **Crea un nuovo lotto** di produzione: numero lotto generato dal programma, data di creazione, scadenza calcolata dai giorni di conservazione e materie prime usate.
- **Mostra tutti i lotti**, in ordine di scadenza.
- **Cerca tutti i lotti di una preparazione** (anche con il nome parziale, senza distinguere le maiuscole).
- **Lotti scaduti** e **lotti in scadenza** entro un numero di giorni a scelta.
- **Consuma un lotto**: lo segna come consumato registrando data e ora. Il lotto non viene cancellato e resta nello storico.
- **Storico dei lotti consumati**.
- **Provenienza di un lotto**: elenca per ogni ingrediente la materia prima usata (a monte).

### Materie prime

- **Registra l'arrivo** di una materia prima: ingrediente, fornitore, lotto del fornitore, data di ricezione e scadenza. Il programma assegna un codice interno.
- **Mostra le materie prime** registrate.
- **Rintraccia i lotti dal lotto del fornitore**: dato il numero di lotto indicato dal fornitore, mostra tutti i lotti di produzione che contengono quella materia prima (a valle, utile in caso di richiamo).
- **Collegamento obbligatorio:** non si può creare un lotto se per ogni ingrediente della ricetta non c'è una materia prima registrata e non scaduta. Le materie prime sono proposte in ordine di scadenza.

### Interfaccia web

- **Stesse funzionalità del terminale:** dashboard con avvisi di scadenza, ricettario (consultazione, ricerca parziale, creazione, adattamento per numero di persone), lotti (creazione guidata, filtri, consumo, provenienza) e materie prime (registrazione, elenco, rintraccio dal lotto del fornitore).
- **Nessuna dipendenza in più:** usa solo `http.server` della libreria standard e riusa il dominio esistente.
- **Pagine leggibili e responsive:** funziona anche da telefono o tablet sulla stessa rete, se il server ascolta su `0.0.0.0`.

## Requisiti

- Python 3.10 o superiore
- Nessuna dipendenza esterna: solo libreria standard

## Avvio

Dalla cartella del progetto:

```sh
./main.sh
```

Se lo script non è eseguibile: `chmod +x main.sh`.

### Avvio dell'interfaccia web

```sh
./web.sh
```

Oppure direttamente, indicando porta e indirizzo se serve:

```sh
python3 web.py --porta 8000 --host 127.0.0.1
```

Poi apri `http://127.0.0.1:8000` nel browser. Il valore predefinito di `--host` è `127.0.0.1` (solo questo computer); usa `--host 0.0.0.0` per renderlo raggiungibile dalla rete locale. Il server gestisce più connessioni in parallelo, ma le richieste che leggono e modificano i dati sono serializzate da un lock interno.

Ad ogni avvio il programma carica i dati dalle cartelle `ricette/`, `tracciabilita/` e `materie_prime/`. Le cartelle delle ricette, dei lotti e delle materie prime vengono create se mancano. Terminale e web usano gli stessi file JSON e possono essere usati in momenti diversi (non contemporaneamente).

## Struttura del progetto

| File | Contenuto |
|---|---|
| `main.py` | Punto di ingresso: carica i dati e avvia il menu |
| `ui.py` | Menu e interazione con l'utente (solo `input` e `print`) |
| `web.py` | Interfaccia web con `http.server`, pagine HTML e form |
| `stile.css` | Foglio di stile dell'interfaccia web |
| `ricetta.py` | `Portata`, `Ingrediente`, `Ricetta` |
| `ricettario.py` | `Ricettario` (ricette per portata e titolo), caricamento e salvataggio |
| `tracciabilita.py` | `Lotto`, `RegistroLotti`, caricamento e salvataggio |
| `materie_prime.py` | `MateriaPrima`, `RegistroMaterie`, caricamento e salvataggio |
| `testo.py` | Funzioni di supporto per nomi e confronti di testo |

Il dominio (ricette, lotti, materie prime) non usa mai `input` né `print`: l'interfaccia è separata, quindi la logica si testa senza interazione e potrà essere riusata con un'interfaccia diversa.

## Formato dei dati

Ogni elemento è un file JSON in una cartella dedicata.

**Ricetta** (`ricette/`):

```json
{
  "titolo": "Carbonara",
  "tipo": "primo",
  "persone": 4,
  "ingredienti": {
    "spaghetti": { "quantita": 400, "unita": "g" },
    "guanciale": { "quantita": 150, "unita": "g" },
    "uova": { "quantita": 4 }
  },
  "procedimento": ["Rosola il guanciale", "Cuoci la pasta"]
}
```

**Lotto di produzione** (`tracciabilita/`):

```json
{
  "numero": "Carbonara05122026143012",
  "ricetta": "Carbonara",
  "data_creazione": "2026-12-05T14:30:12",
  "scadenza": "2026-12-08",
  "data_consumo": null,
  "materie_prime": {
    "guanciale": "MP-guanciale-01122026-1",
    "uova": "MP-uova-04122026-1"
  }
}
```

**Materia prima** (`materie_prime/`):

```json
{
  "codice": "MP-guanciale-01122026-1",
  "ingrediente": "guanciale",
  "fornitore": "Salumificio Rossi",
  "lotto_fornitore": "L2345",
  "data_ricezione": "2026-12-01",
  "scadenza": "2027-01-15"
}
```

Date in formato ISO 8601. `data_consumo` è `null` finché il lotto è disponibile.

## Scelte di progetto

- **Un file JSON per elemento:** leggibile e modificabile a mano, facile da copiare e da mettere sotto controllo di versione.
- **Scrittura sicura:** ogni file viene scritto prima in un file temporaneo e poi rinominato, così un'interruzione non lascia file a metà.
- **Niente cancellazioni nella tracciabilità:** lotti e materie prime non si eliminano, perché servono a ricostruire la storia. Un lotto consumato resta nello storico.
- **Errori espliciti:** un file malformato ferma il caricamento e indica quale file è sbagliato. Per i dati di tracciabilità è preferibile a saltarlo in silenzio.
- **Compatibilità all'indietro:** i file dei lotti creati prima dell'introduzione di `data_consumo` o `materie_prime` si caricano comunque, con quei campi vuoti.


## Limiti noti

- Le quantità delle materie prime non sono tracciate: una materia prima resta selezionabile fino alla scadenza anche se è finita.
- La scadenza di un lotto è scelta dall'utente e può superare quella della materia prima più prossima alla scadenza.
- I nomi degli ingredienti devono coincidere tra ricette e materie prime (le differenze di maiuscole e di spazi sono ignorate).
- Due lotti della stessa preparazione creati nello stesso secondo hanno lo stesso numero: il secondo viene rifiutato.
- Non c'è gestione di più utenti né di accessi concorrenti agli stessi file.

## TODO

Promemoria delle funzionalità da aggiungere, circa in ordine di priorità.

### Tracciabilità

- [x] Avviso all'avvio con i lotti scaduti e quelli in scadenza (oggi e domani)
- [ ] Quantità ricevuta e residua delle materie prime, con scarico a ogni produzione
- [ ] Limitare (o segnalare) la scadenza del lotto in base alla materia prima che scade per prima
- [ ] Allergeni per ingrediente, riportati su ricetta e lotto
- [ ] Etichetta del lotto stampabile (numero, preparazione, produzione, scadenza, allergeni)
- [ ] Operatore che crea e consuma il lotto, e registro delle operazioni (log)
- [ ] Numero lotto con contatore giornaliero e un solo istante condiviso con la data di creazione

### Ricettario

- [ ] Modifica ed eliminazione delle ricette, con aggiornamento del file
- [x] Ricerca parziale per titolo e per ingrediente
- [ ] Elenco unico dei nomi degli ingredienti, per evitare differenze tra ricette e materie prime
- [ ] Lista della spesa da più ricette, con somma degli ingredienti uguali e conversione delle unità (g/kg, ml/l)
- [ ] Costo per porzione, con un prezzo per ingrediente
- [ ] Tempi di preparazione, tag (per esempio vegetariano, senza glutine) e note
- [ ] Esportazione delle schede ricetta in Markdown o HTML

### Robustezza e tecnica

- [ ] Report dei file illeggibili all'avvio, con caricamento del resto dove ha senso (per le ricette; per i lotti decidere con cura)
- [ ] Backup datato delle cartelle dei dati
- [ ] Test dell'interfaccia con input simulato
- [ ] Valutare SQLite al posto dei file JSON se i dati diventano molti
- [x] Interfaccia alternativa (finestra o web) riusando il dominio esistente
