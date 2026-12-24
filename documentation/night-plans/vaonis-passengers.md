# Vespera Passengers: scrivere e verificare un piano sul telescopio

**Verifica e piano di lavoro · 24 dicembre 2026** · [RC4, commit 01c06e4](https://github.com/popoloni/astropy/commit/01c06e4c3168156b9e5efbfbaf08ef0193164376) · [Guida attuale](README.md) · [Verifica offline](audit-rc4-vaonis.py)

**RC5 · esito attuale.** Importazione A, B e multi-notte confermate su iPhone. [Procedura aggiornata](README.md#orion). Le ipotesi e le limitazioni delle versioni precedenti vanno lette nel loro contesto storico.

**Prove storiche, fino alla V2.5:** [piano generico o legato e confronto su iOS](README.md#orion). L’utente ha confermato il caricamento delle bozze V1 e V2 in Singularity. Con la V2.1 una bozza è stata riletta dal server ma non è visibile sul telefono. Le procedure precedenti sono riportate per ricostruire le prove, non per scegliere il formato da inviare.

**Obiettivo: scrivere un piano di AstroScope nella memoria del Passengers e verificarne la presenza sullo strumento.** Non occorre aspettare la prima posa, seguire l’esecuzione o comandare la montatura. Se il deposito è separabile dall’attivazione, quest’ultima può rimanere a Singularity. Se invece l’invio abilita la partenza automatica, va dichiarato prima della conferma: non è un semplice salvataggio.

**Esito verificato sul Passengers:** con Singularity iOS 1.40.9 e firmware 3.5.3, solo dopo **Start plan → Delete and start** il nuovo piano è comparso sullo strumento, già programmato e in attesa. [Prova M45](#save-only). È coerente con il client Android 1.40.7: l’invio porta il piano completo, non solo il suo ID. Sul Mini il piano diventa eseguibile nella coda; sul Passengers è un’operazione corrente. Nessuna evidenza di una coda di bozze inattive. **Resta da verificare la scrittura da AstroScope**, non il significato dei pulsanti dell’app.

### Dove finisce il piano?

| Azione | Destinazione ed effetto | Evidenza |
|---|---|---|
| **Save draft** in AstroScope | File locale riapribile da AstroScope. | [Gestione delle bozze RC4](../../mobile_app/night_files.py#L145) |
| **Save** in Singularity | Libreria dell’app e sincronizzazione con il profilo Orion. L’app può conservare la bozza anche se la sincronizzazione fallisce. Non è una ricevuta del telescopio. | [Editor](#apk-1) → [creazione](#apk-2) o [modifica](#apk-3) sul [profilo](#apk-4) → [copia locale](#apk-5), anche [non sincronizzata](#apk-6). [Riapertura dal database](#apk-7). |
| **Start plan** in Singularity | Il client ordina i target, costruisce il messaggio completo con orari, parametri o riferimenti e lo invia al telescopio. Non manda solo l’ID di una bozza già depositata. | [Dettaglio](#apk-8) → [costruzione](#apk-9) → [invio](#apk-10) → [API dello strumento](#apk-11). |
| **Standby** del piano | Piano già attivato, in attesa dell’orario. Non equivale a una bozza da attivare né al semplice standby dello strumento. | [Tutorial integrato](#apk-12), [indicatore di piano in corso](#apk-13), [strumento occupato](#apk-14). |

**Verifica incrociata.** Nei tre DEX dell’APK risultano tre percorsi letterali sotto `planner/`: [getPlanObservation](#apk-15) legge una singola osservazione per ID, [startPlan](#apk-11) attiva il piano, [stopPlan](#apk-16) lo interrompe. Né il [messaggio](#apk-17) né i [target](#apk-18) espongono un’opzione per memorizzare senza eseguire. Il collegamento a uno specifico strumento per i piani avanzati [limita dove usarli](#apk-19), non dimostra dove sono salvati.

La [guida Vaonis](https://vaonis.com/blogs/travel-journal/a-comprehensive-guide-to-using-plan-my-night) distingue preparazione senza strumento e avvio connesso. I [JSON nella memoria accessibile via FTP](https://support.vaonis.com/portal/en/kb/articles/how-to-locate-your-observation-images-in-the-telescope-s-saved-files-31-7-2024) descrivono immagini acquisite, non un formato documentato d’importazione. Queste evidenze riguardano il client esaminato: non escludono una funzione diversa su iOS o nel firmware.

**Non provare un avvio seguito da arresto, nemmeno con data futura.** Il [pulsante di avvio](#apk-20) apre una [conferma](#apk-21) che [avverte della cancellazione dei risultati precedenti](#apk-22). L’arresto non è un annullamento della scrittura.

## 1. Verifica della base reale

Il funzionamento sul Mini fisico è confermato dall’utilizzatore. La verifica di RC4 sul codice, sul pacchetto e sui simulatori è distinta dalla successiva lettura fisica Vaonis descritta in V0. Il branch locale e remoto coincidevano su `01c06e4`. Ho controllato il [digest pubblicato](../../downloads/AstroScope-Balcony-1.5.0-beta.1-RC4-iOS.zip.sha256) dello [ZIP RC4](../../downloads/AstroScope-Balcony-1.5.0-beta.1-RC4-iOS.zip) e confrontato i 70 file Python, JS e HTML dell’archivio con il clone: nessuna differenza. L’archivio di riferimento è quello in **downloads**, non una build precedente nella radice.

**44 test superati** nelle otto suite indicate in fondo. Tra i casi coperti: calcolo con i limiti impostati, coda già occupata e modificata, conferma monouso, risposta persa, riconnessione, mezzanotte, cambio d’ora e rilancio dell’host. [Test del Mini](../../tests/test_mini_sync.py#L138) · [Test di trasferimento](../../tests/test_night_files.py#L184).

| Percorso RC4 verificato | Cosa trasferire al Passengers | Cosa non trasferire |
|---|---|---|
| [Profilo Mini Alt/Az](../../mobile_app/mini_sync.py#L87): minimo continuo automatico di 60/90 minuti secondo SQM o Bortle, elevato se necessario dalla soglia di visibilità; minimo fisso opzionale e limite 1–6 oggetti | Imporre i vincoli **prima** del punteggio. Tenere separati visibilità totale, durata continua, residuo e preparazione. | Le soglie di qualità scelte per il Mini non sono limiti Vaonis. Non applicarle per default al Passengers. |
| [Coda](../../mobile_app/mini_sync.py#L134): conteggio dei campi da mezzogiorno a mezzogiorno locale; ricalcolo dopo l’ultimo piano con controllo delle variazioni | Conservare sera, fuso, posizione e istanti UTC. Invalidare l’anteprima se cambia la situazione riletta. | Niente comando “aggiungi in coda” Vaonis senza prova. Non confondere gli slot per catture multi-notte con il numero di target. |
| [Notte e messaggio](../../mobile_app/mini_sync.py#L534): minuti interni, riferimento serale anche per soli target dopo mezzanotte, campi manuali, hardware opzionale | Date complete e confronto degli orari effettivi prima della conferma. | Non usare `scheduleTime`, identificativi, AR in ore, indici di posa o WebSocket/Protobuf del Mini. |
| [Controllo](../../mobile_app/mini_sync.py#L778) e [invio](../../mobile_app/mini_sync.py#L955): identità tramite piani sincronizzati, ruolo, attività, conflitti, conferma di 180 s legata a job/sito/host e revisione | Una conferma per una versione esatta di piano e strumento. Nuovo controllo subito prima dell’unica scrittura. | Non richiedere un vecchio piano o il MAC del Mini. Il limite di 12 ore non è una regola Vaonis. La conferma locale non attribuisce il controllo dell’apparato. |
| [Rilettura](../../mobile_app/mini_sync.py#L803): ricevuta prima di 16100, elenco 16102 e dettaglio 16103 per ID, poi nuova lettura se risposta ambigua | Separare **accettato**, **verificato**, **incerto** ed **eseguito**. Recuperare dopo il riavvio senza necessità del job originale. | Non condividere la ricevuta `mini-sync-1` né inferire che Vaonis restituisca tutte le impostazioni. Un ACK o un nome uguale non bastano. |

Per manutenzione: l’ingresso attivo è [Transfers](../../mobile_app/night_files.py#L108) → [MiniTransfers](../../mobile_app/mini_sync.py#L927); non il vecchio percorso completo di [dwarf_transfer.py](../../mobile_app/dwarf_transfer.py). RC4 ne usa alcuni costruttori ma ha sostituito parte del protocollo, della verifica e del recupero. Non riportare nel nuovo codice i criteri della beta iniziale.

## 2. Cosa manca davvero sul Passengers

### Il pianificatore non applica ancora i vincoli dell’editor

Prova con il codice RC4, profilo vuoto: Milano, posizione principale, sera **17/12/2026**, Europe/Rome, civile, Alt/Az, pose 10 s, preparazione 120 s, multi-notte e deduplicazione attive. Il Mini risolve Auto in 90 minuti e massimo 6 oggetti. Gain predefinito: è un confronto di pianificazione, non di prontezza all’invio.

| Strategia | Mini: blocchi / sotto 10 min | Passengers: blocchi / sotto 5 min | Passengers: ulteriori blocchi sotto 5 min se si usano minuti interi |
|---|---:|---:|---:|
| Longest duration | 3 / 0 | 10 / 3 | 0 |
| Best imaging window | 4 / 0 | 21 / 4 | 1 |
| Fewest mosaic panels | 3 / 0 | 14 / 3 | 1 |

La beta iniziale dava 13 blocchi Mini di cui 4 brevi nella prima riga; RC4 ha risolto quel problema **nel calcolo**, non solo nella scheda. Sul Passengers il [controllo successivo](../../analysis/plan_export.py#L85) lascia ancora, per esempio, NGC 2392 a 10 s. In Best imaging window **M51 dura 310 s, ma 06:26:41–06:31:51 diventa 06:27–06:31, solo 240 s**. La griglia al minuto è un’ipotesi per la trascrizione, da verificare su iOS, non un vincolo dimostrato del firmware. Non scartare silenziosamente questi blocchi: cercare un’altra posizione valida nello stesso intervallo o motivare l’esclusione.

### Identità dei bersagli: la base esiste già

Ho incrociato [il catalogo base](../../catalogs/objects.json) con [quello incluso in Singularity Android 1.40.7](#apk-23). **421 ID unici comuni su 421, e per ciascuno coincidono anche AR, Dec e tipo**. Non sono file identici in tutti i campi. Nel [merge](../../catalogs/json_catalog.py#L230) si aggiungono sorgenti diverse; nella [costruzione dell’oggetto](../../catalogs/json_catalog.py#L350) l’ID non viene conservato per lo [snapshot](../../analysis/plan_export.py#L16). Risultato: nessun `catalogId` valorizzato nei blocchi della prova.

Il catalogo attivo contiene 280 oggetti: **173** hanno un centro univoco uguale a quello di una voce Vaonis a sei decimali, **107** no. È un controllo di copertura, non un algoritmo di identificazione: un gruppo può persino avere il centro di un suo membro. Preservare la provenienza **prima** della fusione, invece di indovinare l’ID dal nome o dalla vicinanza. Il confronto non certifica la versione installata su iOS.

### Camera: un valore automatico non è una coppia fissa

[Le regole dell’app](#apk-24) filtrano per modello, filtro, ID e tipo e [sovrappongono i valori non nulli](#apk-25). Esempio verificato per M42, tipo ODE, modello `vespera1ed`, senza override manuali, nelle [regole della build](#apk-26):

| Filtro rilevato | Posa | Gain | Ordine del polinomio di fondo |
|---|---:|---:|---:|
| NONE | 10 s | 20 dB | 2 |
| CLS | 10 s | 20 dB | 1 |
| DUAL | 10 s | 15 dB | 1 |

Sono riferimenti per test, non valori universali. Non trasformare il riferimento AstroScope 20 dB in una richiesta esplicita con ogni filtro. Se cambiano posa o gain rispetto al modello di calcolo, mostrare la differenza e rivalutare il budget. Il [filtro non riconosciuto](#apk-27) non equivale a filtro assente.

### Rilettura: il limite attuale è osservabile anche senza hardware

Oggi [passenger](../../mobile_app/night_files.py#L82) interroga solo `GET /v1/app/status` sulla porta 8082. [La pagina](../../mobile_app/night_files.js#L163) rende disponibile il controllo dopo Review plan e [il backend](../../mobile_app/night_files.py#L165) richiede blocchi validi anche se deve solo leggere. Nessun confronto con la selezione. Nei test con HTTP simulato:

- il programma corrente viene letto sia da una lista sia da una lista serializzata in testo; un modello diverso viene respinto;
- **nessun programma, solo programma precedente e contenitore non valido** (`"{}"` invece di una lista) danno lo stesso messaggio. Il telefono non può così distinguere una notte conclusa da una risposta incompleta;
- il [test esistente](../../tests/test_night_files.py#L184) conferma una sola GET e il rifiuto della scrittura, non lo stato di un programma reale.

Il client ufficiale cerca `PLAN` in [otherCurrentOperations](#apk-28) e in sua assenza usa [previousOperations.plan](#apk-29). Distingue utente, ID e versione: un piano storico non dimostra l’attivazione di una nuova versione.

## 3. Piano di lavoro: prima il canale di scrittura

### Build locale Passenger V0 · successiva alla RC4 pubblicata

[Procedura iOS](README.md#vespera-passenger) · [Modulo](../../mobile_app/vaonis.py) · [Test](../../tests/test_vaonis.py). Il pacchetto RC4 pubblicato non è stato sostituito.

- Lo stato è leggibile da Tonight senza selezione o anteprima. Le date dei blocchi, la selezione per strategia e il confronto con la notte corrente sono disponibili anche sul Passenger. Il confronto non usa i risultati precedenti come ricevuta.
- Il calcolo conserva separatamente i riferimenti del catalogo base prima della fusione con SIMBAD, senza modificare il formato delle bozze. L’anteprima converte gli estremi in millisecondi interni alla finestra, le coordinate in gradi e, con gain manuale, la posa in microsecondi e il gain in decimi di dB. Non genera parametri di ripresa multi-notte dal solo nome. Non implementa la scelta automatica delle impostazioni native, rotazione, istogramma o invio.
- In casa il controllo di prova esige almeno 60 minuti rispetto al maggiore dei due orologi e segnala uno scarto superiore a 30 secondi. È una precauzione di collaudo, non un vincolo di pianificazione. Nessun comando di attivazione, controllo, arresto o movimento è esposto dall’adattatore.
- Sul firmware 3.5.3 la lettura restituisce una richiesta di autorizzazione. Non è disponibile una sessione di scrittura autorizzata per AstroScope. Il test di andata e ritorno è sintetico e verifica la conversione e il confronto, non la validazione del firmware. La verifica fisica con il nuovo codice riguarda la sola lettura.

<a id="save-only"></a>

### V0 — Prova sul Passengers: Salva, rinomina e Start plan

**24 dicembre 2026 · Singularity iOS 1.40.9 · modello `vespera1ed` · firmware 3.5.3.** Un solo oggetto, M45, dalle **17:44 alle 21:06 CET** (16:44–20:06 UTC), senza filtro. La scheda mostrava lo strumento associato e il pulsante **Start plan**. L’utente ha eseguito le operazioni in Singularity; dal Mac sono state effettuate solo letture indipendenti.

| Lettura indipendente dal Mac (CET) | Client e controllo segnalati | Riscontro sullo strumento |
|---|---|---|
| 17:09–17:10 · dopo il primo salvataggio | 0 client, nessun master | Nessun piano corrente, `planner: {}`. Un vecchio mosaico di M45 in archivio. |
| 17:11:54 · scheda aperta, prima della rinomina | 1 client, master assegnato | Nessun piano corrente, `planner: {}`. Il titolo predefinito coincideva con quello del programma **precedente**. Nessuna corrispondenza con gli orari attesi. |
| 17:12:59 · dopo la rinomina in Singularity | 1 client, master assegnato | Nuovo titolo assente nell’intera risposta, orari non rilevati, `planner: {}`, `otherCurrentOperations: []`. Lo storico conserva titolo e sequenza precedenti. |
| 17:15:19 e 17:15:53 · dopo **Start plan → Delete and start** sull’iPhone | 0 client, nessun master | Un solo `PLAN` corrente, nuovo titolo corrispondente, `WAITING_UNTIL_START`, `stopped=false`, nessun errore. Un blocco M45; `previousOperations.plan` non più presente. **Il campo `planner` è ancora vuoto.** |
| 17:21:59 · dopo Stop dall’iPhone | Nessun master | Nessun piano corrente. M45 nello storico: `FINISHED`, `stopped=true`, `OPERATION.USER_INTERRUPTION`, zero tentativi. Stato confermato anche da AstroScope V0. |

**Come riconoscere l’invio.** Prima dell’avvio il titolo predefinito era anche quello della notte conclusa con M42, IC 2177 e M108. M45 era già presente come [cattura archiviata](#apk-30) del 3 ottobre, con 4.562 pose sommate. Solo dopo l’avvio il nuovo blocco fa riferimento a quella cattura. Non basta cercare nome o oggetto nel JSON.

- Il piano compare in `otherCurrentOperations` con `type=PLAN`, ID di esecuzione distinto dall’ID del piano e versione presente. L’iPhone mostrava **Plan in progress → Standby**. Il programma era ancora presente senza client applicativi registrati, prima dell’inizializzazione. Non confondere assenza di master con strumento libero.
- L’orario di attivazione dell’operazione è **17:14:12,181 CET**, con fine ancora nulla. Il blocco ha inizio **17:44:00,000** e fine **21:06:05,581**, durata **3 h 22 min 5,581 s**. I 29 minuti e 47,819 secondi tra attivazione e primo blocco spiegano il conto alla rovescia. Per verificare il piano usare gli orari dei singoli blocchi, non quelli dell’operazione né i minuti arrotondati a schermo.
- L’unica riga contiene `startTime`, `endTime`, `attempts: []` e `storeId`, senza `target`. Una sola corrispondenza in `captureStore.storedCaptures` identifica il mosaico M45: centro diverso dal catalogo, filtro NONE, posa 10 s e gain 200. Sono metadati della cattura da riprendere, non il risultato di nuove pose. L’avviso riguarda i risultati del piano precedente; non prova che siano state eliminate tutte le catture multi-notte.

**Limite della prova.** Le letture `GET /v1/app/status` su `10.0.0.1:8082` documentano lo stato prima e dopo l’attivazione, non il corpo HTTP inviato dall’iPhone. Il client Android [identifica le operazioni correnti](#apk-28) ma non definisce il campo `planner` come elenco di bozze. Non si escludono archivi non esposti. Nessuna prova di scrittura da AstroScope, sincronizzazione Orion, persistenza dopo spegnimento o acquisizione effettiva. La [FAQ Vaonis](https://support.vaonis.com/portal/en/kb/articles/are-you-planning-to-open-an-api-for-vespera-passengers) non indica un’API pubblica.

**Decisione:** progettare **Invia e programma** con avviso di sostituzione dei risultati, non un deposito passivo. La ricezione è verificabile subito dal `PLAN` corrente, senza aspettare una posa. Il solo cambiamento di [client o master](#apk-31) non è una ricevuta. Non usare l’attivazione per una prova di rete.

Il [campione di attesa](vaonis-m45-attesa.json) è ricostruito e ridotto: tempi traslati conservando gli intervalli, ID e nome fittizi, solo la cattura pertinente, mosaico indicato per presenza. Non contiene dati dell’account né indirizzi delle immagini. È una **risposta simulata**, non un file da caricare. L’[audit offline](audit-rc4-vaonis.py) ripete il controllo RC4 con e senza l’operazione a parità di archivio. RC4 riconosce l’attesa ma non verifica il blocco e mostra ancora l’invito ad avviare anche quando il piano è già attivo: in quel caso non ripetere l’invio.

### V1 — Piano B implementato: nuova bozza nel profilo, nessuna attivazione

Il [servizio cloud dell’app](#apk-32) offre accesso con l’account utente. Il [client del profilo](../../mobile_app/orion.py) usa solo l’host HTTPS fisso della build Android, verifica il certificato e non segue redirect. La risposta di accesso non viene esposta alla pagina: solo una chiave locale temporanea, il numero di piani e i nomi degli osservatori. Nessun accesso ai dati privati dell’app iOS. Non è un’API ufficialmente supportata per terze parti.

1. **Accesso:** il 24/12 il servizio ha risposto a OPTIONS indicando e-mail e password e supporto JSON. Non è una prova di login. Il client ricava il profilo dalla risposta di accesso, consulta gli [osservatori](#apk-33) e la [libreria](#apk-34). Non richiede chiavi dell’app o il controllo del Passenger.
2. **Conversione:** il [generatore](../../analysis/orion_plan.py) usa lo snapshot già calcolato e la provenienza del catalogo. Non accetta campi di rete arbitrari dal browser. Rispetta gli [ID, gli orari e la coppia posa/gain](#apk-35). I timestamp sono RFC 3339 UTC con millisecondi, non millisecondi Unix come nella richiesta al telescopio. La [data di riferimento](#apk-36) deriva dall’[inizio del grafico](#apk-37), 90 minuti prima della soglia solare serale. Il calcolo al minuto sul sito scelto approssima quello del client, non è una misura iOS. Non si tagliano gli intervalli fuori finestra.
3. **Creazione:** l’anteprima scade dopo cinque minuti. L’utente conferma una selezione e un osservatorio specifici. Un solo POST di creazione, con UUID nuovi di piano e versione. Nessun aggiornamento o cancellazione. Se la risposta manca, il codice rilegge l’elenco, non ritrasmette. Controlla ID, versione, sito, nome e contenuto dei blocchi. Una bozza verificata sul profilo non certifica la sincronizzazione fino all’iPhone.
4. **Prova sul telefono:** mantenere Singularity online con lo stesso account, aprire Plan My Night e verificare la nuova voce, gli istanti e la possibilità di modifica. Non premere Start plan. Senza questa verifica non dichiarare l’importazione iOS collaudata.

**Evidenza disponibile:** [test di trasporto](../../tests/test_orion.py) e [conversione](../../tests/test_orion_plan.py), prova browser simulata con sette campi su due date e una sola creazione, prova TLS reale senza credenziali. Il mock non certifica il comportamento del server con un profilo reale. Niente registrazione automatica di account, password nei file o scritture al telescopio.

### V1.1 — Campi senza ID nativo

La prova su iPhone con la V1 ha confermato il login e la lettura della libreria e degli osservatori. Il messaggio «Blocchi da rivedere» era una validazione locale prima del POST. La V1.1 distingue l’[archivio dei target manuali](#apk-38) dal [riferimento del piano](#apk-39). Un ID SIMBAD o il nome di un gruppo non è un ID di catalogo Vaonis.

Con l’opzione esplicita, il [risolutore](../../analysis/orion_manual.py) usa coordinate J2000 in gradi, rotazione zero e classe omogenea per puntamenti singoli. La corrispondenza ammette 0,00002° per asse per l’arrotondamento numerico e richiede profilo, tipo e impostazioni coerenti. La [scheda dell’app](#apk-40) distingue ammassi, galassie e nebulose. Una nuova voce riceve un UUID proprio, non un identificativo del telefono imitato. Il campo facoltativo device non è inviato: l’accettazione da parte del servizio reale resta da verificare.

Il [connettore](../../mobile_app/orion.py) verifica le nuove voci prima di creare il piano. I blocchi manuali usano manual_target, senza object o store. Non avvengono modifiche o cancellazioni di voci esistenti. Se si perde la risposta, si rilegge l’UUID; in mancanza di conferma non si pubblica un piano incompleto. La creazione dei manuali e della bozza non è una transazione atomica.

**Regressione su Milano, 24 dicembre 2026 alle 18:30 CET, Best imaging window:** il [test dei 18 blocchi](../../tests/test_orion.py) conferma 7 campi nativi e 4 manuali opzionali (#2, #6, #10 e #11). Gli altri 7 non vengono convertiti. L’interfaccia è stata provata in browser a 390 × 844 con profilo simulato: una creazione di piano, quattro manuali e 11 riferimenti riletti. I tempi e gli scarti non vengono modificati per riempire la notte.

### V2 — Durata, orari iOS e Advanced observation

La V1 ha importato in Singularity una bozza leggibile sul telefono. Le schermate di Milano mostrano tre problemi distinti:

1. **Blocchi troppo brevi.** La soglia RC4 era attiva soltanto per il Mini. Ora i controlli in Setup attivano anche sul Passenger il [profilo di integrazione](../../mobile_app/mini_sync.py) prima del punteggio. Il calcolo considera durata residua e continua, cicli interi, orari del Sole, anticipo, preparazione e visibilità. Non si eliminano soltanto i blocchi brevi dal risultato finale. Le chiamate di analisi senza deepmin consentono ancora il confronto storico. [Test del profilo](../../tests/test_passenger_schedule.py).
2. **Slittamento nel grafico.** Il vecchio riferimento del grafico Android anticipava di 90 minuti la soglia solare arrotondata: 16:16 CET, anziché 17:44. La differenza di 88 minuti coincide con lo scarto osservato per M44. La V2 usa una data di riferimento dello stesso osservatorio e della stessa sera se univoca, vicina al crepuscolo e non proveniente da una bozza denominata AstroScope. Altrimenti usa il primo minuto intero con Sole a −10° o più basso e termina entro l’ultimo minuto interno. Non sottrae 88 minuti ai target. Per la sera campione: 17:44–07:02, M44 00:44–02:14 il 25. L’allineamento dell’editor resta da ricontrollare sul telefono.
3. **Advanced observation.** Nell’[app](#apk-41) l’associazione a un preciso [nome Wi-Fi](#apk-42) determina la modalità. La V2 propone i nomi già presenti nel profilo, consente l’inserimento esplicito o la lettura locale, e scrive i campi instrument e filter (NONE, CLS, DUAL). Se mancano dati, chiede di completarli senza ripiegare silenziosamente su Standard. Le nuove riprese multi-notte sono un’opzione separata. Non si usa uno storeId di una notte precedente.

[Prova integrata](../../tests/test_orion.py) del 24/12 alle 18:38, anticipo 60 minuti, Auto 90 minuti, strategia Best imaging window: 4 blocchi, 1 manuale, filtro NONE. Verificato il contenuto in un profilo simulato; nessun avvio o modifica della V1 già caricata.

### V2.1 — Nome Wi-Fi e valore del filtro

Nel [calcolo del nome Wi-Fi](#apk-42), per i modelli diversi da Stellina con un solo trattino e suffisso più lungo di sei caratteri l’app conserva prefisso, trattino e ultimi sei caratteri. Negli altri casi mantiene il valore di partenza. La [scheda del piano](#apk-43) legge separatamente questo nome e il filtro. Il client Android conserva il collegamento in modifica e, per un nuovo piano, scrive il [nome dell’enumerazione](#apk-44). Per la visualizzazione applica una [conversione](#apk-45) con le [stringhe inglesi](#apk-46).

| Valore firmware / Android | Dicitura inglese | Proposta iOS senza piano di riferimento |
|---|---|---|
| NONE | No filter | No filter |
| CLS | CLS | CLS |
| DUAL | Dual | Dual |

Gli screenshot iOS mostrano **No filter** sul piano funzionante e **NONE** sulla V2, non la rappresentazione JSON nativa. L’[abilitazione dell’editor](#apk-47) dipende anche dalla connessione in corso e dal filtro rilevato. Le scritte con CLS e Dual sono state accertate nel client Android, non ancora su iOS.

Quando si sceglie un piano, la V2.1 verifica l’associazione all’account, allo stesso nome Wi-Fi e alla famiglia di filtro del calcolo, preservando la grafia originale. La V2 generata non è usata come modello. Si ricontrollano identificativo, versione e collegamento prima delle scritture. Il confronto nella libreria non prova che il firmware sia collegato. Nessuna modifica alle vecchie bozze.

### V2.3 — Piani assenti dall’app

La V2.1 ha introdotto una regressione: in assenza di riferimenti copiava la scritta inglese nel campo filter. Il server ha accettato «No filter». Il [convertitore dell’elenco](#apk-48) usa invece la conversione esatta a [enum](#apk-49), come il [dettaglio](#apk-50). Un filtro sconosciuto può interrompere la conversione della lista Android. Non si può dedurre lo stesso comportamento iOS dai soli screenshot. Va tenuta distinta la sincronizzazione, soprattutto mentre l’iPhone è collegato al Wi-Fi dello strumento.

La V2.3 usa di nuovo i codici NONE, CLS, DUAL. La [diagnosi](../../mobile_app/orion_library.py) confronta piani, identificativi, versioni, orari, relazioni con l’osservatorio e target manuali. Esamina anche i piani esclusi dal selettore dei riferimenti. Nessuna correzione automatica. Solo a conferma esplicita per una bozza identificata, il recupero usa il [metodo PATCH del profilo](#apk-51) con due campi, versione nuova e filtro, senza ritentare o cancellare. Il server reale potrebbe non accettare l’aggiornamento parziale: il collaudo di questo percorso è simulato.

### V2.4 — Divergenza fra due dispositivi

Nel client Android 1.40.7 [la scheda rilegge una lista locale](#apk-52). La [query](#apk-53) seleziona l’utente ed esclude le righe con data di cancellazione. Non è un aggiornamento in tempo reale. Il [riquadro di stato](#apk-54) è separato. Il tentativo di sincronizzazione [ha un intervallo minimo](#apk-55) di oltre due minuti per istanza, non una scadenza garantita di aggiornamento.

Il client [cancella per ID](#apk-56); se l’operazione fallisce [marca la riga localmente](#apk-57) e può [ritentare in seguito](#apk-58). Nella [riconciliazione](#apk-59) un elenco remoto valido ma vuoto è diverso da una richiesta fallita. Un piano locale già sincronizzato e non più trovato sul server può essere rimosso; una bozza mai sincronizzata può essere pubblicata. Quando cambia versione può prevalere la copia remota. È il comportamento Android ricostruito anche dal DEX, non la prova della stessa implementazione su iOS.

La [diagnosi V2.4](README.md#orion) confronta letture successive dello stesso profilo per UUID/versione senza scritture sul server. L’orario indicato è quello della lettura, non quello dell’ultimo aggiornamento di Singularity. Il comando separato di salvataggio conserva localmente l’ultima risposta dei piani, non il profilo intero. Non tentare un ripristino automatico di copie obsolete.

### V2.5 — I piani legati sono solo locali?

**No nel percorso Android 1.40.7 esaminato.** Inoltre la V2 legata era già visibile su iPhone con l’avviso “Invalid instrument”. Questo distingue l’arrivo della bozza dalla sua compatibilità con il dispositivo. Non garantisce che ogni successiva sincronizzazione iOS riesca.

| Fase | Riscontro statico |
|---|---|
| Salvataggio | La [schermata](#apk-60) valorizza strumento e filtro nello stesso modello. Il [serializzatore](#apk-61) ammette campi opzionali. La [creazione nel profilo](#apk-2) non richiede un tipo di piano separato. |
| Sincronizzazione | [GET e POST](#apk-34) sono nella stessa collezione del profilo. La [lista locale](#apk-53) filtra solo utente e cancellazioni. Non c’è una condizione sullo strumento. |
| Presentazione | Il [modello della lista](#apk-62) aggiorna i riferimenti di connessione su tutte le righe. Alla disconnessione azzera i riferimenti ma mantiene la lista. La [scheda](#apk-63) cambia colore, non filtra il piano. I generici nascondono solo i campi strumento e filtro. |
| Vincoli effettivi | Il [comando di attivazione](#apk-64) verifica l’esemplare. L’[elenco delle catture riprendibili](#apk-65) filtra per strumento e filtro: è distinto dalla libreria piani. Un filtro non valido può invece far fallire la conversione di una voce. |

Verifica sugli spezzoni non ricostruiti integralmente da JADX nel [DEX](#apk-66): salvataggio a `0x3ded74`, passaggio dei due campi opzionali al costruttore unico e scelta creazione/modifica in base all’ID. Riconciliazione a `0x3e01ec` e `0x3dfd34` per ID e versione, non per strumento. A `0x3f4658` la lista viene ordinata per nome e convertita voce per voce. Non è stato esaminato il binario iOS.

**Prova simulata:** due creazioni indipendenti e nessun comando al telescopio. M44, 25/12 00:44:15–02:14:55 CET. Stessi istanti, sito, parametri e oggetto. A omette instrument e filter; B identifica il Passenger e usa NONE. Entrambe hanno resumable=false e nessun riferimento store. La [diagnosi](../../mobile_app/orion_library.py) classifica la risposta del server, non deduce il tipo dal titolo. [Test di integrazione](../../tests/test_orion.py).

### V2.6 — Risultato della prova A/B e gestione delle bozze sul server

L’utente ha inviato entrambe le versioni da Pythonista e le ha rilette sul profilo senza trovarle in Singularity. Due letture stabili di sette piani non certificano la sincronizzazione su iOS. Il vincolo di strumento non è quindi una spiegazione sufficiente. Una prova offline con le due bozze e una terza contenente il filtro testuale “No filter” riproduce sia l’impronta stabile sia la verifica positiva della coppia, pur avendo un record non interpretabile dal convertitore Android. Non sappiamo se tale record sia ancora presente sul server reale.

La [gestione della libreria](../../mobile_app/orion_library.py) usa il [metodo per singolo piano](#apk-4) soltanto dopo selezione e conferma locali. Non usa un comando di cancellazione globale. Una nuova lettura deve coincidere con il contenuto della selezione iniziale; prima di procedere si verifica anche la copia locale. Le richieste sono seriali, una per UUID, con rilettura dopo ognuna e arresto alla prima divergenza o risposta persa. Non è un’operazione atomica e non impedisce modifiche concorrenti sul server tra una verifica e la richiesta. [Prove con sette piani fittizi](../../tests/test_orion_cleanup.py). Nessuna cancellazione sul profilo reale durante i test.

### V2.6 integrata nella RC5 · verifica finale del 24 dicembre 2026

L’utilizzatore ha confermato il ripristino della sincronizzazione dopo la pulizia del profilo e la creazione in Singularity iOS di tutti e tre i casi: **A generico**, **B associato al Passenger**, **C associato con nuove acquisizioni multi-notte**. C usa il selettore multi-notte di B, non un terzo pulsante. Le prove non dimostrano quale record o quale meccanismo abbia provocato il disallineamento precedente. Non serve pulire la libreria per utilizzare la beta. La creazione delle bozze non dimostra l’esecuzione della notte o la scrittura diretta del planner sul telescopio.

[Manuale aggiornato](../guide/Vespera_Passengers_IT.pdf) · [English field guide](../guide/Vespera_Passengers_EN.pdf)

### Canale diretto al telescopio — distinto dalla V2

1. **Priorità: invio con programmazione.** Verificare come un client indipendente possa ottenere una sessione autorizzata e il [ruolo di controllo](#apk-67). Il [client ufficiale](#apk-68) passa l’autorizzazione disponibile. La lettura libera dello stato non dimostra l’accesso in scrittura. Per il primo collaudo, consentire una sola programmazione esplicita, mostrando il primo orario e il rischio per i risultati precedenti; assicurarsi di poter interrompere il piano in Singularity. Non occorre implementare puntamento, acquisizione o monitoraggio notturno.
2. **Deposito separato, solo se emergerà un’interfaccia specifica.** Servono un formato, una rilettura e regole di sostituzione. Non dedurre una modalità inattiva dal messaggio di avvio né simulare il deposito con un successivo arresto.
3. **Canale indipendente.** La sincronizzazione online della V1 è facoltativa. Il calcolo, la scheda, le bozze locali e il controllo dello stato del Passenger non dipendono dal servizio del profilo.

### V2 — Una scrittura, una rilettura, nessun controllo notturno

- **Ambiente:** Pythonista 3.4 e Juno 5, stesso ZIP, libreria standard, calcolo offline, interfaccia su loopback, rete locale solo dal codice Python in primo piano. Nessun Mac necessario durante l’uso. Non riutilizzare coda o ricevute del Mini per Vaonis.
- **Preparazione:** congelare la strategia e solo i blocchi scelti; conservare sito, fuso, estremi UTC e identità dei target. Nell’invio con programmazione il client usa millisecondi Unix, `params` oppure `storeId` per target e identità/versione del piano. In manuale 10 s e 20 dB corrispondono a 10.000.000 µs e 200. Non inventare identificativi, versioni o impostazioni del client ufficiale.
- **Scrittura:** confrontare esemplare, stato, conflitti e revisione con l’anteprima. Una conferma monouso per l’azione effettiva. Registrare localmente l’intenzione prima dell’unico invio. Se la risposta si perde, rileggere senza ritrasmettere. Un [successo HTTP o booleano](#apk-69) non basta a certificare la presenza del piano.
- **Riscontro:** confrontare identità e versione, numero e ordine dei target, orari programmati e centri reali. Nella lettura fisica due target su tre avevano solo `storeId`: risolverli con una corrispondenza univoca in `captureStore.storedCaptures`. Il terzo esponeva direttamente `target`. Non sostituire i centri spostati con quelli del catalogo. Gli orari delle righe osservate **non erano allineati ai minuti** e non coincidevano necessariamente con quelli di esecuzione. Non arrotondare come per il Mini.

| Messaggio ammissibile | Prova minima |
|---|---|
| **Salvato sul Passengers, non attivo** | La stessa revisione è riletta da un archivio dello strumento con semantica di bozza confermata e non c’è un’esecuzione programmata per quel piano. Questo percorso non è stato trovato. |
| **Programmato sul Passengers** | Nel percorso con attivazione, operazione corrente corrispondente e non interrotta, anche in `WAITING_UNTIL_START`. Non serve aspettare un’immagine. |
| **Parziale / incerto** | Identità, versione o dettagli non verificabili; solo risposta positiva, nome simile o vecchio risultato. Non inviare di nuovo automaticamente. |

## 4. Compatibilità del piano: lavoro separato dal trasporto

Le verifiche seguenti migliorano la preparazione della notte ma non dimostrano l’importazione. Non sono prerequisiti per la prova con il solo **Save**.

- **Profilo opzionale “Compatibile Plan My Night”.** Mantenere il piano standard disponibile per confronto. Estrarre un selettore comune dentro [la selezione attiva](../../mobile_app/ios_app.py#L163), riusando il [ContextVar](../../analysis/imaging.py#L112). Oggi [il profilo](../../mobile_app/mini_sync.py#L429) imposta il modulo Mini oppure nessun profilo e [lo scheduler](../../analysis/scheduling.py#L44) invoca direttamente metodi Mini. Definire operazioni neutre per scelta del blocco, schedulazione e motivo d’esclusione, con adattatore Mini invariato nei risultati. Non sovrapporre un secondo decoratore che il primo annullerebbe.
- **Tempi.** Intersecare finestra scelta dall’utente, visibilità del campo intero sul balcone, zona dell’osservatorio Vaonis se nota e intervallo notturno. Usare [solar_night](../../astronomy/celestial.py#L659) a −10° come prima approssimazione da tarare sull’editor: Singularity Android [arrotonda l’altezza a passi di un minuto](#apk-70). Non confondere il controllo attuale a −9,5° con una regola esatta. Non allargare un crepuscolo utente più restrittivo. Per la trascrizione manuale verificare la granularità dell’editor e i [5 minuti grafici](#apk-71) dopo gli arrotondamenti. Calcolare su UTC, mostrare sempre entrambe le date locali. Riservare una volta la preparazione e rispettare cicli interi.
- **Prima versione: campi singoli di catalogo, Alt/Az.** Escludere gruppi prima della [combinazione e deduplicazione](../../analysis/night_plan.py#L152) per non perdere anche i singoli membri. Campo ignoto, ritaglio o centro modificato richiedono revisione. Mantenere la possibilità di scegliere durata utile e numero massimo come preferenze esplicite, non limiti del produttore. Conservare le regole del residuo e delle strategie parziali.
- **Identità e impostazioni.** Portare nel modello origine, ID nativo candidato e tipo senza inventare chiavi per SIMBAD, CSV o target manuali. Conservare la compatibilità delle bozze `astroscope.night/1`: metadati nuovi separati o migrazione esplicita, senza rompere il [confronto esatto in riapertura](../../mobile_app/night_files.py#L145). Per ogni riga distinguere “compatibile editor”, “riferimento risolto” e “invio disponibile”. Mostrare periodi esclusi e differenze rispetto allo standard.
- **Interfaccia.** In Plan → Tonight mostrare anche sul Passengers fine, durata, giorno seguente, filtro e selezione per strategia, ora riservati in parte al [Mini](../../mobile_app/night_files.js#L58). Non mostrare comandi Mini. Conservare copia della scheda e salvataggio senza rete. Aggiungere i nuovi moduli mobili alle [liste dello ZIP](../../utilities/build_ios.py#L13) e i nuovi test alla [suite di rilascio](../../tests/check_mobile_release.py#L65).

**Criterio di uscita:** sui casi di Milano, nessun intervallo proposto come compatibile risulta troppo breve dopo la conversione o eccede la finestra; motivare ciò che non entra. Provare 299/300 s, M51, transiti dopo mezzanotte, cambi d’ora, Sole senza attraversamento, SQM, gain automatico e filtro DUAL. Il Mini deve mantenere le stesse scelte su tutte le strategie; nessuna contaminazione tra calcoli consecutivi o concorrenti.

Non sono criteri di accettazione della scrittura: monitorare i tentativi, scaricare immagini, aggiornare il registro, controllare il parcheggio o dimostrare la riuscita della notte. Per le eventuali estensioni distinguere [target manuali](https://support.vaonis.com/portal/en/kb/articles/how-to-use-plan-my-night-with-manual-targets), [riprese multi-notte](https://support.vaonis.com/portal/en/kb/articles/multi-night-starting-a-new-multi-night-observation-from-plan-my-night) e mosaici. I pannelli equivalenti di AstroScope non sono comandi CovalENS.

## Riproduzione

Dalla radice del clone, con Python 3.10+ e fusi IANA disponibili:

```sh
python3 -B -S -W error -m unittest tests.test_mini_sync tests.test_night_files tests.test_mobile_hosts tests.test_night_transport tests.test_mobile_relaunch tests.test_ios_refresh tests.test_ios_night_plan tests.test_panel_grid
python3 -B -S documentation/night-plans/audit-rc4-vaonis.py
```

Lo [script di audit](audit-rc4-vaonis.py) usa una configurazione vuota, dati HTTP simulati e nessun telescopio. Cerca gli asset Android nella cartella sorella del clone oppure accetta `--catalog /percorso/assets/catalog`; se mancano, salta il confronto dei cataloghi invece di dichiararlo superato. I collegamenti ai sorgenti Android presuppongono la stessa disposizione delle cartelle del [rapporto originale](piani-notturni.md).

## Riferimenti alle build Android esaminate

Percorsi relativi alle copie locali analizzate. I file delle applicazioni di terzi non sono distribuiti con AstroScope. La sigla #L indica la riga della sorgente ricostruita.

<a id="apk-1"></a>**1** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/graphplan/PlanMyNightGraphFragment.java#L678`

<a id="apk-2"></a>**2** · `vaonis/sources/com/vaonis/barnard/data/repository/planmynight/PlanMyNightRepository.java#L694`

<a id="apk-3"></a>**3** · `vaonis/sources/com/vaonis/barnard/data/repository/planmynight/PlanMyNightRepository.java#L564`

<a id="apk-4"></a>**4** · `vaonis/sources/com/vaonis/barnard/data/api/OrionPlanMyNightAPI.java#L21`

<a id="apk-5"></a>**5** · `vaonis/sources/com/vaonis/barnard/data/repository/planmynight/PlanMyNightRepository.java#L1547`

<a id="apk-6"></a>**6** · `vaonis/sources/com/vaonis/barnard/data/repository/planmynight/PlanMyNightRepository.java#L714`

<a id="apk-7"></a>**7** · `vaonis/sources/com/vaonis/barnard/data/repository/planmynight/PlanMyNightRepository.java#L353`

<a id="apk-8"></a>**8** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/detail/PlanMyNightDetailViewModel.java#L714`

<a id="apk-9"></a>**9** · `vaonis/sources/com/vaonis/barnard/data/repository/planmynight/PlanMyNightRepository.java#L946`

<a id="apk-10"></a>**10** · `vaonis/sources/com/vaonis/barnard/data/repository/planmynight/PlanMyNightRepository.java#L1022`

<a id="apk-11"></a>**11** · `vaonis/sources/com/vaonis/instruments/sdk/StellinaAPI.java#L142`

<a id="apk-12"></a>**12** · `vaonis/resources/res/values/strings.xml#L3272`

<a id="apk-13"></a>**13** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/planned/PlannedNightsFragment.java#L260`

<a id="apk-14"></a>**14** · `vaonis/sources/com/vaonis/instruments/sdk/models/status/StellinaStatus.java#L1352`

<a id="apk-15"></a>**15** · `vaonis/sources/com/vaonis/instruments/sdk/StellinaAPI.java#L91`

<a id="apk-16"></a>**16** · `vaonis/sources/com/vaonis/instruments/sdk/StellinaAPI.java#L163`

<a id="apk-17"></a>**17** · `vaonis/sources/com/vaonis/instruments/sdk/models/body/planmynight/PlanMyNightBody.java#L16`

<a id="apk-18"></a>**18** · `vaonis/sources/com/vaonis/instruments/sdk/models/body/planmynight/PlanMyNightTargetBody.java#L17`

<a id="apk-19"></a>**19** · `vaonis/resources/res/values/strings.xml#L3246`

<a id="apk-20"></a>**20** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/detail/PlanMyNightDetailFragment.java#L588`

<a id="apk-21"></a>**21** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/detail/PlanMyNightDetailFragment.java#L495`

<a id="apk-22"></a>**22** · `vaonis/resources/res/values/strings.xml#L1087`

<a id="apk-23"></a>**23** · `vaonis/resources/com.vaonis.barnard.apk/assets/catalog/objects.json`

<a id="apk-24"></a>**24** · `vaonis/sources/com/vaonis/barnard/data/singletons/ObservationRules.java#L31`

<a id="apk-25"></a>**25** · `vaonis/sources/com/vaonis/barnard/data/model/CatalogObservationRule.java#L504`

<a id="apk-26"></a>**26** · `vaonis/resources/com.vaonis.barnard.apk/assets/catalog/observation_rules.json#L43`

<a id="apk-27"></a>**27** · `vaonis/sources/com/vaonis/instruments/sdk/models/status/StellinaStatus.java#L1231`

<a id="apk-28"></a>**28** · `vaonis/sources/com/vaonis/instruments/sdk/models/status/StellinaStatus.java#L507`

<a id="apk-29"></a>**29** · `vaonis/sources/com/vaonis/barnard/domain/converters/planMyNight/PlanMyNightConverter.java#L123`

<a id="apk-30"></a>**30** · `vaonis/sources/com/vaonis/instruments/sdk/models/status/operations/StellinaCaptureStore.java#L65`

<a id="apk-31"></a>**31** · `vaonis/sources/com/vaonis/instruments/sdk/models/status/StellinaStatus.java#L1388`

<a id="apk-32"></a>**32** · `vaonis/sources/com/vaonis/barnard/di/AppModule.java#L109`

<a id="apk-33"></a>**33** · `vaonis/sources/com/vaonis/barnard/data/api/OrionUserAPIV2.java#L39`

<a id="apk-34"></a>**34** · `vaonis/sources/com/vaonis/barnard/data/api/OrionPlanMyNightAPI.java#L24`

<a id="apk-35"></a>**35** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/graphplan/recycler/PlanMyNightDataModel.java#L429`

<a id="apk-36"></a>**36** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/graphplan/PlanMyNightViewModel.java#L859`

<a id="apk-37"></a>**37** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/graphplan/PlanMyNightViewModel.java#L946`

<a id="apk-38"></a>**38** · `vaonis/sources/com/vaonis/barnard/data/api/OrionManualTargetAPI.java#L23`

<a id="apk-39"></a>**39** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/graphplan/recycler/PlanMyNightDataModel.java#L289`

<a id="apk-40"></a>**40** · `vaonis/sources/com/vaonis/barnard/screens/modules/explore/manual/search/CatalogSearchViewModel.java#L180`

<a id="apk-41"></a>**41** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/name/PlanMyNightNameFragment.java#L199`

<a id="apk-42"></a>**42** · `vaonis/sources/com/vaonis/instruments/sdk/models/status/StellinaStatus.java#L1401`

<a id="apk-43"></a>**43** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/name/PlanMyNightNameViewModel.java#L162`

<a id="apk-44"></a>**44** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/name/PlanMyNightNameFragment.java#L276`

<a id="apk-45"></a>**45** · `vaonis/sources/com/vaonis/barnard/data/model/extentions/InstrumentFilterExtensionKt.java#L50`

<a id="apk-46"></a>**46** · `vaonis/resources/res/values/strings.xml#L976`

<a id="apk-47"></a>**47** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/name/PlanMyNightNameFragment.java#L399`

<a id="apk-48"></a>**48** · `vaonis/sources/com/vaonis/barnard/domain/converters/planMyNight/PlanMyNightConverter.java#L877`

<a id="apk-49"></a>**49** · `vaonis/sources/com/vaonis/instruments/sdk/models/status/InstrumentFilter.java#L11`

<a id="apk-50"></a>**50** · `vaonis/sources/com/vaonis/barnard/domain/converters/planMyNight/PlanMyNightConverter.java#L1105`

<a id="apk-51"></a>**51** · `vaonis/sources/com/vaonis/barnard/data/api/OrionPlanMyNightAPI.java#L27`

<a id="apk-52"></a>**52** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/planned/PlannedNightsFragment.java#L148`

<a id="apk-53"></a>**53** · `vaonis/sources/com/vaonis/barnard/data/datasource/local/dao/PlanMyNightDao_Impl.java#L218`

<a id="apk-54"></a>**54** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/planned/PlannedNightsFragment.java#L224`

<a id="apk-55"></a>**55** · `vaonis/sources/com/vaonis/barnard/data/repository/SynchronisedRepository.java#L84`

<a id="apk-56"></a>**56** · `vaonis/sources/com/vaonis/barnard/data/repository/planmynight/PlanMyNightRepository.java#L839`

<a id="apk-57"></a>**57** · `vaonis/sources/com/vaonis/barnard/data/repository/planmynight/PlanMyNightRepository.java#L860`

<a id="apk-58"></a>**58** · `vaonis/sources/com/vaonis/barnard/data/repository/planmynight/PlanMyNightRepository$cleanDeletedData$2$1$1.java`

<a id="apk-59"></a>**59** · `vaonis/sources/com/vaonis/barnard/data/repository/planmynight/PlanMyNightRepository.java#L1307`

<a id="apk-60"></a>**60** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/name/PlanMyNightNameFragment.java#L285`

<a id="apk-61"></a>**61** · `vaonis/sources/com/vaonis/barnard/data/api/model/planmynight/GeneratedJsonAdapter.java#L392`

<a id="apk-62"></a>**62** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/planned/PlannedNightViewModel.java#L292`

<a id="apk-63"></a>**63** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/planned/recycler/PlannedNightViewHolder.java#L74`

<a id="apk-64"></a>**64** · `vaonis/sources/com/vaonis/barnard/screens/instrument/InstrumentPlanMyNightButtonModule.java#L152`

<a id="apk-65"></a>**65** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/graphplan/PlanMyNightViewModel.java#L974`

<a id="apk-66"></a>**66** · `vaonis/resources/com.vaonis.barnard.apk/classes2.dex`

<a id="apk-67"></a>**67** · `vaonis/sources/com/vaonis/instruments/sdk/models/instrument/Instrument.java#L242`

<a id="apk-68"></a>**68** · `vaonis/sources/com/vaonis/instruments/sdk/repository/InstrumentRepository.java#L1894`

<a id="apk-69"></a>**69** · `vaonis/sources/com/vaonis/instruments/sdk/models/response/OrderResponse.java#L14`

<a id="apk-70"></a>**70** · `vaonis/sources/com/vaonis/barnard/domain/usecase/GetSunDetailLifetime.java#L81`

<a id="apk-71"></a>**71** · `vaonis/sources/com/vaonis/barnard/ui/graph/curve/CurveGraphView.java#L713`
