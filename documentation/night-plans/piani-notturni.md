# Creare piani astronomici fuori dalle app Android

> **Mini Sync RC4** · Per la beta attuale segui la [procedura aggiornata](README.md) e il [manuale illustrato](../guide/AstroScope_Mini_Sync_RC4_IT.pdf). Le sezioni seguenti documentano la base 1.4.2 e il progetto originale.

Analisi dei sorgenti JADX disponibili: Singularity 1.40.7, DWARFLAB 3.5.1 e Seestar 3.5.0. [Inventario di 29 modelli e tag Protobuf](https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/documentation/night-plans/formati-piani-notturni.json) · [Esportatore SQLite in sola lettura](https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/documentation/night-plans/esporta-piani.sh).

**AstroScope su iPhone/iPad:** [piano di sviluppo Pythonista 3.4 / Juno 5](#piano-ios) · [procedura da campo per il Mini](./importazione-ios-telescopi.md#mini) · [procedura per il Passengers](./importazione-ios-telescopi.md#passengers) · [trasferimento diretto proposto](./importazione-ios-telescopi.md#diretto). Nessun Mac necessario durante l’uso. Con la versione 1.4.2 si trascrivono i blocchi nell’app ufficiale e si attiva il piano da lì; non si apre un file AstroScope nel telescopio.

**DWARF Mini e Vespera Passengers:** [verifica sul codice Android e su piani AstroScope reali](#verifica-app) · [clone locale di AstroScope](https://github.com/popoloni/astropy/tree/feature/1.5.0-beta.1/) · [prova offline ripetibile](https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/documentation/night-plans/verifica-compatibilita.py). Il piano del balcone non va inviato così com’è: i due editor applicano vincoli diversi.

## Risultato operativo

Per **importazione** si intende ritrovare un piano nell'elenco dell'app, aprirlo e modificarlo prima di eseguirlo. Invio allo strumento, condivisione di un link e salvataggio delle fotografie sono operazioni diverse.

| Priorità | Come recuperare il piano | Percorso per un piano esterno | Limite decisivo |
|---|---|---|---|
| 1. Vaonis | JSON locale oppure elenco del profilo Orion | Creazione sul profilo → sincronizzazione Singularity | Interfaccia privata; nessun importatore da file individuato |
| 2. DWARFLAB | Database locale, oppure lettura dei piani sincronizzati dal dispositivo | Piano compatibile → dispositivo → aggiornamento elenco app | Il piano può diventare eseguibile, non è una bozza |
| 3. Seestar | Condividi → link/QR; database locale per i dati | Servizio di condivisione → ID valido → anteprima → Importa | Un QR generato dal solo JSON non basta |

**Verificato:** strutture, chiamate del client e percorsi di lettura. **Non verificato:** accettazione di dati prodotti da terzi da parte di server, firmware o app reali. Nessun accesso ad account, nessuna trasmissione a telescopi. Non risultano gestori Android dedicati a file di piano JSON, CSV o ICS nei manifest [Vaonis](#apk-1), [DWARFLAB](#apk-2) e [ZWO](#apk-3). La ricerca ha incluso anche schermate e risorse: un selettore interno non richiederebbe un filtro nel manifest. Il risultato riguarda queste build, non iOS o tutte le versioni.

## 1. Vaonis Singularity — Plan My Night

> **Aggiornamento RC4 · 24 dicembre 2026.** Prova M45 su Passengers 3.5.3 e Singularity iOS 1.40.9: dopo **Save** e rinomina, nessun nuovo piano nello stato. Dopo **Start plan → Delete and start** dall’iPhone, il programma è stato riletto dal Mac in `otherCurrentOperations` con stato `WAITING_UNTIL_START`, anche senza master. Il campo `planner` era vuoto in entrambi i casi. L’invio [attiva anche la programmazione](#apk-4); nessuna scrittura diretta da AstroScope provata. Per il solo salvataggio nell’app [fermarsi a Save](./importazione-ios-telescopi.md#passengers).

### Percorso supportato e funzionalità

Scegliere osservatorio, data e nome, aggiungere gli oggetti nelle finestre di visibilità, salvare e poi trasferire allo strumento. La programmazione è distinta dall'avvio. Il [tutorial Vaonis](https://support.vaonis.com/portal/en/kb/articles/plan-my-night-tutorial-24-3-2023) descrive questo flusso, non un caricamento di file. L’esclusione dei manuali citata nel vecchio tutorial è superata: la [guida dedicata](https://support.vaonis.com/portal/en/kb/articles/how-to-use-plan-my-night-with-manual-targets) spiega come crearli prima e poi selezionarli nel piano. Mosaici e riprese multi-notte richiedono un piano avanzato associato allo strumento. Si possono seguire i progressi; sono previsti tentativi multipli. Salvare le immagini da conservare prima di un altro programma. Vedi [testi del tutorial integrato](#apk-5), chiavi planTab_tutorial_content.

### Esportazione e importazione del piano modificabile

Il modello da produrre è **OrionPlannedNight**, non PlanMyNightBody. La [definizione API Orion](#apk-6) distingue:

| Operazione client | Percorso relativo autenticato | Contenuto |
|---|---|---|
| GET | `profiles/{profile_id}/plans/` | Oggetto contenente `plans[]`, non un singolo piano |
| POST | `profiles/{profile_id}/plans/` | Un piano senza involucro `plans` |
| PATCH | `profiles/{profile_id}/plans/{plan_id}/` | Aggiornamento di un piano esistente, non necessario per crearne uno nuovo |

La [lettura del profilo](#apk-7) alimenta la sincronizzazione. La [scrittura locale](#apk-8) serializza il modello Orion in `SingularityDatabase → PlannedNightEntity.data`. La tabella distingue utente, cancellazione e sincronizzazione. Una bozza locale non sincronizzata può mancare nel cloud.

**Procedura candidata per un'integrazione autorizzata:**

1. Creare in Singularity un piano semplice con un oggetto di catalogo e un osservatorio esistente. Recuperare un esempio dal proprio profilo tramite un'integrazione autorizzata oppure da una copia locale. Tenere separati i profili.
2. Generare un nuovo oggetto con UUID distinti per `id` e `version`, mantenendo il riferimento reale al profilo e all'osservatorio. Per ogni target, impostare `plan` uguale al nuovo `id`. Non inventare codici di catalogo o ID di target manuali. Non duplicare riferimenti a catture salvate su un altro telescopio.
3. Per una nuova notte, adeguare insieme `night_date`, `start_date` ed `end_date` nel fuso dell'osservatorio, compreso il giorno seguente. Il client registra un [adattatore RFC 3339](#apk-9). Nell’editor analizzato `night_date` deriva dall’inizio del grafico, non dall’inizio del primo target (vedi [§6](#verifica-app)). Non copiare le date di creazione/modifica del vecchio piano senza verificarne la gestione.
4. Solo con accesso autorizzato alla relativa integrazione: creare il piano con POST, rileggerlo con GET, sincronizzare il profilo nell'app e verificare elenco, apertura, orari e modifica **senza attivarlo**. Il codice non prova il contratto di validazione del server né la risoluzione dei conflitti. La [FAQ di Vaonis](https://support.vaonis.com/portal/en/kb/articles/are-you-planning-to-open-an-api-for-vespera-passengers) non offre un'API pubblica per Vespera. Per un normale utente, il percorso documentato rimane l'editor dell'app.

Campi richiesti in lettura dall'[adattatore del piano](#apk-10): `id, profile, name, version, night_date, observatory, observatory_name, targets`. Il [target Orion](#apk-11) richiede nel costruttore `plan, start_date, end_date`. Per risolvere l'oggetto servono anche dati coerenti: `object` o `manual_target`, oppure il riferimento `store` per una ripresa. Altri campi: `right_ascension, declination, mosaic_width, mosaic_height, rotation, gain, exposure, resumable`. Nel percorso manuale verificato, Orion e comando conservano microsecondi e decimi di dB (vedi [§6](#verifica-app)).

### Cosa non usare per importare

[StellinaAPI](#apk-12) espone `planner/startPlan` per **attivare** un piano e `planner/getPlanObservation?observationId=…` per una **singola osservazione**, non per esportare l'intera libreria. La [conversione](#apk-13) usa `targets[].startTime/endTime` in millisecondi Unix, parametri di acquisizione con `exposureMicroSec`, guadagno, stacking, istogramma e mosaico in gradi, oppure `storeId` per una ripresa.

## 2. DWARFLAB — Schedule

### Funzioni e vincoli

Creare il piano, aggiungere oggetti e intervalli, impostare filtro, guadagno, esposizione e, sui modelli compatibili, mosaico e rotazione; salvare e sincronizzare col dispositivo. Fuoco e calibrazione sono opzioni globali. Il [manuale DWARF 3](https://help.dwarflab.com/docs/DWARF-3-Smart-Telescope-User-Manual-Part1-App-Interface-Introduction?locale=en) distingue la bozza da sincronizzare dal piano già programmato. I [messaggi della build](#apk-14) sono condivisi da più modelli. Nel Mini il salvataggio richiede almeno 10 minuti per attività; i promemoria 12 ore/5 minuti non sono una regola generale (vedi [§6](#verifica-app)).

### Esportazione

- Per includere le bozze locali: [app_data.db](#apk-15), tabelle ShootingSchedule e ShootingTask unite da `schedule_id`. La chiave locale `task_id` corrisponde a `schedule_task_id` nel messaggio. I due campi `params` sono stringhe JSON distinte.
- Per i piani già sul telescopio: il client richiede l'elenco con [ReqGetAllShootingSchedule](#apk-16), comando 16102, e dispone di una lettura per ID, 16103. Archiviare i parametri e le versioni prima della conversione. Non sono risposte HTTP JSON: si tratta di messaggi Protobuf su WebSocket. Vedi [codici dei comandi](#apk-17).

### Percorso candidato: usare il telescopio come intermediario

1. Partire da un piano di riferimento dello stesso modello e firmware. Conservare `param_mode, param_version, hardware_version` e le corrispondenze tra indici e nomi di filtro, guadagno e otturatore.
2. Preparare [PlanParam](#apk-18) con città, coordinate, fuoco e calibrazione. Preparare per ogni attività [TaskParam](#apk-19) con nome, RA/Dec, tempi e impostazioni. Usare **secondi Unix** per startTime/endTime, non i millisecondi del selettore grafico. L’editor calcola gli estremi, ma in invio un’intestazione valida ha precedenza: verificare che corrisponda alle attività. Vedi [risoluzione in invio](#apk-20), [calcolo degli estremi](#apk-21) e [formattazione](#apk-22).
3. Il [mapper](#apk-23) costruisce ShootingScheduleMsg: `params` tag 16 e `shooting_tasks` ripetuto tag 13. Ogni ShootingTaskMsg ha `schedule_id` tag 1 uguale al padre, `params` tag 2 e ID attività tag 7. Serializzare i params come stringhe, non sotto-oggetti. Il [comando di sincronizzazione](#apk-24) è 16100. Non usare la sostituzione automatica se esistono conflitti.
4. **Prima prova in sola lettura:** rileggere un piano già presente sul dispositivo e confrontare ID e tempi. Se non ce ne sono, limitarsi all’elenco vuoto: la prima sincronizzazione è una scrittura. La [richiesta dell'elenco](#apk-25), la [conversione in entità locali](#apk-26) e il [salvataggio tramite DAO](#apk-27) dimostrano il percorso inverso. L'app controlla anche la sessione e l'identità del dispositivo.
5. Solo per una prova di esecuzione intenzionale su strumento proprio e pronto, verificare l'accettazione di un nuovo piano esterno, la rilettura e la comparsa nell'app dopo l'aggiornamento. **La sincronizzazione può programmare realmente lo strumento.** Non è provato che un piano esterno appaia come bozza liberamente modificabile. L'app può richiedere lo stesso dispositivo e una nuova sincronizzazione dopo la modifica.

Per creare soltanto bozze, usare l'editor nativo; un'automazione dell'interfaccia Android che si fermi a Salva sarebbe un'alternativa da sviluppare, non una funzione di importazione già presente.

## 3. ZWO Seestar — Astro Plan

**Esportazione utente:** aprire un piano, scegliere Condividi e poi Copia link oppure Genera codice QR. **Importazione:** aprire il link e scegliere Apri l'app e importa, oppure Scansiona codice QR in Seestar; controllare l'anteprima e selezionare Importa piano. Servono rete, versione compatibile e condivisione valida. I [testi italiani](#apk-28) prevedono anche link scaduti e target non visibili.

- Il [parser degli indirizzi](#apk-29) riconosce `https://app.zwoastro.com/Seestar/plan?id=<ID>` e `seestar://zwo.biz/Seestar/plan?id=<ID>`. Estrae solo l'ID: non basta codificare un piano nel QR o inventare un UUID.
- Il [servizio](#apk-30) crea la condivisione con POST `/v1/share/plan` o `/v1/share/plan/qrcode` e recupera il dettaglio con GET `/v1/share/plan/{shareId}`. Non è dimostrato che tali operazioni siano pubbliche per applicazioni terze.
- Per un generatore autorizzato: [creare](#apk-31) metadata con planName, targetCount, shootingDurationMinutes e payload come stringa JSON di PlanItem. A sua volta PlanItem.payload è la stringa JSON della lista di TargetItem. La [serializzazione](#apk-32) conserva camera, second_camera e mount anche se null. Per decodificare il dettaglio: `JSON.parse(JSON.parse(detail.payload).payload)`.
- [Controlli all'importazione](#apk-33): ID positivo, nome non vuoto, start_min non negativo, duration_min positivo, coordinate finite con AR 0–24 ore e Dec −90…+90 gradi. L'[anteprima](#apk-34) scarta duplicati per target_id e rifiuta una lista senza elementi validi. Usare un ID distinto per ciascuna voce.
- Il comando [SetViewPlanParams](#apk-35) con list, plan_target_af e viewplan_gohome è diverso dalla condivisione. Sono presenti modalità tele, wide e dual, mosaici, autofocus e strategie automatiche multi, beginner e advanced. [L'orario](#apk-36) è espresso in minuti più durata: 1260 + 60 significa 21:00–22:00. Non dedurre la data dal solo orario né ridurre modulo 1440 prima di ordinare una notte a cavallo della mezzanotte.

## Esportazione locale riproducibile

Lo [script](https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/documentation/night-plans/esporta-piani.sh) funziona su una **copia SQLite coerente e leggibile già disponibile**, non sugli APK. Le cartelle analizzate contengono il codice, non gli archivi personali. I database Android sono privati; lo script non li estrae dal telefono. Utilizzare un'esportazione autorizzata o un backup coerente che includa le transazioni WAL. Eseguire dalla cartella del progetto con sqlite3 dotato di funzioni JSON:

```sh
sh esporta-piani.sh vaonis /percorso/SingularityDatabase > vaonis-export.json
sh esporta-piani.sh dwarflab /percorso/app_data.db > dwarf-export.json
sh esporta-piani.sh zwo /percorso/AstroPlanDatabase > seestar-export.json
```

Gli output non sono file apribili dalle app. Vaonis restituisce plans con JSON Orion non cancellati; DWARFLAB conserva params testuali e omette password e MAC; Seestar comprende le bozze non cancellate e conserva settingJson. Nessun filtro per utente: proteggere i risultati, che possono includere più profili, identificatori e posizioni precise. Non reinserire direttamente le righe nel database attivo: lo stato di sincronizzazione e le relazioni non sono gestiti da questi export.

**Test:** database temporaneo con le cinque tabelle CREATE TABLE ricavate da Room, vuote e con dati sintetici. Verificati JSON, relazioni, ordine dei task DWARF, esclusione dei piani cancellati Vaonis/ZWO e file sorgente invariato. Non è un test su dati reali o firmware.

## Scelta per un pianificatore esterno

Conservare nel modello comune data della notte, fuso IANA, luogo, inizio e fine assoluti, AR e Dec con unità esplicite, identificativi di catalogo e opzioni native separate. Testare prima un solo target, poi una notte oltre mezzanotte e infine mosaici e riprese. I due client usano unità diverse per l’AR (vedi [§6](#verifica-app)); verificare l’epoca e l’eventuale trasformazione lato firmware con un campione noto. Se l'obiettivo è **solo una bozza modificabile senza avviare hardware**, la prima strada da valutare è Orion con accesso autorizzato; altrimenti generare una lista per l'editor dell'app. Il percorso DWARF tramite telescopio non offre la stessa garanzia.

## 4. Controllo diretto senza app: verifica dei protocolli locali

Il nuovo obiettivo cambia il punto di integrazione: non serve popolare l'archivio dell'app. Occorre distinguere **piano nativo**, affidato al firmware, e **regia esterna**, con un computer che invia un comando per ogni target e deve restare acceso e connesso. Solo la prova di disconnessione dimostra l'autonomia di uno specifico modello.

### Vaonis — interfaccia locale individuata, autorizzazione da risolvere

- [Configurazione predefinita](#apk-37): indirizzo 10.0.0.1, HTTP porta 8082 con base /v1/ e Socket.IO porta 8083, path /socket.io. Sono valori configurabili, non un indirizzo garantito sulla LAN.
- [API dello strumento](#apk-38): GET app/status è una lettura senza header di autorizzazione esplicito nella firma del metodo. Inizializzazione, osservazione, messa in parcheggio, planner/startPlan e planner/stopPlan sono operazioni separate. Il piano nativo è PlanMyNightBody, non il documento del cloud Orion.
- [Canale eventi e controllo](#apk-39): STATUS_UPDATED, CONTROL_ERROR, richiesta e rilascio del controllo. Il [connettore](#apk-40) confronta il dispositivo master con il client. Questo ruolo non sostituisce l'autorizzazione dei comandi.
- Il [client di avvio](#apk-41) passa l’intestazione di autorizzazione della sessione [quando disponibile](#apk-42). Dal client non si deduce la politica di convalida di tutti i firmware. Non basta conoscere il JSON e non è il token del cloud. Non ho individuato un meccanismo pubblico di registrazione di un client indipendente. La scrittura indipendente resta da validare tramite una sessione autorizzata.
- Esito: è possibile progettare un monitor di stato; non è dimostrato un caricatore indipendente autorizzato per questa versione. Prima verifica: leggere lo stato e identificare modello, firmware e operazioni correnti. Non usare l'avvio come prova di connettività.

### DWARFLAB — candidato principale per il piano nativo

- [Trasporto locale](#apk-43): WebSocket binario, porta 9900 e parametro client_id. Il [costruttore del pacchetto](#apk-44) inserisce la versione protocollo 3.2, device_id, module_id, cmd, type, data e client_id. La versione protocollo non è quella del firmware. Il modulo piani è [13](#apk-45); i [tipi](#apk-46) sono richiesta 0, risposta 1, notifica 2 e replica 3.
- Schemi ricostruiti dai descrittori incorporati: [base.proto](https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/documentation/night-plans/protocolli/dwarf/base.proto) e [shooting_schedule.proto](https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/documentation/night-plans/protocolli/dwarf/shooting_schedule.proto). Confrontati 28 messaggi e 90 numeri di campo con le costanti Java. Non è stato eseguito protoc né un test sul firmware. Il file base contiene anche messaggi generici. Il contenuto di data è un messaggio serializzato, non il JSON dei parametri.
- 16102 restituisce un elenco, 16103 un piano; 16100 riceve ReqSyncShootingSchedule. ResSyncShootingSchedule fornisce piano, ID in conflitto, codice ed eventuale possibilità di sostituzione. Non sostituire automaticamente. 16101 annulla la sincronizzazione, non equivale a eliminare il piano. La notifica 15248 riporta [ID, risultato e stato](#apk-47). Distinguere stato sincronizzato, attesa, acquisizione, completamento e risultato parziale.
- Il [catalogo comandi](#apk-48) copre anche GoTo, arresto e autofocus. Rispettare la sessione di controllo e gli eventuali blocchi del piano. Il progetto indipendente [dwarflab-sdk](https://github.com/alikh31/dwarflab-sdk) riporta test su DWARF 3 firmware 1.5.x ma copertura parziale dello scheduling: è una base per il trasporto, non prova del caricamento su ogni modello.

### ZWO — controllo esterno già disponibile, piano nativo da distinguere

- [Porta 4700](#apk-49), messaggi JSON su TCP; [esempio di framing CRLF](#apk-50). La [lista metodi](#apk-51) comprende verifica del client, stato dispositivo, stato applicativo, puntamento e gestione del piano. Non assumere che un ospite possa comandare lo strumento.
- [Invio effettivo](#apk-52): set_view_plan con SetViewPlanParams; update_time_seestar è una data ISO ottenuta nel fuso di sistema del client. Lo stato usa ViewPlan. Anche la ripartenza utilizza set_view_plan ma con parametri differenti. Non confondere stop_func su ViewPlan con clear_view_plan. Questo percorso non usa il QR di condivisione.
- [Seestar ALP](https://github.com/smart-underworld/seestar_alp) è un controller esterno con pianificazione per la famiglia Seestar. La disponibilità del suo scheduler non dimostra che il piano risieda nel firmware dopo la disconnessione. Verificare anche la compatibilità della sessione con il firmware installato.

### Collaudo minimo per distinguere controllo e autonomia

1. Sul proprio strumento, in rete locale, leggere modello, firmware, orologio, fuso, posizione e stato; archiviare i piani esistenti senza modificarli. Se il firmware richiede un controller autorizzato, completare il normale abbinamento previsto.
2. Confrontare offline un campione nativo con il piano generato: identificativi, coordinate e unità, notte oltre mezzanotte, opzioni supportate. Non proiettare gli indici di esposizione o filtro fra modelli.
3. In una prova intenzionale presidiata, di notte e con area di movimento libera, programmare un solo target visibile senza conflitti. Controllare risposta, rilettura e stato in attesa; conoscere prima il comando di arresto. Dopo un timeout rileggere, non reinviare alla cieca.
4. Disconnettere il client, mantenere il telescopio alimentato e verificare partenza, fine e risultato al ricollegamento. Se il piano richiede il computer connesso, classificarlo come regia esterna. Nessuno di questi passaggi hardware è stato effettuato durante l'analisi.

## 5. Decisione per AstroScope Balcony Edition 1.4.2 — DWARF mini e Vespera Passengers

Valutazione sul [rilascio 47c23cf](https://github.com/popoloni/astropy/commit/47c23cff7dbeed5e2bd6671f9bea352dfefdf022). Le sezioni 5 e [6](#verifica-app) precisano le ipotesi generiche per questi due modelli. Il [clone locale](https://github.com/popoloni/astropy/tree/feature/1.5.0-beta.1/) non è stato modificato. Eseguiti calcoli offline, non prove su hardware.

| Funzione | Decisione | Motivo |
|---|---|---|
| Esportare da Plan → Tonight la strategia scelta per un telescopio | Fattibile, da implementare | Gli slot contengono già inizio, fine e oggetto; non serve un altro motore astronomico |
| Caricare un piano nativo sul Mini senza app | Prototipo da validare, separato | Il Mini esegue piani autonomi; l'accettazione di messaggi di un client terzo non è dimostrata sul Mini |
| Caricare un piano nativo sul Passenger senza app | Non promettere il rilascio | È presente un protocollo, non una via pubblica documentata per autorizzare il client |
| Pilotaggio continuo dalla pagina iOS | No a parità di vincoli | Cambia il ruolo del prodotto e dipende dall'esecuzione continua dell'host |
| Due telescopi simultanei | Due esportazioni indipendenti | Il piano attuale rappresenta una selezione alla volta, non il coordinamento di due montature |

### Confine da conservare

Il [README](https://github.com/popoloni/astropy/blob/47c23cff7dbeed5e2bd6671f9bea352dfefdf022/README.md) e la [guida alle sessioni](https://github.com/popoloni/astropy/blob/47c23cff7dbeed5e2bd6671f9bea352dfefdf022/documentation/SESSION_PLANNING_GUIDE.md) attribuiscono al controller puntamento, fuoco e cattura. L'[architettura](https://github.com/popoloni/astropy/blob/47c23cff7dbeed5e2bd6671f9bea352dfefdf022/documentation/architecture/SYSTEM_OVERVIEW.md) usa un calcolo comune desktop/mobile, contesto protetto durante la selezione, orari UTC e visualizzazione nella zona del sito. Pythonista 3.4 e Juno 5 restano utilizzabili offline senza installazioni; il [pacchetto iOS](https://github.com/popoloni/astropy/blob/47c23cff7dbeed5e2bd6671f9bea352dfefdf022/utilities/build_ios.py#L13) include ricorsivamente analysis, non qualsiasi nuovo file mobile.

**Vincolo aggiornato: solo iOS a runtime.** Il [piano dettagliato](#piano-ios) sostituisce l’ipotesi di un programma di trasferimento sul Mac. Si separano il calcolo offline e un modulo opzionale di trasferimento **dentro lo stesso host Python su iOS**. Il browser continua a parlare solo a 127.0.0.1. Le eventuali connessioni in uscita del modulo dipendono dai [permessi dell’host iOS](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy); non contare su [TCP continuo in background](https://developer.apple.com/forums/thread/717396). Se l’host non permette la connessione o il dispositivo non accetta il client, resta la [procedura assistita](./importazione-ios-telescopi.md), non un server esterno.

### Contratto e punti d'integrazione

1. [NightPlan.schedules](https://github.com/popoloni/astropy/blob/47c23cff7dbeed5e2bd6671f9bea352dfefdf022/analysis/night_plan.py#L194) contiene strategie alternative, non notti da concatenare. Usare solo la [strategia selezionata](https://github.com/popoloni/astropy/blob/47c23cff7dbeed5e2bd6671f9bea352dfefdf022/mobile_app/planner.js#L666). Preparare i dati durante la [selezione attiva](https://github.com/popoloni/astropy/blob/47c23cff7dbeed5e2bd6671f9bea352dfefdf022/mobile_app/ios_app.py#L160), poi rilasciare il lock. Non fare I/O verso strumenti durante il calcolo, il polling o il cambio strategia. Associare l'export al risultato visualizzato, inclusi ID richiesta, revisione e parametri; non esportare un piano precedente dopo una modifica.
2. Lo [slot mobile](https://github.com/popoloni/astropy/blob/47c23cff7dbeed5e2bd6671f9bea352dfefdf022/mobile_app/ios_app.py#L83) conserva minuti relativi a startUTC, etichette, nome e frazione del residuo. Serializzare invece dalla tripla (inizio, fine, oggetto) prima di perdere il collegamento. Il [payload](https://github.com/popoloni/astropy/blob/47c23cff7dbeed5e2bd6671f9bea352dfefdf022/mobile_app/ios_app.py#L98) converte radianti in gradi: dichiarare unità e riferimento astronomico, verificare la convenzione del firmware su un campione, non inviare valori grezzi. Non interpretare la frazione di completamento come tempo o conteggio.
3. Proposta JSON versionata: sera locale e zona IANA, identificatori sito/balcone/posizione, revisione, scope e montatura, strategia; per blocco ID stabile, nome, centro, campo effettivo, rotazione se nota, inizio/fine UTC, finestra libera, posa, filtro, gain, pannelli e margine di preparazione. GPS solo se necessario, niente cronologia, credenziali o intero profilo. L'export di una località non è l'export del piano.
4. Lo [scheduler](https://github.com/popoloni/astropy/blob/47c23cff7dbeed5e2bd6671f9bea352dfefdf022/analysis/scheduling.py#L59) riserva preparazione iniziale e fra blocchi. Il tempo dei light non equivale necessariamente alla durata della task: misurare se autofocus, calibrazione e GoTo consumano lo slot del firmware. Non sottrarli due volte né estendere automaticamente gli estremi. Dopo arrotondamenti e conversioni verificare di nuovo il campo intero, non il solo centro. La maschera ottica non garantisce libertà meccanica nel movimento, visibilità delle stelle di calibrazione o sicurezza del parcheggio.
5. Il [registro](https://github.com/popoloni/astropy/blob/47c23cff7dbeed5e2bd6671f9bea352dfefdf022/documentation/SESSION_PLANNING_GUIDE.md) accredita solo integrazione accettata: nessun aggiornamento automatico al trasferimento o alla sola notifica di fine. Live rimane una simulazione. Tenere eventuali ricevute fuori da observatory.json e astroscope-display.json.

### Restrizioni concrete

- **DWARF mini**: incluso nell'[editor Android](#apk-53). Il [manuale specifico, §3.6](https://help.dwarflab.com/docs/DWARF-mini-Smart-Telescope-User-Manual?locale=en) documenta esecuzione dopo disconnessione, non dopo spegnimento, minimo 10 minuti per target e sincronizzazione anche a piano iniziato prima della fine. **Anticipo:** il §3.6.1 del manuale Mini indica le 12 ore precedenti; il §3.6.5 descrive il recupero tardivo. Per l’uso normale sincronizzare nelle 12 ore prima dell’inizio e seguire l’orario ammesso dall’app. I [messaggi d’errore](#apk-54) non dimostrano un anticipo minimo universale di 5 minuti. Un blocco libero di 8 minuti è da ripianificare o escludere esplicitamente, non portare a 10 sconfinando. [AstroScope](https://github.com/popoloni/astropy/blob/47c23cff7dbeed5e2bd6671f9bea352dfefdf022/scope_data.json) limita Alt/Az a 15 s, EQ a 180 s e mosaico a EQ. Il [gain Auto con riferimento 60](https://github.com/popoloni/astropy/blob/47c23cff7dbeed5e2bd6671f9bea352dfefdf022/config/exposure.py#L25) non è un indice di comando. Le corrispondenze dell’editor sono ricostruite nel [§6](#verifica-app); resta da confrontarle con le capacità effettive del Mini. Il [SDK indipendente](https://github.com/alikh31/dwarflab-sdk) non dichiara test sul Mini; la prova su DWARF 3 non basta.
- **Vespera Passengers**: vespera_passenger nel planner, [vespera1ed nel client](#apk-55). Alt/Az, pose fino a 15 s nel profilo, campo arrotondato nel planner a 2,40° × 1,80°; nel client 2,3896° × 1,7922°. Non usare quello del Vespera II. Il [protocollo di avvio](#apk-41) è distinto dalla semplice lettura. La [FAQ Vaonis](https://support.vaonis.com/portal/en/kb/articles/are-you-planning-to-open-an-api-for-vespera-passengers) non indica un'API aperta. Finché manca una sessione di comando autorizzata, produrre una scheda con orari locali, coordinate e parametri per [Plan My Night](https://support.vaonis.com/portal/en/kb/articles/plan-my-night-tutorial-24-3-2023): è trascrizione assistita, non importazione. Non tradurre automaticamente i pannelli stimati in CovalENS o il residuo in storeId.

### Prova che decide il rilascio

- **Offline:** stessa sera, posizione, montatura, impostazioni e strategia su CLI e iOS devono produrre gli stessi blocchi UTC; testare cambio d'ora, mezzanotte, cambio di posizione, piano obsoleto, blocco troppo breve, campo ritagliato e duplicati. Nessun invio implicito.
- **Mini:** primo esperimento in Alt/Az, un target fisso nel campo nativo, niente mosaici, intervallo ampio, filtri e gain confermati. Leggere versione, clock e piani esistenti senza alterarli. In prova presidiata, trasferire un nuovo piano senza sostituire altri, verificare ID, estremi e parametri riletti, disconnettere il client, verificare avvio e risultato. Se serve la connessione continua, fallisce il requisito di autonomia. Se serve abbinamento con l'app, distinguere configurazione iniziale da uso ordinario.
- **Passenger:** verificare prima l'accesso legittimo ai comandi e un ciclo di controllo documentato per il firmware. Fino ad allora non investire nel driver di scrittura né dichiarare supporto diretto. Nessuna dipendenza del progetto Mini da questo esito.

<a id="verifica-app"></a>

## 6. Verifica delle app e confronto con AstroScope

**Esito:** esportare una strategia è fattibile; convertirla in un piano eseguibile senza controlli non lo è. Per il **Mini** è ricostruito il percorso che prepara il pacchetto nativo, non l’accettazione da un altro client. Per il **Passengers** è ricostruita la trasformazione da bozza a comando locale, non una registrazione indipendente del controller. Nessuno dei due trasferimenti equivale a importare una bozza.

### Prova ripetibile sul clone

[Script di confronto](https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/documentation/night-plans/verifica-compatibilita.py), accanto al [clone](https://github.com/popoloni/astropy/tree/feature/1.5.0-beta.1/), con sola libreria standard. Dalla cartella che contiene questo documento: `python3 -B -S verifica-compatibilita.py --dettagli`. Omettere `--dettagli` per i soli totali. Lo script usa [il calcolo del frontend mobile](../../mobile_app/ios_app.py#L158) senza avviare il server; sostituisce in memoria la lettura del registro con un profilo vuoto e legge le liste Mini dall’APK. Non modifica il pianificatore, non prova una trasmissione.

Caso riprodotto su `47c23cf`: Milano, posizione `main`, sera del **17 dicembre 2026**, Europe/Rome, 17:14–07:24 CET, crepuscolo civile, Alt/Az, pose 10 s, preparazione 120 s, multi-notte e deduplicazione attive. I numeri sono **blocchi segnalati / blocchi della strategia**, non percentuali generali di compatibilità. Le strategie sono alternative.

| Strategia | Mini: meno di 600 s | Passengers: meno di 300 s | Passengers: Sole alto* | Passengers: almeno una delle due |
|---|---:|---:|---:|---:|
| `longest_duration` | 4/13 | 3/10 | 0/10 | 3/10 |
| `max_objects` | 6/16 | 3/13 | 0/13 | 3/13 |
| `optimal_snr` | 6/16 | 3/13 | 0/13 | 3/13 |
| `minimal_mosaic` | 4/13 | 3/14 | 0/14 | 3/14 |
| `difficulty_balanced` | 6/15 | 3/12 | 0/12 | 3/12 |
| `mosaic_groups` | 4/13 | 3/10 | 0/10 | 3/10 |
| `best_imaging_window` | 11/26 | 4/21 | 3/21 | 6/21 |

\* Stima: [Sole geometrico di AstroScope](../../astronomy/celestial.py#L98) sopra −9,5° ad almeno un estremo, non riproduzione esatta delle effemeridi e del campionamento Vaonis. Un blocco può avere due segnalazioni. Non sono verificate qui la zona di cielo Vaonis, le condizioni di connessione o l’accettazione del firmware.

Esempi: in `longest_duration` il Mini dedica a NGC 2392 **20:16:04–20:16:14**. Sono 10 secondi, non 10 minuti. In `best_imaging_window` il Passengers inizia NGC 1342 alle **17:16:51**, con Sole stimato a −6,31°: l’intervallo è lungo, ma parte troppo presto per la selezione grafica. Sono incompatibilità di **trascrizione diretta**: lo [scheduler](../../analysis/scheduling.py#L59) riserva la preparazione fuori dal blocco e accetta integrazioni parziali. L’intervallo nativo potrebbe comprendere altre fasi. Non allungarlo oltre la finestra libera né eliminare attività senza mostrarlo.

### Mini — cosa entra davvero nel piano

- **Identità e parametri.** [DWARF_MINI](#apk-56) ha ID 4, non l’ordinale 3. L’[editor](#apk-57) usa il [caricatore](#apk-58) di [params_range.json](#apk-59), riga `deviceId=4, cameraId=0`. Usare `values`, non `darkFrameValues`. Le liste sono quelle della build; il dispositivo e la montatura possono restringerle.
- **Posa.** Si uniscono `expRange.values` ed `expValues.value`. La coppia salvata è [shutterName / shutterIndex](#apk-60), non semplicemente la durata. Secondi → indice: `1→120, 1.3→123, 1.6→126, 2→129, 2.5→132, 3.2→135, 4→138, 5→141, 6→144, 8→147, 10→150, 13→153, 15→156, 30→159, 45→160, 60→162, 90→163, 120→165, 180→168`. Default 15 s. Mantenere anche il tetto Alt/Az di 15 s di AstroScope.
- **Gain e filtro.** `gainIndex` è il valore 40…240 a passi di 10, non la posizione nella lista; default 60. [Astro = 1, HO/Duo-Band = 2](#apk-61), default 1. Il nome filtro dipende dalla lingua. I controlli AstroScope di [durata](../../config/session.py#L128) e [gain](../../config/exposure.py#L42) accettano rispettivamente **7 s e 65**: prova eseguita, nessuno dei due compare nelle liste Mini. Non arrotondare in silenzio; il riferimento di calcolo Auto=60 non dimostra l’esistenza di una modalità Auto nel messaggio.
- **Coordinate.** Il [salvataggio da catalogo o manuale](#apk-62) e le [conversioni](#apk-63) confermano AR in **ore** e Dec in **gradi**. Dall’AR in gradi: `(AR / 15) mod 24`; da [AstroScope internamente in radianti](../../models/celestial_objects.py#L63) convertire prima in gradi. Esempio: 82,5° → 5,5 h; Dec −5° resta −5°. Verificare separatamente epoca e precessione. Non applicare la divisione per 15 al Passengers.
- **Durata e salvataggio.** [L’editor](#apk-64) chiama un [controllo bloccante](#apk-65): `endTime − startTime ≥ 600` in secondi. Il [nuovo task](#apk-66) è JSON Gson, stato iniziale idle, deep sky, versione parametri 1; [origine](#apk-67) editor/atlante/manuale = 0/1/2. [count e stacked](#apk-68) partono da zero: non è dimostrato che `count` imposti il numero di light. La [stima dei tempi](#apk-69) è una richiesta distinta, non una ricevuta di esecuzione.
- **Mosaico.** Le [scale](#apk-70) sono [centesimi](#apk-71) da 100 a 180 a passi di 10 per asse. [Una, due o quattro aree](#apk-72) secondo gli assi ingranditi. [Rotazione libera](#apk-73) riservata alla famiglia Draco, non al Mini: il marcatore è −1, non un angolo di −1°. Rispettare il vincolo EQ del planner. L’[approssimazione di tempo](../../astronomy/visibility.py#L269) da sola non determina scala e inquadratura.
- **Piano intero.** [focusMode=1 fissa il fuoco, calibrationMode=1 salta la calibrazione](#apk-74), non le abilita. [Flag](#apk-75) normalmente a 0. [Avviso di compatibilità](#apk-76) per i controlli avanzati sotto protocollo 2.5; il fatto che l’app consenta di proseguire non garantisce l’effetto.

### Mini — sincronizzazione e verifica

1. [Controllo prima dell’invio](#apk-77): connessione, ruolo [host = 0](#apk-78) effettivamente noto e [compatibilità modello/hardware](#apk-79). Il [gestore](#apk-80) aggiorna il ruolo tramite notifica o stato del dispositivo. Per ID 4, se nota, la [versione protocollo](#apk-81) passa per `isSupportScheduleOfD2` (≥1.7), non il ramo ID 2 (≥1.9). Se ignota, quel test non blocca: non equivale a supporto accertato. Non confondere questi numeri con intestazione 3.2, versione parametri 1, APK o firmware.
2. [Sincronizzazione prima della fine](#apk-82): [ora in ms < fine in secondi × 1000](#apk-83), anche a notte iniziata. I [promemoria 12 h / 5 min](#apk-84) sono nei rami DWARF 2: quel codice da solo non prova un blocco Mini. Il [manuale Mini, §3.6.1](https://help.dwarflab.com/docs/DWARF-mini-Smart-Telescope-User-Manual?locale=en) indica invece esplicitamente le 12 ore prima dell’inizio per Sync; non dedurne un minimo di 5 minuti. Rimangono possibili [rifiuti del dispositivo](#apk-85), fra cui −16308 troppo presto, −16312 troppo breve, −16313 scaduto, −16314 limite anti-attorcigliamento. Il [confronto di posizione](#apk-86) con [tolleranza di circa 0,1° per asse](#apk-87) è nel percorso remoto, non una soglia locale universale. Il [controllo sull’orizzonte](#apk-88) non sostituisce la maschera del balcone.
3. [Estremi](#apk-20): se `start > 0` e `end > start`, vince l’intestazione, **anche se non coincide con i task**. Solo altrimenti tenta minimo/massimo dei task validi. Un esportatore deve controllare entrambi. Il [mapper](#apk-23) trasforma lo stato da “da sincronizzare” a “in attesa di scatto”, mantiene `syncState` separato e inserisce la versione hardware se presente. Nessun MAC locale o risultato di cattura nel mapping in uscita.
4. La sincronizzazione 16100 e la sostituzione sono rami distinti. [Conflitto](#apk-89) −16302, `canReplace` e ID in conflitto non autorizzano a sovrascrivere. In caso di timeout rileggere [elenco e dettaglio](#apk-25). Particolarità: il [client 16103](#apk-90) usa il tipo con nome “TaskById”, ma i [due messaggi](https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/documentation/night-plans/protocolli/dwarf/shooting_schedule.proto) hanno lo stesso campo stringa n. 1. Non scambiare l’ID piano con l’ID attività. La [riconciliazione locale](#apk-91) non prova l’importazione di una bozza di terzi.
5. Le notifiche [15248 piano](#apk-47) e [15249 attività](#apk-92) non certificano i secondi accettati. Persino lo [stato 2 del task](#apk-93) può accompagnare un avviso di guida e posa ridotta. Non accreditare automaticamente il registro.

### Vespera Passengers — dalla bozza all’osservazione

- **Quale notte?** La [scelta della data](#apk-94) usa [Sole con altezza arrotondata a −10°, campionamento di un minuto](#apk-95). Non corrisponde al crepuscolo civile di −6°. Il [grafico](#apk-96) aggiunge 90 min ai due lati. Il [salvataggio](#apk-97) passa `startObservation.getTime()` al repository: **night_date è l’inizio del grafico, cioè riferimento serale meno 90 min**, non mezzanotte né primo target. I [tempi di ciascun target](#apk-98) sono indipendenti. La serializzazione delle date segue l’adattatore del §1.
- **Quali finestre?** La [curva](#apk-99) rende non selezionabili i margini prima/dopo le soglie solari e calcola un minimo grafico di 300.000 ms. Il [controllo dello spazio disponibile](#apk-100) considera i punti selezionabili. Default [altezza 20–80°, azimut completo](#apk-101), oppure zona dell’osservatorio. 5 minuti è un vincolo dell’editor, **non** un rifiuto firmware dimostrato. L’[avviso di data passata](#apk-102) può consentire di avviare comunque se rimangono attività e sono soddisfatti gli altri controlli; non prova il recupero del tempo perso.
- **Quale strumento?** `vespera1ed` è il [modello](#apk-55); per un piano collegato [linkedInstrument viene confrontato con wifiName](#apk-103), non con il modello. La [ripresa](#apk-104) dipende anche da filtro, stato resumable e catture presenti. I [10 slot](#apk-105) servono alle [catture memorizzabili](#apk-106), non sono un massimo di 10 target per notte. Il residuo di AstroScope non identifica una cattura Vaonis.
- **Catalogo e manuale.** Per avviare una notte salvata il client risolve gli ID nel [catalogo locale](#apk-107) o nell’[archivio manuale locale](#apk-108). Calcola i parametri con [regole per modello, filtro e oggetto](#apk-109) oppure con camera e tipo del target manuale. La [conversione](#apk-13) usa `storeId` per riprendere, altrimenti costruisce l’osservazione. Le sole coordinate non sostituiscono gli ID per riaprire una bozza Orion. La [chiamata finale](#apk-110) è locale: non serve dedurne né un POST cloud a ogni avvio né la possibilità di inizializzare un client indipendente offline.
- **Coordinate.** [AR e Dec sono in gradi](#apk-111): 5 h 30 min → 82,5°. Per il [catalogo](#apk-112) il centro deriva dalle impostazioni e la [rotazione è equatoriale](#apk-113). Nel [ramo manuale](#apk-114) il bersaglio parte da AR/Dec dell’oggetto con rotazione 0. Non promettere che una rotazione o un ricentraggio arbitrari sopravvivano a questo percorso.
- **Camera manuale.** I [cursori](#apk-115) convertono i secondi interi in [microsecondi](#apk-116) e i dB in decimi di dB. Esempio: **10 s e 20 dB → exposure=10000000 e gain=200**. La coppia è [salvata insieme](#apk-117) e [riattivata se entrambi presenti](#apk-118). Il [repository](#apk-119) e il [corpo locale](#apk-120) mantengono le unità, con campo `exposureMicroSec`. I [cursori della build](#apk-121) arrivano a 30 s e, con i [default del modello](#apk-122), 30 dB. Non aumentare automaticamente i limiti di AstroScope (15 s, 1–27 dB manuali); se il gain è automatico non sostituirlo col riferimento numerico.
- **Campo.** La [camera specifica](#apk-123) è 2880 × 2160, 2,3896° × 1,7922°. Il [fattore 4](#apk-124) limita anche l’[area](#apk-125); l’[editor ridimensiona](#apk-126) oltre **17,13056448 gradi²**, lato quadrato massimo ≈4,13891°. Il [test di AstroScope](https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/tests/test_panel_grid.py#L90) ammette 4,16° × 4,16° senza ritaglio: **+1,022% di area**. Segnalare la perdita d’inquadratura e rivalutare il campo; la griglia equivalente 2 × 3 è un costo temporale, non sei comandi CovalENS.
- **Connessione e riscontro.** [Il client richiede controllo master, connessione e assenza di blocco/spegnimento](#apk-127); l’avvio di un’operazione verifica anche l’assenza di un’altra in corso. Il [connettore completo](#apk-128) non è una sonda passiva: può [impostare l’ora](#apk-129) e [richiedere il controllo](#apk-130). L’[avvio](#apk-131) passa l’autorizzazione disponibile. Il solo [success](#apk-132) non prova la cattura. L’app correla [piano attuale o precedente, ID, versione e utente](#apk-133). Gli [stati](#apk-134) distinguono attesa, inizializzazione, attesa target, ritentativo, osservazione e fine. Controllare [errori e conteggi per tentativo](#apk-135): [l’indice corrente](#apk-136) non conta i successi.

### Verifica supplementare dei metodi mancanti in JADX

Nei punti in cui il Java generato si interrompe, ho controllato i riferimenti e i registri delle istruzioni nel DEX originale. Per ritrovarli in **queste build**: `code_off` è l’offset in byte del `code_item`; i PC sono esadecimali in unità di 16 bit dall’inizio delle istruzioni. Sono prove di chiamate del client, non tracce di rete.

| DEX e metodo | code_off | Riscontro |
|---|---|---|
| [Mini classes5](#apk-137), [ScheduleDetailVM$n.invokeSuspend](#apk-138) | `0x5ae300` | `0074/0078` modello/hardware, `007c` controllo, `0093` risoluzione estremi, `00a1` mapper; `00ab/00ae` replace **oppure** `00b7/00ba` sync e serializzazione del pacchetto. |
| Mini, [ScheduleDetailVM$k.invokeSuspend](#apk-139) | `0x5ad720` | `0059` syncState, `0067/0071` lettura e confronto MAC nel ramo già sincronizzato, `00d1` ID piano. |
| [Vaonis classes2](#apk-140), [PlanMyNightRepository$savePlannedNight$2.invokeSuspend](#apk-141) | `0x3ded74` | `004f/0058` ID esistente o nuovo, `0066` nuova versione UUID, `009d` conversione target, `00a9` selectedDate → registro v11 → `00bb` costruttore OrionPlannedNight, `00d8/00f8` modifica o creazione. |
| Vaonis, [PlanMyNightDetailViewModel.convertTargetToTarget](#apk-142) | `0x443454` | `0105/011f` ricerca e parametri manuali; `0186/01ea` ricerca e parametri di catalogo. |

### Cosa resta da decidere sul campo

| Punto aperto | Prova discriminante | Impatto |
|---|---|---|
| Mini: un client autonomo può programmare questo esemplare? | Su unità propria, con normale sessione di controllo, confrontare un piano nativo già presente con la rilettura. Solo in prova presidiata: un nuovo piano senza conflitti, risposta, rilettura, disconnessione, esito dopo la riconnessione. | È il primo candidato a un modulo di trasferimento iOS separato dal motore di calcolo; nessun supporto diretto dichiarato prima della prova. |
| Passengers: è disponibile una sessione indipendente autorizzata? | Identificare modello e firmware, verificare disponibilità e condizioni della sessione; solo in seguito confrontare comando, versione del piano attivo e tentativi dopo disconnessione. | Finché manca questa prova, scheda per Singularity. Non è stato dimostrato né un divieto universale del firmware né l’accesso di terzi. |
| Entrambi: tempi e risultati sono equivalenti? | Confrontare inizio richiesto, preparazione, primo/ultimo light e integrazione accettata; controllare puntamento, epoca, orientamento e ingombro reale. | Conservare distinte finestra di visibilità, durata della prenotazione e integrazione. Non aggiornare il registro col tempo prenotato. |

**Priorità per AstroScope:** prima una verifica di esportabilità offline sulla sola strategia scelta, distinta dall’ottimizzazione astronomica. Mostrare quale target non è rappresentabile e perché, senza modificare il piano originale. In seguito, se necessario, ripianificare entro le finestre effettive e ripetere i controlli. Nessun driver, dipendenza di rete o processo persistente nel nucleo condiviso iOS/desktop.

<a id="piano-ios"></a>

## 7. Piano di sviluppo — AstroScope in Pythonista 3.4 e Juno 5

**Obiettivo:** scegliere una strategia, verificarla per un singolo esemplare, inviare una sola volta l’intera notte e poter chiudere l’host iOS dopo la conferma. La notte deve proseguire sul telescopio. Non si aggiunge ad AstroScope un ciclo che aspetta ogni orario per impartire GoTo o avviare singole pose.

**Stato al 23 dicembre 2026:** progetto, non funzionalità installata. Base: [AstroScope 1.4.2](https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/README.md#L7), commit `47c23cf`. Le evidenze del [§6](#verifica-app) riguardano il calcolo locale e i client Android, non un test di accettazione iOS o del firmware. [Procedura da campo, passo per passo](./importazione-ios-telescopi.md).

| Consegna | Mini | Passengers | Quando considerarla disponibile |
|---|---|---|---|
| Oggi, 1.4.2 | Trascrizione in DWARFLAB e Sync | Trascrizione in Singularity e Start plan | Funzioni dei produttori; nessun importatore di file AstroScope verificato |
| A. Preparazione offline | Scheda, file di piano, controlli specifici | Stesse funzioni, regole diverse | Stesso risultato sui due host in modalità aereo; niente rete verso il telescopio |
| B. Trasferimento iOS | Lettura, poi sincronizzazione nativa sperimentale | Scheda e, se possibile, sola lettura dello stato | Per ciascun host: capacità di rete, sessione valida e confronto con un esemplare reale |
| C. Esecuzione senza app ufficiale | Solo dopo collaudo di disconnessione | Condizionata anche a una via autorizzata per i comandi | L’esito si registra per modello, firmware e host. Un successo sul Mini non convalida il Passengers |

### 7.1 Architettura e responsabilità

- **Un solo progetto e un solo punto d’ingresso**: [main.py](../../mobile_app/main.py#L18), interfaccia WebView in Pythonista e Output → Browser in Juno. Mantenere [avvio, arresto e URL temporaneo locali](../../mobile_app/ios_app.py#L371) e [politica delle connessioni della pagina](../../mobile_app/ios_app.py#L264). Nessun secondo server, app compilata, Mac, Raspberry Pi, servizio cloud o installazione con pip richiesti all’osservatore. La rete Wi-Fi locale è necessaria per l’invio, non per il calcolo.
- **Nucleo condiviso puro** in [analysis/](https://github.com/popoloni/astropy/tree/feature/1.5.0-beta.1/analysis): istantanea del piano, trasformazione degli orari e delle coordinate, verifiche e scheda leggibile. Nessun accesso a rete, file, librerie native o stato dell’interfaccia durante la conversione. Non modificare la classifica delle strategie per adeguarla silenziosamente a un produttore.
- **Interfaccia e persistenza** in [mobile_app/](https://github.com/popoloni/astropy/tree/feature/1.5.0-beta.1/mobile_app): pagina → richieste alla sola origine locale → Python. Il backend conserva la selezione e scrive i documenti su richiesta. Il codice di rete è isolato e caricato solo con un’azione esplicita. Mai un socket verso lo strumento da JavaScript.
- **Adattatori facoltativi Python**: un solo strumento selezionato alla volta; nessun inoltro di URL arbitrari. Per il Mini, prototipo a libreria standard con trasporto WebSocket binario e codifica limitata ai tipi dei due schemi, confrontata con messaggi di riferimento. [base.proto](https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/documentation/night-plans/protocolli/dwarf/base.proto) e [shooting_schedule.proto](https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/documentation/night-plans/protocolli/dwarf/shooting_schedule.proto) sono specifiche, non un runtime: non richiedere compilatore o estensioni binarie sul telefono. Se trasporto o compatibilità non superano le prove, distribuire la sola consegna A. Per Vaonis non includere un driver di scrittura finché mancano le condizioni del §7.4.
- **Rete e sospensione:** provare separatamente il permesso Rete locale di Pythonista e di Juno, non quello della sola app ufficiale. La prima [connessione TCP locale in uscita](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy) può richiedere il consenso. Il codice Python non può sostituire i permessi dell’app che lo ospita. Lasciare l’host in primo piano fino alla rilettura; al ritorno da [sospensione](https://developer.apple.com/forums/thread/717396) non presumere che la connessione sia valida. Aprire il progetto completo in una posizione scrivibile, come da [guida mobile](../../mobile_app/README.md#L7) e [guida di Juno](https://juno.sh/juno-python-ide/).

### 7.2 Sequenza di lavoro e criteri di completamento

| Fase | Intervento verificabile | Prova di uscita |
|---|---|---|
| 0 · Riprodurre la base | Conservare come riferimento la notte di Milano del §6. Rilevare su ciascun host avvio, salvataggio/riapertura locale e permessi LAN con un interlocutore di prova noto. Annotare versioni host, iOS, app e firmware. | La prova di rete è separata: anche in caso di rifiuto la pianificazione resta disponibile. |
| 1 · Acquisire la notte | Nuovo modulo proposto `analysis/plan_export.py`. Acquisire i dati originali sotto [selezione attiva](../../config/session.py#L212) in [calculate](../../mobile_app/ios_app.py#L158), dalle [triple originali](../../analysis/night_plan.py#L194), prima di produrre le etichette della pagina. | Per ogni strategia, identico ordine, oggetti e istanti UTC dell’originale. Nessuna ricerca per solo nome. Nessun I/O sotto il blocco di configurazione. |
| 2 · Controllare compatibilità | Nuovo `analysis/plan_compatibility.py`: regole comuni, profili Mini e Passengers, motivazioni per blocco, confronto tra richiesta e rappresentazione nativa. | Ritrova i conteggi della tabella del §6 con gli stessi parametri; 7 s e gain 65 segnalati sul Mini, 4,16° quadrati segnalati sul Passengers. |
| 3 · Rendere utilizzabile l’export | In [Plan → Tonight](../../mobile_app/planner.html#L321), accanto alla [strategia selezionata](../../mobile_app/planner.js#L666), aggiungere **Verifica piano**, **Copia scheda**, **Salva piano**, **Riapri piano**. Mostrare data, strumento, righe incompatibili e differenze. | Un file riaperto ricrea la scheda anche dopo il riavvio, senza toccare registro o siti. Esportabile come bozza anche se non inviabile. È già una consegna completa per entrambi i modelli. |
| 4 · Leggere il Mini | Nuovo adattatore proposto `mobile_app/dwarf_transfer.py` dietro **Verifica strumento**. Identificare modello, ruolo, hardware e protocollo. Leggere elenco e dettaglio di un piano già presente. | Nessun comando di programmazione o movimento. Confronto di ID, intervalli e valori rispetto al piano noto. Elenco vuoto è una lettura valida, non una convalida del formato. |
| 5 · Programmare il Mini | Abilitare **Programma sul Mini** soltanto nel collaudo. Mostrare prima l’esemplare e il confronto con la notte richiesta. Una conferma → un invio → rilettura → ricevuta. | Un campo nativo, poi due target oltre mezzanotte; attesa, esecuzione senza host e risultato verificati sullo stesso firmware. Un conflitto non modifica le prenotazioni presenti. |
| 6 · Passengers, lavoro indipendente | Consegna A subito; separatamente provare l’identificazione passiva. Verificare se esiste una sessione di comando autorizzata per quel firmware e se il relativo client può funzionare nei due host. | Senza tale prova non mostrare **Invia**. Se ottenuta, convalidare piano, versione e tentativi sul dispositivo, poi ripetere il collaudo di autonomia. |
| 7 · Distribuire | Aggiornare le liste di [build_ios.py](https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/utilities/build_ios.py#L13), [script serviti](../../mobile_app/ios_app.py#L28) e [caricamento HTML](../../mobile_app/planner.html#L341). I moduli Python in analysis sono inclusi ricorsivamente; quelli mobili richiedono elenco esplicito. | Verificare sintassi compatibile Python 3.10, import in entrambi gli host e avvio da ZIP pulito. Includere solo il codice e i dati statici necessari, mai piani, indirizzi di apparati, ricevute o stato personale. |

**Ordine pratico:** la fase 7 si ripete a ogni consegna. Pubblicare l’export dopo 0–3, senza attendere l’hardware. Portare prima il Mini da lettura a scrittura; la dipendenza esterna Vaonis non deve bloccare il resto. Mosaici, EQ, riprese multi-notte e personalizzazioni avanzate restano visibili nella scheda ma fuori dalla prima prova diretta; validarli separatamente.

### 7.3 Contratto dati, controlli e riapertura

**Sorgente.** [Lo slot reso alla pagina](../../mobile_app/ios_app.py#L83) contiene scarti in minuti, etichette, nome e avanzamento: non basta a ricostruire un ordine di cattura. Conservare una copia minima per strategia associata allo stesso risultato in memoria della [coda del planner](../../mobile_app/ios_app.py#L183), senza inviare al browser un secondo catalogo. Esportare **una** strategia; il cambio di strategia non genera necessariamente una nuova revisione.

| Gruppo proposto nel file `astroscope.night/1` | Dati e regole |
|---|---|
| Identità | ID locale del piano, versione dello schema e del planner, revisione dell’assetto, data di generazione, strategia. Distinti da ID programma/oggetto del produttore e ID di un tentativo di invio. |
| Sito e notte | ID di osservatorio, balcone e posizione; sera locale risolta anche in Auto, fuso IANA, crepuscolo, modello, montatura e configurazione usata. Ricavare posizione esatta dal sito locale verificato quando necessaria; non esportare per default GPS, profilo intero, storico o credenziali. |
| Blocco | ID univoco anche per ripetizioni, ordine, nome, riferimento di catalogo se disponibile, tipo e membri di eventuale mosaico, AR/Dec in gradi con riferimento esplicito, inizio/fine UTC, limiti della finestra libera, preparazione separata. Inizio incluso, fine esclusa. |
| Acquisizione | Posa in secondi, filtro, gain con modalità e unità, campo richiesto ed effettivo, ritaglio, rotazione se nota, pannelli stimati. Non usare il progresso, la stima dei frame o il residuo come comandi del dispositivo. |
| Esito | Per ogni blocco: compatibile, da verificare o non rappresentabile, regola e valore riscontrato. Le verifiche salvate sono informative: ricalcolarle alla riapertura. La ricevuta del telescopio rimane separata. |

1. **Non confondere precisione e visualizzazione.** Usare gli istanti UTC originali per durate e ordinamento; stampare data, ora, offset locale e durata. Se il formato di destinazione perde precisione, arrotondare verso l’interno solo come proposta, mostrando il confronto. Ricontrollare durata minima, cicli interi, preparazione, conflitti, orizzonte e ingombro del campo. Se un’ora locale si ripete e l’editor non distingue le due occorrenze, non procedere alla cieca.
2. **Conservare il centro scelto.** I [dati di catalogo](../../models/celestial_objects.py#L63) e la [correzione giornaliera per la visibilità](../../astronomy/celestial.py#L147) hanno ruoli diversi. Per una destinazione J2000 usare il centro con quell’epoca, non le coordinate già corrette del giorno. Se l’epoca è incerta segnalarla; non tradurre un gruppo in un singolo target arbitrario.
3. **Regole del Mini.** Durata ≥600 s, pose e gain discreti del §6, filtro supportato e limite della montatura. Niente rotazione libera. Una finestra di 8 minuti non diventa di 10: proporre una diversa finestra verificata o l’esclusione esplicita. Se cambia la posa, ricalcolare l’esposizione e la pianificazione. Non moltiplicare il tempo per il numero stimato di pannelli una seconda volta.
4. **Regole del Passengers.** Incrociare maschera del balcone, settore dell’osservatorio, intervallo selezionabile al crepuscolo e minimo grafico di 5 minuti. L’altezza solare del §6 è un controllo preliminare, non l’orario esatto del selettore iOS. Ricontrollare campo, area, filtro e disponibilità del target. Un valore automatico non equivale a imporre manualmente il valore di riferimento.
5. **Bozze e revisioni.** Proporre salvataggio atomico UTF-8 in una sottocartella locale `Exports/`, nome generato dal server, file temporaneo e sostituzione nello stesso percorso. Usare [copia testo e download](../../mobile_app/observatories.js#L368) solo come alternative. Alla riapertura convalidare versione, dimensione, tipi, numeri finiti, ID e intervalli. Nessun URL o comando eseguibile dal file. Se il sito manca o la configurazione è cambiata, consentire lettura e richiedere nuovo calcolo e confronto prima dell’invio. La scheda non si importa in **Setup → Observatories**.

### 7.4 Trasferimento come operazione esplicita

**Interfaccia proposta, non API già esistenti.** Aggiungere all’[elenco delle operazioni locali POST](../../mobile_app/ios_app.py#L316) azioni distinte per anteprima, salvataggio, lettura strumento, conferma e riconciliazione. Niente scritture attraverso il calcolo, il polling, la riapertura di una pagina, il cambio Wi-Fi o il semplice caricamento del file.

1. L’anteprima è vincolata a ID del calcolo, revisione, configurazione, sera risolta, strategia, lista ordinata e strumento verificato. Il backend confronta i dati correnti; [cambio parametri](../../mobile_app/planner.js#L328), [cambio strategia](../../mobile_app/planner.js#L682), rete o dispositivo diversi annullano il consenso precedente. Un risultato uscito dalla cache richiede una nuova validazione, mai il ripiego sull’ultimo calcolo.
2. Prima di scrivere, rileggere stato, ruolo, disponibilità e conflitti. Rifiutare attività scadute, identità non certa, orologio incoerente e differenze non accettate. Se il protocollo non espone un dato necessario, indicarlo e richiedere una verifica esplicita, senza inventare valori. Il primo collaudo non programma una notte già iniziata.
3. Il backend assegna un ID operazione, registra localmente l’intenzione prima dell’invio e consuma una sola conferma. Una sola scrittura in corso; doppio tocco o ripetizione della stessa richiesta restituiscono lo stato dell’operazione, non un secondo invio. Nessun blocco della configurazione mantenuto durante la rete. Il [client web](../../mobile_app/planner.js#L60) può interrogare l’esito senza ripetere la scrittura.
4. **Mini:** connessione locale normale, WebSocket binario e involucro del §4. Usare stato/ruolo e richieste **16102 → 16103** per la verifica; confrontare un campione nativo prima di costruire `ShootingScheduleMsg` con i JSON di testata e target. Mantenere coerenti ID padre, ID attività, estremi, hardware e versioni. Non dedurre unità di campi ausiliari dai soli orari delle attività. Invio **16100** una volta; verificare risposta, codice, conflitti e piano restituito, quindi ripetere **16102 → 16103**. Confrontare valori normalizzati, non l’ordine delle proprietà JSON. Mai sostituzione automatica, cancellazione o sblocco come strategia di recupero. [Comandi](#apk-17) · [risposta e conflitti](https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/documentation/night-plans/protocolli/dwarf/shooting_schedule.proto#L78).
5. **Passengers:** distinguere bozza Orion e ordine locale. Una lettura di stato non va trasformata in presa di controllo o impostazione dell’ora. Solo se esiste una sessione autorizzata, risolvere i riferimenti reali, costruire [PlanMyNightBody](#apk-110) e usare il percorso di attivazione, non il salvataggio cloud. Correlare ID, versione e utente dell’operazione **corrente**, non attribuire all’invio una vecchia operazione conclusa. Se non c’è conferma, utilizzare Singularity per verificare lo stato prima di decidere altro. [Posizione ufficiale Vaonis](https://support.vaonis.com/portal/en/kb/articles/are-you-planning-to-open-an-api-for-vespera-passengers).
6. **Ricevuta e ripristino:** distinguere `preparato → invio in corso → accettato → verificato sul dispositivo` da `rifiutato` e `esito incerto`. “Verificato” richiede una rilettura coerente, non solo il successo del trasporto. Dopo timeout, arresto dell’host o perdita del Wi-Fi, riconnettere lo stesso esemplare e cercare l’ID; se assente o ambiguo, nessun reinvio automatico. Conservare solo ID, istanti, modello/firmware, parametri confrontati ed esito, senza segreti. Completamento e integrazione accettata sono informazioni successive, distinte dalla ricevuta.

### 7.5 Piano di collaudo e decisione di rilascio

| Verifica | Casi minimi | Esito richiesto |
|---|---|---|
| Calcolo e conversione | 599/600 s Mini; 299/300 s grafico Vaonis; 7/10 s, gain 65/60; AR prossima a 24 h, Dec negativa vicina a zero; notte oltre mezzanotte; cambio d’ora primaverile e autunnale | Nessuno sconfinamento, cambio di unità o correzione silenziosa. Stessi istanti UTC sui due host. |
| Identità e persistenza | Due schede aperte, cambio strategia senza nuova revisione, posizione cambiata, file incompleto, nomi duplicati, riavvio | Mai inviare il risultato sbagliato; riapertura in sola lettura se obsoleto. |
| Host iOS | ZIP pulito e aggiornamento nella stessa cartella; modalità aereo, rete negata, poi concessa; blocco schermo e interruzione durante l’invio | Pianificazione sempre offline. Niente retry di scrittura. Provare separatamente Pythonista e Juno reali. Il [test desktop di Juno](https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/tests/test_mobile_hosts.py#L72) va esteso per forzare il [ramo webbrowser.open](../../mobile_app/ios_app.py#L408), non solo open_new. |
| Trasporto simulato | Risposte di riferimento, messaggio incompleto, errore di ruolo, conflitto, esito positivo con risposta persa, duplicato, firmware diverso, ID o versione diversi | Zero modifiche in lettura, al massimo un invio per consenso; recupero tramite stato e nessuna falsa conferma. |
| Strumento reale | Una prova presidiata in campo nativo, poi due target, disconnessione dell’host dopo conferma, riconnessione finale e verifica dei risultati | Documentare avvio, completamento, eventuali retry, primo/ultimo light e arresto. Se richiede host sempre attivo, non rilasciare come esecuzione autonoma. |

Integrare i test offline nella [suite mobile](https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/tests/check_mobile_release.py#L14). Il [confronto con gli APK](https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/documentation/night-plans/verifica-compatibilita.py) rimane un test di sviluppo, non va incluso né richiesto sul telefono. Tenere un verbale per ogni combinazione: host/versione, iOS, modello/firmware, tipo di rete, prova, ID ridotto, esito di rilettura, esito dopo disconnessione, differenze e possibilità di arresto. Non estendere il risultato da una combinazione all’altra senza prova.

**Uso sul campo:** [preparare i dati](./importazione-ios-telescopi.md#preparazione) → [DWARF Mini](./importazione-ios-telescopi.md#mini) oppure [Vespera Passengers](./importazione-ios-telescopi.md#passengers) → [procedura futura senza app ufficiale](./importazione-ios-telescopi.md#diretto).

## Riferimenti alle build Android esaminate

Percorsi relativi alle copie locali analizzate. I file delle applicazioni di terzi non sono distribuiti con AstroScope. La sigla #L indica la riga della sorgente ricostruita.

<a id="apk-1"></a>**1** · `vaonis/resources/com.vaonis.barnard.apk/AndroidManifest.xml`

<a id="apk-2"></a>**2** · `dwarflab/resources/com.convergence.dwarflab.apk/AndroidManifest.xml`

<a id="apk-3"></a>**3** · `zwo/resources/com.zwo.seestar.apk/AndroidManifest.xml`

<a id="apk-4"></a>**4** · `vaonis/resources/res/values/strings.xml#L3272`

<a id="apk-5"></a>**5** · `vaonis/resources/res/values/strings.xml`

<a id="apk-6"></a>**6** · `vaonis/sources/com/vaonis/barnard/data/api/OrionPlanMyNightAPI.java`

<a id="apk-7"></a>**7** · `vaonis/sources/com/vaonis/barnard/data/repository/planmynight/PlanMyNightRepository.java#L1151`

<a id="apk-8"></a>**8** · `vaonis/sources/com/vaonis/barnard/data/repository/planmynight/PlanMyNightRepository.java#L1547`

<a id="apk-9"></a>**9** · `vaonis/sources/com/vaonis/barnard/di/AppModule.java#L52`

<a id="apk-10"></a>**10** · `vaonis/sources/com/vaonis/barnard/data/api/model/planmynight/GeneratedJsonAdapter.java`

<a id="apk-11"></a>**11** · `vaonis/sources/com/vaonis/barnard/data/api/model/planmynight/OrionPlannedTarget.java`

<a id="apk-12"></a>**12** · `vaonis/sources/com/vaonis/instruments/sdk/StellinaAPI.java`

<a id="apk-13"></a>**13** · `vaonis/sources/com/vaonis/barnard/data/repository/planmynight/PlanMyNightRepository.java#L971`

<a id="apk-14"></a>**14** · `dwarflab/resources/res/values-en/strings.xml#L1185`

<a id="apk-15"></a>**15** · `dwarflab/sources/com/convergence/lib_base/data/db/AppDataDB.java`

<a id="apk-16"></a>**16** · `dwarflab/sources/com/convergence/dwarflab/data/bean/ws/request/WsGetAllShootingScheduleReq.java`

<a id="apk-17"></a>**17** · `dwarflab/sources/com/convergence/dwarflab/data/bean/ws/WsCmd.java#L747`

<a id="apk-18"></a>**18** · `dwarflab/sources/com/convergence/dwarflab/data/bean/schedule/PlanParam.java`

<a id="apk-19"></a>**19** · `dwarflab/sources/com/convergence/dwarflab/data/bean/schedule/TaskParam.java`

<a id="apk-20"></a>**20** · `dwarflab/sources/defpackage/gyb.java#L17`

<a id="apk-21"></a>**21** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/ScheduleDetailFragment.java#L1927`

<a id="apk-22"></a>**22** · `dwarflab/sources/defpackage/ewb.java#L508`

<a id="apk-23"></a>**23** · `dwarflab/sources/com/convergence/dwarflab/data/bean/schedule/ShootingScheduleProtoMapper.java#L48`

<a id="apk-24"></a>**24** · `dwarflab/sources/com/convergence/dwarflab/data/bean/ws/request/WsSyncShootingScheduleReq.java#L41`

<a id="apk-25"></a>**25** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/ScheduleNotifyVM.java#L964`

<a id="apk-26"></a>**26** · `dwarflab/sources/defpackage/ex3.java#L27`

<a id="apk-27"></a>**27** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/h.java#L124`

<a id="apk-28"></a>**28** · `zwo/resources/res/values-it/strings.xml`

<a id="apk-29"></a>**29** · `zwo/sources/com/zwo/seestar/utils/AstroPlanShareUri.java`

<a id="apk-30"></a>**30** · `zwo/sources/com/zwo/kit/api/ZApiServiceSeeStar.java`

<a id="apk-31"></a>**31** · `zwo/sources/com/zwo/seestar/vm/AstroPlanShareViewModel.java#L233`

<a id="apk-32"></a>**32** · `zwo/sources/com/zwo/seestarlib/stars/db/AstroPlanPayloadExtKt.java#L72`

<a id="apk-33"></a>**33** · `zwo/sources/com/zwo/seestar/ac/AstroPlanShareActivity.java#L931`

<a id="apk-34"></a>**34** · `zwo/sources/com/zwo/seestar/ac/AstroPlanShareActivity.java#L695`

<a id="apk-35"></a>**35** · `zwo/sources/com/zwo/seestar/kit/cmd/SetViewPlanParams.java`

<a id="apk-36"></a>**36** · `zwo/sources/com/zwo/seestar/utils/AstroPlanTimeUtilsKt.java`

<a id="apk-37"></a>**37** · `vaonis/sources/com/vaonis/instruments/sdk/models/StellinaContext.java#L19`

<a id="apk-38"></a>**38** · `vaonis/sources/com/vaonis/instruments/sdk/StellinaAPI.java#L95`

<a id="apk-39"></a>**39** · `vaonis/sources/com/vaonis/instruments/sdk/socket/StellinaSocketV2.java#L151`

<a id="apk-40"></a>**40** · `vaonis/sources/com/vaonis/instruments/sdk/InstrumentConnector.java#L413`

<a id="apk-41"></a>**41** · `vaonis/sources/com/vaonis/instruments/sdk/repository/InstrumentRepository.java#L1897`

<a id="apk-42"></a>**42** · `vaonis/sources/com/vaonis/instruments/sdk/repository/InstrumentRepository.java#L4807`

<a id="apk-43"></a>**43** · `dwarflab/sources/com/convergence/dwarflab/net/websocket/MyWsManager.java#L1108`

<a id="apk-44"></a>**44** · `dwarflab/sources/com/convergence/dwarflab/data/websocket/a.java#L31`

<a id="apk-45"></a>**45** · `dwarflab/sources/com/convergence/dwarflab/data/bean/ws/WsModuleId.java#L25`

<a id="apk-46"></a>**46** · `dwarflab/sources/com/convergence/dwarflab/data/bean/ws/WsMessageType.java`

<a id="apk-47"></a>**47** · `dwarflab/sources/com/convergence/dwarflab/proto/NotifyProto.java#L38308`

<a id="apk-48"></a>**48** · `dwarflab/sources/com/convergence/dwarflab/data/bean/ws/WsCmd.java#L420`

<a id="apk-49"></a>**49** · `zwo/sources/com/zwo/seestar/kit/cmd/DevicePort.java#L13`

<a id="apk-50"></a>**50** · `zwo/sources/com/zwo/seestar/socket/SocketManager.java#L233`

<a id="apk-51"></a>**51** · `zwo/sources/com/zwo/seestar/kit/cmd/CmdMethod.java#L12`

<a id="apk-52"></a>**52** · `zwo/sources/com/zwo/seestar/kit/vm/BaseDeviceViewModel.java#L16674`

<a id="apk-53"></a>**53** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/ScheduleDetailFragment.java#L1577`

<a id="apk-54"></a>**54** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/ScheduleNotifyVM.java#L1229`

<a id="apk-55"></a>**55** · `vaonis/sources/com/vaonis/instruments/sdk/models/status/InstrumentModel.java#L87`

<a id="apk-56"></a>**56** · `dwarflab/sources/com/convergence/dwarflab/data/bean/camera/DeviceType.java#L192`

<a id="apk-57"></a>**57** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/ScheduleDetailDialog.java#L3118`

<a id="apk-58"></a>**58** · `dwarflab/sources/defpackage/qe9.java#L105`

<a id="apk-59"></a>**59** · `dwarflab/resources/com.convergence.dwarflab.apk/assets/params_range.json`

<a id="apk-60"></a>**60** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/ScheduleDetailDialog.java#L2943`

<a id="apk-61"></a>**61** · `dwarflab/sources/com/convergence/dwarflab/data/bean/capture/FilterType.java#L23`

<a id="apk-62"></a>**62** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/ScheduleDetailDialog.java#L2885`

<a id="apk-63"></a>**63** · `dwarflab/sources/defpackage/dj.java#L96`

<a id="apk-64"></a>**64** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/ScheduleDetailDialog.java#L2556`

<a id="apk-65"></a>**65** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/ScheduleDetailDialog.java#L3369`

<a id="apk-66"></a>**66** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/vm/TaskDetailVM.java#L349`

<a id="apk-67"></a>**67** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/ScheduleDetailDialog.java#L3149`

<a id="apk-68"></a>**68** · `dwarflab/sources/com/convergence/dwarflab/data/bean/schedule/TaskParam.java#L514`

<a id="apk-69"></a>**69** · `dwarflab/sources/defpackage/e60.java#L26`

<a id="apk-70"></a>**70** · `dwarflab/sources/com/convergence/dwarflab/ui/widget/atlas/MosaicScalePickerView.java#L39`

<a id="apk-71"></a>**71** · `dwarflab/sources/com/convergence/dwarflab/data/bean/atlas/PreviewFrameScaleGear.java#L16`

<a id="apk-72"></a>**72** · `dwarflab/sources/com/convergence/dwarflab/data/bean/atlas/MosaicFovInfo.java#L138`

<a id="apk-73"></a>**73** · `dwarflab/sources/com/convergence/dwarflab/data/bean/schedule/ScheduleTaskRotationPolicy.java#L24`

<a id="apk-74"></a>**74** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/ScheduleDetailFragment.java#L3181`

<a id="apk-75"></a>**75** · `dwarflab/sources/com/convergence/dwarflab/data/bean/schedule/PlanParam.java#L124`

<a id="apk-76"></a>**76** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/ScheduleDetailFragment.java#L4985`

<a id="apk-77"></a>**77** · `dwarflab/sources/defpackage/xrb.java#L19`

<a id="apk-78"></a>**78** · `dwarflab/sources/com/convergence/dwarflab/data/bean/camera/HostSlaveMode.java#L31`

<a id="apk-79"></a>**79** · `dwarflab/sources/defpackage/yrb.java#L9`

<a id="apk-80"></a>**80** · `dwarflab/sources/com/convergence/dwarflab/data/websocket/connection/ConnectionWsRespHandle.java#L127`

<a id="apk-81"></a>**81** · `dwarflab/sources/com/convergence/dwarflab/data/bean/camera/ProtocolVersion.java#L445`

<a id="apk-82"></a>**82** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/ScheduleDetailFragment.java#L1972`

<a id="apk-83"></a>**83** · `dwarflab/sources/defpackage/cyb.java#L10`

<a id="apk-84"></a>**84** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/ScheduleDetailFragment.java#L2613`

<a id="apk-85"></a>**85** · `dwarflab/sources/com/convergence/dwarflab/data/bean/ws/WsRespCode.java#L170`

<a id="apk-86"></a>**86** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/ScheduleDetailFragment.java#L3524`

<a id="apk-87"></a>**87** · `dwarflab/sources/defpackage/eyb.java#L12`

<a id="apk-88"></a>**88** · `dwarflab/sources/defpackage/myb.java#L138`

<a id="apk-89"></a>**89** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/g.java#L1615`

<a id="apk-90"></a>**90** · `dwarflab/sources/com/convergence/dwarflab/data/bean/ws/request/WsGetShootingScheduleReq.java#L41`

<a id="apk-91"></a>**91** · `dwarflab/sources/defpackage/ex3.java#L36`

<a id="apk-92"></a>**92** · `dwarflab/sources/com/convergence/dwarflab/proto/NotifyProto.java#L38810`

<a id="apk-93"></a>**93** · `dwarflab/sources/com/convergence/dwarflab/data/bean/schedule/ScheduleTaskIssuePolicy.java#L38`

<a id="apk-94"></a>**94** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/date/PlanMyNightDateViewModel.java#L366`

<a id="apk-95"></a>**95** · `vaonis/sources/com/vaonis/barnard/domain/usecase/GetSunDetailLifetime.java#L81`

<a id="apk-96"></a>**96** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/graphplan/PlanMyNightViewModel.java#L946`

<a id="apk-97"></a>**97** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/graphplan/PlanMyNightViewModel.java#L859`

<a id="apk-98"></a>**98** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/graphplan/recycler/PlanMyNightDataModel.java#L429`

<a id="apk-99"></a>**99** · `vaonis/sources/com/vaonis/barnard/ui/graph/curve/CurveGraphView.java#L713`

<a id="apk-100"></a>**100** · `vaonis/sources/com/vaonis/barnard/ui/graph/curve/CurveGraphView.java#L880`

<a id="apk-101"></a>**101** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/graphplan/PlanMyNightViewModel.java#L530`

<a id="apk-102"></a>**102** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/detail/recycler/PlanMyNightDetailHeaderViewHolder.java#L162`

<a id="apk-103"></a>**103** · `vaonis/sources/com/vaonis/barnard/screens/instrument/InstrumentPlanMyNightButtonModule.java#L153`

<a id="apk-104"></a>**104** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/graphplan/PlanMyNightViewModel.java#L974`

<a id="apk-105"></a>**105** · `vaonis/sources/com/vaonis/instruments/sdk/models/status/InstrumentModelKt.java#L32`

<a id="apk-106"></a>**106** · `vaonis/sources/com/vaonis/barnard/domain/converters/planMyNight/PlanMyNightConverter.java#L1502`

<a id="apk-107"></a>**107** · `vaonis/sources/com/vaonis/barnard/data/repository/catalog/CatalogRepository.java#L266`

<a id="apk-108"></a>**108** · `vaonis/sources/com/vaonis/barnard/data/repository/ManualTargetRepository.java#L699`

<a id="apk-109"></a>**109** · `vaonis/sources/com/vaonis/barnard/data/repository/catalog/CatalogRepository.java#L1376`

<a id="apk-110"></a>**110** · `vaonis/sources/com/vaonis/barnard/data/repository/planmynight/PlanMyNightRepository.java#L1022`

<a id="apk-111"></a>**111** · `vaonis/sources/com/vaonis/barnard/utils/UnitsUtils.java#L24`

<a id="apk-112"></a>**112** · `vaonis/sources/com/vaonis/barnard/data/repository/planmynight/PlanMyNightRepository.java#L1040`

<a id="apk-113"></a>**113** · `vaonis/sources/com/vaonis/instruments/sdk/models/subs/ObservationSettingsState.java#L264`

<a id="apk-114"></a>**114** · `vaonis/sources/com/vaonis/barnard/data/repository/planmynight/PlanMyNightRepository.java#L1064`

<a id="apk-115"></a>**115** · `vaonis/sources/com/vaonis/barnard/screens/skyMap/compose_ui/SkyMapAdvancedParamsDisplayKt.java#L1136`

<a id="apk-116"></a>**116** · `vaonis/sources/com/vaonis/instruments/sdk/models/subs/ObservationSettingsState.java#L27`

<a id="apk-117"></a>**117** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/graphplan/recycler/PlanMyNightDataModel.java#L456`

<a id="apk-118"></a>**118** · `vaonis/sources/com/vaonis/barnard/data/api/model/planmynight/OrionPlannedTarget.java#L198`

<a id="apk-119"></a>**119** · `vaonis/sources/com/vaonis/instruments/sdk/repository/InstrumentRepository.java#L4858`

<a id="apk-120"></a>**120** · `vaonis/sources/com/vaonis/instruments/sdk/models/body/StartObservationBody.java#L286`

<a id="apk-121"></a>**121** · `vaonis/sources/com/vaonis/barnard/screens/skyMap/compose_ui/SkyMapAdvancedParamsDisplayKt.java#L1077`

<a id="apk-122"></a>**122** · `vaonis/sources/com/vaonis/instruments/sdk/models/status/InstrumentParams.java#L46`

<a id="apk-123"></a>**123** · `vaonis/sources/com/vaonis/instruments/sdk/models/status/StellinaCameraInfo.java#L112`

<a id="apk-124"></a>**124** · `vaonis/sources/com/vaonis/instruments/sdk/models/status/StellinaCameraInfo.java#L62`

<a id="apk-125"></a>**125** · `vaonis/sources/com/vaonis/barnard/ui/mosaic/MosaicMeasureHelper.java#L67`

<a id="apk-126"></a>**126** · `vaonis/sources/com/vaonis/barnard/screens/mosaic/InstrumentScopeView.java#L714`

<a id="apk-127"></a>**127** · `vaonis/sources/com/vaonis/instruments/sdk/models/instrument/Instrument.java#L242`

<a id="apk-128"></a>**128** · `vaonis/sources/com/vaonis/instruments/sdk/InstrumentConnector.java#L345`

<a id="apk-129"></a>**129** · `vaonis/sources/com/vaonis/instruments/sdk/InstrumentConnector$onSocketConnected$2$1.java#L54`

<a id="apk-130"></a>**130** · `vaonis/sources/com/vaonis/instruments/sdk/InstrumentConnector$onSocketStatus$2$4.java#L48`

<a id="apk-131"></a>**131** · `vaonis/sources/com/vaonis/instruments/sdk/repository/InstrumentRepository.java#L1894`

<a id="apk-132"></a>**132** · `vaonis/sources/com/vaonis/instruments/sdk/models/response/OrderResponse.java#L14`

<a id="apk-133"></a>**133** · `vaonis/sources/com/vaonis/barnard/domain/converters/planMyNight/PlanMyNightConverter.java#L123`

<a id="apk-134"></a>**134** · `vaonis/sources/com/vaonis/instruments/sdk/models/status/operations/StellinaPlanOperation.java#L42`

<a id="apk-135"></a>**135** · `vaonis/sources/com/vaonis/instruments/sdk/models/status/operations/StellinaPlanOperation.java#L287`

<a id="apk-136"></a>**136** · `vaonis/sources/com/vaonis/instruments/sdk/models/status/operations/StellinaPlanOperation.java#L445`

<a id="apk-137"></a>**137** · `dwarflab/resources/com.convergence.dwarflab.apk/classes5.dex`

<a id="apk-138"></a>**138** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/ScheduleDetailVM.java#L2601`

<a id="apk-139"></a>**139** · `dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/ScheduleDetailVM.java#L1860`

<a id="apk-140"></a>**140** · `vaonis/resources/com.vaonis.barnard.apk/classes2.dex`

<a id="apk-141"></a>**141** · `vaonis/sources/com/vaonis/barnard/data/repository/planmynight/PlanMyNightRepository.java#L466`

<a id="apk-142"></a>**142** · `vaonis/sources/com/vaonis/barnard/screens/modules/planmynight/detail/PlanMyNightDetailViewModel.java#L785`
