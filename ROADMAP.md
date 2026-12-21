# Roadmap e documento di progetto — Osteria Broccoletti

Documento di riferimento per l'evoluzione dell'applicazione di gestione HACCP
destinata a **osteriabroccoletti.it**. Serve da bussola per le prossime
elaborazioni: descrive obiettivi, architettura, modello dati, funzionalità,
ordine di priorità e criteri di accettazione.

> **Nota:** questo documento è un supporto tecnico-organizzativo, non una
> consulenza legale o alimentare. I requisiti HACCP e i tempi di conservazione
> dei registri vanno validati con il responsabile HACCP e, se necessario, con
> l'ASL competente.

Ultimo aggiornamento: **dicembre 2026**

---

## 1. Visione

Realizzare una **web app HACCP per tablet** che accompagni il lavoro quotidiano
in cucina e sostituisca i registri cartacei, mantenendo:

- **semplicità d'uso** in piedi, con mani occupate e schermo touch;
- **tracciabilità completa** da fornitore → materia prima → produzione → vendita;
- **registri sempre aggiornati** e pronti per un controllo;
- **dati affidabili e immutabili**, con storico delle correzioni;
- **accessibilità da dominio pubblico** `osteriabroccoletti.it` in sicurezza.

L'obiettivo non è solo sostituire la CLI, ma trasformare il progetto in uno
strumento operativo quotidiano per l'osteria.

---

## 2. Stato attuale del progetto (base di partenza)

Funzionalità già presenti:

- **Dominio Python puro**, senza dipendenze esterne:
  - `ricetta.py`: `Portata`, `Ingrediente`, `Ricetta`
  - `ricettario.py`: ricettario, ricerca parziale, salvataggio JSON
  - `tracciabilita.py`: lotti di produzione, consumo, scadenze, provenienza
  - `materie_prime.py`: materie prime, lotti fornitore, disponibilità, rintraccio
  - `testo.py`: normalizzazione e slug
- **Interfaccia CLI** (`main.py`, `ui.py`) con avviso scadenze all'avvio.
- **Interfaccia web** (`web.py`, `stile.css`) con:
  - dashboard e avvisi scadenze;
  - ricettario, ricerca, creazione, adattamento porzioni;
  - lotti: creazione guidata, filtri, consumo, provenienza;
  - materie prime: registrazione, elenco, rintraccio dal lotto fornitore;
  - server `ThreadingHTTPServer`, lock sulle richieste, CSS esterno.
- **Persistenza attuale:** file JSON in `ricette/`, `tracciabilita/`,
  `materie_prime/`.
- **Test:** suite `unittest` con 211 test.
- **Dati di esempio/importati:** ricette, lotti e materie prime, tra cui 3
  articoli importati da una fattura XML con lotto e scadenza.

Limiti attuali rispetto all'obiettivo:

- nessuna autenticazione né gestione ruoli;
- nessun registro pulizie, temperature, non conformità o azioni correttive;
- nessuna acquisizione documenti (DDT da fotocamera, OCR, allegati);
- file JSON adatti allo sviluppo ma non a storico immutabile e concorrenza;
- server web ancora essenziale, non pronto per esposizione pubblica;
- nessuna PWA/ottimizzazione tablet dedicata;
- nessun deploy automatizzato né backup strutturato.

---

## 3. Obiettivi e principi guida

### Obiettivi di prodotto

1. Usare l'app da tablet in cucina con pochi tocchi.
2. Registrare ogni attività HACCP quotidiana senza carta.
3. Conservare documenti e registri in modo verificabile e non alterabile.
4. Avere una dashboard con ciò che scade, manca o richiede attenzione.
5. Integrare fatture/DDT nell'ingresso merci con controllo umano.
6. Poter esportare registri e prove per controlli interni o ASL.

### Principi tecnici

- **Modular monolith:** un'applicazione sola, ma con confini chiari tra
  dominio, persistenza, servizi e interfaccia.
- **Il dominio resta indipendente dall'interfaccia** (nessun `print`/`input`).
- **Server-side first:** logica e validazioni sul server; il client è un'app
  web/PWA.
- **Nessun dato critico senza traccia:** chi, quando, cosa e da dove.
- **Correzioni, non cancellazioni:** si annulla o si rettifica con una nuova
  registrazione collegata alla precedente.
- **Semplicità operativa:** preferire poche dipendenze e tecnologie note, ma
  scegliere strumenti adatti alla produzione quando servono.
- **Fail safe:** meglio un campo da confermare a mano che un dato inventato.

---

## 4. Architettura target

### 4.1 Vista d'insieme

```text
Tablet / Browser (PWA HTML+CSS+JS)
                |
        HTTPS / Reverse proxy
        (Caddy o nginx + TLS)
                |
     Applicazione web Python
     - autenticazione e ruoli
     - pagine / API
     - servizi applicativi
     - acquisizione foto, OCR/vision
                |
     Dominio HACCP (Python puro)
     - ricette, lotti, materie prime
     - registri pulizie/temperature
     - non conformità, azioni correttive
                |
     Persistenza
     - database relazionale (SQLite -> PostgreSQL)
     - archivio documenti/foto su filesystem
     - audit log append-only
```

### 4.2 Moduli consigliati

```text
haccp/
  domain/          # entità e regole pure, riutilizzabili da CLI, web, test
  persistence/     # repository database, migrazioni, query
  services/        # casi d'uso: ingresso merci, registra temperatura, ...
  web/             # routing, form, template, sessione, ruoli
  integrations/    # OCR/vision, import XML/PDF, storage documenti
  jobs/            # promemoria, scadenze, pulizia file temporanei
  static/          # css, js, icone PWA, manifest
  templates/       # HTML lato server
tests/
migrations/        # migrazioni SQL versionate
docs/              # documentazione operativa e decisioni (ADR)
```

### 4.3 Scelte tecniche da confermare (ADR)

Aprire una decisione breve (ADR) per ciascun punto prima di implementarlo:

- **Framework web:** mantenere `http.server` o passare a un framework leggero
  (es. Flask/FastAPI/Starlette) per gestire upload, sessioni, API e template.
  *Consiglio:* passare a un framework leggero in produzione; mantenere il
  dominio invariato.
- **Database:** SQLite in WAL per la prima versione (semplice, backup facile,
  adatto a una singola osteria) e valutare PostgreSQL se serviranno più
  istanze/processi o multi-sede. *In ogni caso* l'immutabilità va garantita
  con regole applicative + trigger/audit, non solo dal tipo di database.
- **Template/UI:** HTML server-side + CSS sono già adatti; aggiungere JavaScript
  solo dove serve (foto, conferma OCR, funzionamento offline).
- **OCR/vision:** servizio esterno (API) o modello locale. Decidere in base a
  costo, privacy dei documenti e qualità su DDT italiani scritti a mano.
- **Deploy:** Linux + reverse proxy con HTTPS + servizio `systemd`; niente
  porta applicativa esposta direttamente a Internet.

---

## 5. Modello dati e immutabilità

### 5.1 Entità principali

**Anagrafiche e accessi**
- `users` (utenti, ruolo, attivo)
- `roles` / permessi: titolare, responsabile HACCP, operatore
- `operators` (se distinto dall'utente di login; firma/nome mostrato nei registri)
- `suppliers` (fornitori)
- `ingredients` (nomi canonici degli ingredienti, unità ammesse)
- `allergens` e relazione con ingredienti/ricette

**Ricettario e produzione**
- `recipes`, `recipe_ingredients`, `recipe_steps`
- `production_lots`
- `production_lot_materials` (collegamento lotto → materia prima usata)
- `raw_material_lots` (equivalente attuale delle materie prime tracciate)
- `raw_material_receipts` e `raw_material_receipt_lines`

**Ingresso merci e documenti**
- `documents`: metadati file (tipo, nome, MIME, hash SHA-256, percorso, caricato da)
- `goods_receipts`: testata ingresso merce (fornitore, data, DDT/fattura, temperatura)
- `goods_receipt_lines`: righe articolo, lotto, scadenza, quantità, esito controllo
- `ocr_extractions`: risultato grezzo OCR/vision, confidenza, stato revisione,
  collegamento al documento e all'operatore che ha confermato

**Registri HACCP**
- `equipment`: frigoriferi, freezer, celle, abbattitori, display, ecc.
- `temperature_points` / `temperature_readings` (valore, unità, esito, ora, operatore)
- `cleaning_areas`, `cleaning_tasks`, `cleaning_records`
- `checklist_templates`, `checklist_runs`, `checklist_answers`
- `non_conformities`, `corrective_actions`
- `labels` / `label_templates` (se si vorrà stampare etichette)
- `training_records`, `pest_control_records`, `water_checks` (fasi successive)

**Sistema e audit**
- `audit_log`: evento append-only (id, timestamp UTC, attore, azione, entità,
  id entità, payload/prima-dopo, IP/user agent se utile)
- `attachments`: foto, DDT, PDF, allegati ai registri
- `sessions` o token di sessione sicuri
- `schema_migrations`: versione DB

### 5.2 Regole di immutabilità e tracciabilità

1. **Registri HACCP append-only:** una volta confermata una lettura/registrazione,
   non si modifica né si cancella. Una correzione crea un nuovo record con
   `corretto_da`/`sostituisce_id` e motivo.
2. **Timestamp generati dal server** in UTC; l'ora locale è solo visualizzazione.
3. **Audit log separato e non modificabile** per ogni operazione rilevante
   (creazione, rettifica, annullamento, consumo, import, accesso ai documenti).
4. **Trigger/permessi DB** che impediscano `UPDATE`/`DELETE` sulle tabelle
   append-only; le anagrafiche modificabili mantengono storico revisioni.
5. **Documenti originali conservati** con hash SHA-256 e metadati; l'OCR non
   sostituisce mai l'immagine originale.
6. **Stati espliciti:** bozza → confermato → rettificato, con attore e motivo.
7. **Backup** coerenti e testati periodicamente; verifica di ripristino.
8. **Nessuna cancellazione fisica** dei dati di tracciabilità; eventuale
   archiviazione dopo i termini di conservazione concordati.

### 5.3 Migrazione da JSON a database

Procedura consigliata:

1. Definire schema e migrazioni SQL versionate.
2. Implementare repository DB mantenendo le stesse operazioni del dominio.
3. Scrivere uno script di import idempotente dai file JSON esistenti, con
   report di righe importate/scartate e controllo dei duplicati.
4. Far girare CLI e web sul nuovo repository con test di equivalenza.
5. Attivare una modalità di verifica con backup dei JSON originali.
6. Solo dopo il collaudo, il DB diventa la fonte unica; i JSON restano
   eventualmente come export/backup di sola lettura.

---

## 6. Funzionalità HACCP da introdurre

### 6.1 Trasversali

- Login con ruoli (titolare/responsabile/operatore) e sessione sicura.
- Dashboard tablet con: scadenze lotti, materie prime in scadenza, controlli
  temperatura mancanti, pulizie del giorno, non conformità aperte.
- Promemoria/notifiche in-app per attività periodiche.
- Firme/operatore associati a ogni registrazione.
- Esportazione PDF/CSV/Excel-like dei registri per periodo e postazione.
- Ricerca globale e filtri per data, area, attrezzatura, fornitore, lotto.

### 6.2 Registro temperature

- Anagrafica attrezzature e punti di misura con intervalli ammessi.
- Registrazioni programmate (es. mattina/sera) e straordinarie.
- Inserimento rapido da tablet con valori numerici e unità.
- Esito automatico: conforme / non conforme / da verificare.
- Se fuori intervallo: richiesta obbligatoria di azione correttiva e nota.
- Storico, grafici semplici, export e calcolo dei controlli mancanti.

### 6.3 Registro pulizie e sanificazione

- Aree, attrezzature e superfici con frequenza e responsabile.
- Checklist giornaliere/settimanali configurabili.
- Registrazione di operatore, ora, prodotto/detergente usato, dosaggio,
  metodo e note; possibilità di foto o firma.
- Gestione "non eseguito" con motivo e azione correttiva.
- Export del registro per periodo.

### 6.4 Ingresso merci e DDT da fotocamera

- Acquisizione foto DDT dal tablet (fotocamera posteriore, più pagine).
- Estrazione automatica dei dati principali e proposta di compilazione.
- **Revisione umana obbligatoria** prima del salvataggio definitivo.
- Collegamento a fornitore, materie prime, lotti, quantità, scadenze,
  temperatura di ricevimento e controllo visivo.
- Creazione automatica di materie prime/lotti tracciati con codice interno.
- Archivio del documento originale e dello stato di revisione.
- Inserimento manuale sempre disponibile come fallback.

### 6.5 Tracciabilità, etichette e richiami

- Provenienza e destinazione di ogni lotto (a monte e a valle).
- Allergeni per ricetta e lotto; etichetta stampabile.
- Ricerca immediata per lotto fornitore, ingrediente o preparazione in caso di
  richiamo o controllo.
- Storico consumi e giacenze (in collegamento con il TODO quantità residue).

### 6.6 Non conformità e azioni correttive

- Registrazione di non conformità (prodotto, attrezzatura, pulizia,
  temperatura, fornitore, altro).
- Azione correttiva, responsabile, scadenza, verifica di efficacia e chiusura.
- Collegamento alla registrazione che l'ha generata.

### 6.7 Altri registri HACCP (fasi successive)

- Formazione del personale e attestati.
- Controllo infestanti, acqua, rifiuti, olio di frittura, manutenzioni.
- Piano di autocontrollo e schede di valutazione del rischio.
- Report periodici e stampe riepilogative per ASL.

---

## 7. Pipeline di acquisizione DDT da fotocamera

### 7.1 Flusso operativo

1. **Cattura:** il tablet apre la fotocamera; l'operatore fotografa il DDT
   (fronte/retro, più pagine). Anteprima, ritaglio leggero, riordino pagine.
2. **Caricamento:** upload autenticato; salvataggio del documento originale
   con hash e metadati.
3. **Estrazione:** OCR/vision estrae fornitore, numero/data documento, righe
   articolo (descrizione, codice, quantità, unità, lotto, scadenza) e
   confidenza per campo.
4. **Revisione:** schermata di conferma mostra foto e campi estratti;
   l'operatore corregge/completa e associa gli articoli alle materie prime.
5. **Controllo merce:** temperatura, integrità confezioni, corrispondenza,
   eventuale esito e note.
6. **Conferma transazionale:** crea ingresso merce, lotti/materie prime,
   registrazioni HACCP e audit log; allega il documento originale.
7. **Fallback:** se la foto/OCR fallisce, inserimento manuale con possibilità
   di allegare comunque la foto.

### 7.2 Dati estratti per riga

Campi minimi da proporre in revisione:

- fornitore, numero DDT, data DDT;
- descrizione articolo, codice articolo (se presente);
- quantità e unità di misura;
- lotto fornitore e scadenza (se presenti sul DDT);
- temperatura di ricevimento (inserita dall'operatore);
- confidenza OCR e flag "da verificare".

### 7.3 Requisiti di qualità e sicurezza

- **Human-in-the-loop obbligatorio**: nessun dato OCR entra nei registri senza
  conferma esplicita (salvo eventuale automazione futura per campi sicuri).
- **Idempotenza:** evitare doppio import dello stesso DDT (fornitore + numero +
  data, con avviso di possibile duplicato).
- **Privacy:** i DDT possono contenere dati personali; accesso ristretto,
  cifratura dei backup, conservazione secondo policy, log degli accessi.
- **Tracciabilità dell'OCR:** salvare provider/modello, data, esito grezzo e
  chi ha corretto cosa.
- **Prestazioni tablet:** compressione/ridimensionamento lato client prima
  dell'upload e feedback di avanzamento.

---

## 8. Esperienza tablet e PWA

- Layout ottimizzato per touch: aree cliccabili grandi, pochi passaggi,
  inserimento numerico rapido, contrasto elevato.
- `manifest.webmanifest` + service worker per installazione su home screen e
  cache degli asset statici.
- Possibile modalità offline in una fase successiva: salvataggio locale delle
  bozze/registrazioni e sincronizzazione con gestione conflitti. Priorità
  iniziale: interfaccia utilizzabile anche con connessione instabile, senza
  promettere offline completo finché il modello di sincronizzazione non è
  solido.
- Lingua: italiano; date e unità in formato italiano.
- Accessibilità: etichette esplicite, navigazione da tastiera dove utile,
  messaggi di errore chiari.

---

## 9. Hosting su osteriabroccoletti.it

- **DNS e TLS:** dominio puntato al server; certificato HTTPS automatico
  (Let's Encrypt) tramite reverse proxy (Caddy o nginx). Forzare HTTPS.
- **Rete:** applicazione in ascolto solo su localhost/rete interna; il proxy
  pubblica 80/443. Firewall e aggiornamenti di sistema.
- **Processo:** servizio `systemd` con riavvio automatico e log; utente di
  servizio dedicato senza privilegi di root.
- **Configurazione e segreti:** variabili d'ambiente o file con permessi
  ristretti; nessuna password/chiave nel repository.
- **Dati:** directory dati e backup fuori dalla web root, permessi minimi.
- **Backup:** backup automatici cifrati e test di ripristino periodico.
- **Osservabilità:** log applicativi, controllo spazio disco, health check,
  avvisi su errori.
- **Aggiornamenti:** procedura di deploy ripetibile; migrazioni DB prima del
  riavvio; possibilità di rollback.
- **Sicurezza applicativa:** protezione CSRF sui form, escaping output,
  limiti upload, validazione MIME/estensioni, rate limiting login, cookie
  `Secure`/`HttpOnly`/`SameSite`, policy di password/2FA per ruoli sensibili.

---

## 10. Roadmap a fasi

Le fasi sono ordinate per priorità, ma alcune attività possono sovrapporsi.
Ogni fase si considera chiusa quando i criteri di accettazione sono soddisfatti
e i test passano.

### Fase 0 — Stabilizzazione e fondamenta (prossimo passo)

**Obiettivo:** preparare il progetto a crescere senza rompere il dominio.

Attività:
- Decisioni architetturali di base (framework web, DB, auth, hosting) in ADR.
- Estrarre il dominio attuale in struttura modulare mantenendo i test verdi.
- Introdurre database (SQLite) con migrazioni versionate e repository.
- Script di import dai JSON esistenti + test di non regressione.
- Configurazione di base per deploy: reverse proxy HTTPS, `systemd`, backup.

Criteri di accettazione:
- CLI e web funzionano sul nuovo storage con parità di funzionalità.
- Import JSON verificato su copia dei dati reali.
- HTTPS attivo su dominio di test/staging o ambiente pronto al deploy.
- Suite di test ampliata per persistenza e migrazioni.

### Fase 1 — Accesso, ruoli e PWA tablet

**Obiettivo:** applicazione sicura e usabile in cucina.

Attività:
- Login, logout, sessioni, ruoli titolare/responsabile/operatore.
- Audit log delle azioni principali.
- Layout tablet responsive, manifest PWA, asset statici, icone.
- Dashboard con avvisi e attività del giorno.
- Protezione CSRF, header di sicurezza, rate limiting login.

Criteri di accettazione:
- Un operatore può accedere da tablet e registrare un'azione tracciata.
- Un utente non autorizzato non accede a dati o funzioni riservate.
- App installabile/aggiungibile alla home del tablet.

### Fase 2 — Registri temperature e pulizie

**Obiettivo:** sostituire i primi registri cartacei quotidiani.

Attività:
- Anagrafica attrezzature/punti temperatura e aree pulizia.
- Registro temperature con soglie, esiti e azioni correttive.
- Registro pulizie con checklist, prodotti, operatori e firma.
- Promemoria e dashboard controlli mancanti.
- Export PDF/CSV per periodo.

Criteri di accettazione:
- Registrazioni giornaliere complete da tablet in pochi tocchi.
- Fuori soglia bloccano la chiusura senza azione correttiva/nota.
- Export leggibile e filtrabile per periodo.

### Fase 3 — Ingresso merci e DDT da fotocamera

**Obiettivo:** velocizzare l'ingresso merci e collegarlo alla tracciabilità.

Attività:
- Acquisizione foto multi-pagina da tablet e archivio documenti.
- Pipeline OCR/vision con estrazione strutturata e confidenza.
- Schermata di revisione umana e correzione campi.
- Creazione transazionale di ingresso merce, materie prime/lotti e audit.
- Deduplica DDT e fallback manuale.
- Temperatura e controllo visivo in ingresso.

Criteri di accettazione:
- Un DDT reale viene fotografato, estratto, corretto e confermato.
- I lotti creati sono tracciabili e collegati al documento originale.
- Nessun dato OCR viene salvato senza conferma.
- Upload/errore non lasciano dati parziali inconsistenti.

### Fase 4 — Completamento tracciabilità, allergeni ed etichette

**Obiettivo:** gestione completa richiami e informazioni al consumatore.

Attività:
- Allergeni su ingredienti/ricette e propagazione ai lotti.
- Etichette stampabili (numero lotto, preparazione, produzione, scadenza,
  allergeni).
- Vista richiamo: da lotto fornitore a tutti i prodotti e viceversa.
- Quantità ricevute/residue e scarico produzione (TODO esistente).
- Scadenza lotto guidata dalla materia prima con scadenza più vicina.

Criteri di accettazione:
- Ricerca inversa completa in caso di richiamo.
- Etichetta generata e stampabile da tablet.
- Giacenze coerenti dopo produzione e rettifiche.

### Fase 5 — Conformità, report e completezza HACCP

**Obiettivo:** rendere l'app pronta per controlli e gestione periodica.

Attività:
- Non conformità e azioni correttive con verifica di efficacia.
- Formazione, infestanti, acqua, rifiuti, olio frittura, manutenzioni.
- Report periodici, riepiloghi mensili e stampe per ASL.
- Firma operatore/verifica responsabile e blocco registri chiusi.
- Retention policy e archiviazione.

Criteri di accettazione:
- Un periodo di esercizio simulato produce registri completi ed esportabili.
- Ogni rettifica è tracciata e ricostruibile.

### Fase 6 — Affinamenti e scala

- Offline/sincronizzazione avanzata se realmente necessaria.
- Valutazione PostgreSQL/multi-sede, notifiche push, integrazione fatture.
- Metriche operative, ricerca avanzata, automazioni e dashboard analitiche.
- Manutenzione sicurezza, aggiornamenti dipendenze e test di ripristino.

---

## 11. Testing e qualità

- Mantenere la suite `unittest` veloce e senza dipendenze esterne dove possibile.
- Aggiungere test per:
  - repository e migrazioni DB (incluso import JSON);
  - regole di immutabilità/audit e autorizzazioni;
  - servizi HACCP (temperature, pulizie, non conformità);
  - parsing DDT, validazione OCR e flusso di conferma;
  - upload, percorsi non autorizzati e CSRF;
  - test end-to-end del flusso tablet.
- Usare dati di test anonimizzati; non caricare documenti reali nel repository.
- Eseguire i test prima di ogni commit e in pipeline di deploy.
- Definire test di backup/ripristino periodici, non solo teorici.

---

## 12. Rischi e punti aperti

| Rischio / decisione | Impatto | Azione |
|---|---|---|
| OCR impreciso su DDT manoscritti | Dati errati in ingresso | Revisione umana obbligatoria, confidenza, fallback manuale |
| Privacy documenti e foto | Dati personali esposti | Accesso ristretto, storage sicuro, retention, cifratura backup |
| Modifica/cancellazione accidentale registri | Perdita di validità HACCP | Append-only, trigger, audit, backup |
| Perdita dati/singolo server | Fermo operativo | Backup automatici, test ripristino, monitoraggio |
| Crescita senza struttura | Codice difficile da mantenere | Moduli chiari, ADR, test, migrazioni versionate |
| Requisiti ASL variabili | Non conformità | Validazione con responsabile HACCP e consulente |
| Connessione instabile in cucina | Registrazioni perse | Salvataggio bozze locale/UX tollerante, poi offline mirato |
| Costi/limiti OCR cloud | Costi o dipendenza | Valutare modello locale o provider sostituibile |

---

## 13. Collegamento con il TODO attuale

Il `readme.md` contiene il backlog storico. Le voci esistenti si collocano così:

- **Tracciabilità**
  - Avviso scadenze all'avvio: fatto.
  - Quantità ricevute/residue e scarico produzione: Fase 4.
  - Scadenza lotto legata alla materia prima: Fase 4.
  - Allergeni ed etichetta: Fase 4.
  - Operatore e registro operazioni: Fase 1 (audit) e Fase 5.
  - Numero lotto con contatore/istante condiviso: Fase 0/4.
- **Ricettario**
  - Modifica/eliminazione ricette: dopo Fase 0, con revisioni e audit.
  - Elenco unico ingredienti: Fase 0/1.
  - Lista della spesa, costi, tempi/tag, export schede: dopo il core HACCP.
- **Robustezza e tecnica**
  - Report file illeggibili: superato in parte con DB e import.
  - Backup datato: Fase 0.
  - Test input simulato: mantenere e ampliare.
  - SQLite/DB: Fase 0.
  - Interfaccia alternativa web: fatto, da evolvere in PWA.

---

## 14. Convenzioni per i prossimi sviluppi

- Una funzionalità nuova parte da questo documento: aggiornare fase/backlog e
  criteri di accettazione.
- Mantenere il dominio senza dipendenze da HTTP, template o database diretto.
- Salvare le decisioni importanti in `docs/adr/` (una decisione per file).
- Ogni modifica al modello dati passa da una migrazione versionata e testata.
- Non committare dati reali sensibili, credenziali, foto di documenti o backup.
- Preferire modifiche piccole e verificabili, con test e messaggio di commit
  chiaro.
- Aggiornare `ROADMAP.md` e `readme.md` quando cambia una scelta di prodotto o
  architettura.

### Definition of Done per una funzionalità

- Requisiti e criteri di accettazione chiari.
- Implementazione dominio + persistenza + interfaccia.
- Validazioni lato server e gestione errori.
- Permessi/ruoli verificati.
- Audit log per operazioni rilevanti.
- Test automatici e prova manuale su viewport tablet.
- Documentazione/roadmap aggiornata.
- Backup e migrazioni compatibili.

---

## 15. Prossimi passi immediati suggeriti

1. Scrivere l'ADR su **framework web**, **database** e **autenticazione**.
2. Preparare lo schema SQL iniziale e l'import dei JSON esistenti.
3. Attivare un ambiente di staging con HTTPS su sottodominio o dominio di test.
4. Implementare login, ruoli e audit log.
5. Realizzare il **registro temperature** come primo registro HACCP completo,
   seguito dal **registro pulizie**.
6. In parallelo, raccogliere 3–5 foto reali di DDT per tarare requisiti e
   qualità dell'OCR prima di scegliere il provider.
