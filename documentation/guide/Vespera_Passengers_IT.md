# Vespera Passengers · Guida operativa iOS

AstroScope Balcony Edition 1.5.0 beta 1 · Passenger V2.6 · Mini Sync RC4

**Per importare una notte basta vederla in Plan My Night e controllarne i blocchi. Fermati prima di Start plan.** L’attivazione è un’operazione distinta: può cancellare i risultati precedenti e far muovere il telescopio all’ora programmata.

## 1. Dalla bozza al Vespera

![AstroScope crea la bozza nel profilo remoto Vaonis. Singularity la sincronizza via Internet. Solo Start plan la invia al Vespera tramite il Wi-Fi del telescopio e la attiva.](Vespera_Passengers_IT.svg)

**Per importare, fermati al punto 3.** Usa lo stesso account e lascia Internet disponibile finché vedi la bozza in **Plan My Night**. Non devi aprire il sito Vaonis né caricare file a mano. Il telescopio può restare spento.

**Per osservare, passa al punto 4 solo sul campo.** Salva prima i risultati da conservare. Se compare **Delete and start**, la conferma può cancellare i risultati precedenti. **Standby** indica che il piano è già programmato, non che manca un passaggio.

## 2. Scegli dove salvare il piano

- **Solo in AstroScope, anche offline.** Con **Review plan** leggi la scheda; **Save draft** la salva come bozza locale in `Exports/`. **Open saved → Read draft** permette di rileggerla. La selezione si ripristina solo se corrisponde al calcolo attuale. Singularity non importa questo file.
- **Nel profilo Vaonis, con Internet.** **Bozza in Singularity** crea un nuovo piano. AstroScope lo rilegge sul server; controlla poi che appaia nell’app. Puoi tenere il telescopio spento.
- **Sul Passengers, tramite Singularity.** Solo quando sei pronto per osservare, collega l’app allo strumento e attiva il piano. I comandi di invio di Mini Sync RC4 riguardano il DWARF Mini, non il Passengers.

Nella prova su iPhone, dopo la pulizia della libreria, le tre bozze A, B e C descritte qui sono state create e sono apparse in Singularity. La prova non identifica la causa del problema precedente, non rende necessaria la pulizia e non dimostra l’esecuzione di quelle notti sul telescopio.

## 3. Prepara la notte in AstroScope

1. Chiudi la sessione precedente. Estrai la beta integrata in una cartella scrivibile separata e conserva l’intero progetto. In **Pythonista 3.4** esegui [main.py](../../mobile_app/main.py). In **Juno 5** apri la cartella del progetto, seleziona lo stesso script e usa **Run → Output → Browser**. Lascia lo script in esecuzione.
2. In **Setup → Observatories** scegli sito, balcone e posizione del treppiede. Premi **Use this position**. Controlla [l’apertura visibile](../BALCONY.md), il fuso orario e gli ostacoli lungo tutta la traiettoria. Seleziona **Vespera Passenger** e **Alt/Az**.
3. In **Evening date** scegli la data della sera, anche per riprese dopo mezzanotte. Per esempio, un blocco dalle 23:40 alle 01:10 termina il giorno seguente. Imposta crepuscolo, filtro, posa, gain e tempo di preparazione. Premi **View updated night** dopo ogni modifica.
4. Apri **Plan → Tonight**, scegli **Scheduling strategy** ed espandi **Vespera Passengers · Singularity V2.6 → Bozza in Singularity**. Se il pannello non appare, verifica la versione avviata e il telescopio selezionato.

### Come si calcolano i tempi

- **Min. visible (h)** filtra la visibilità totale; **Min. integrazione** richiede tempo residuo e un intervallo continuo sufficienti, esclusa la preparazione. In **Auto** il minimo è 90 minuti a Bortle 8–9, 60 altrove. Se inserisci **Moonless SQM**, prevale la misura: fino a 18,1 incluso valgono 90 minuti. Una soglia di visibilità più alta può aumentare Auto.
- Puoi fissare il minimo a 60, 90, 120, 150, 180 o 240 minuti. **Max oggetti / notte** va da 1 a 6. **Anticipo minimo per stasera · Passenger** lascia tempo prima del primo blocco: da 0 a 120 minuti, inizialmente 60, oltre alla preparazione. Non si aggiunge tra due oggetti.
- Solo **Best imaging window** con **Allow multi-night integration** può proporre una parte dell’integrazione residua rispettando il minimo. Questa scelta riguarda il calcolo: non crea una ripresa multi-notte.
- AstroScope limita i blocchi alla notte stimata di Singularity, con il Sole a circa −10°. Il sito del profilo può avere limiti diversi. Verifica gli orari locali dell’osservatorio in anteprima e nell’editor di Singularity, soprattutto dopo mezzanotte o al cambio dell’ora.

## 4. Scegli A, B o la variante C

È sufficiente creare la bozza che ti serve. Non devi eseguire le tre prove in sequenza.

### A · Generico

È la scelta iniziale. Il piano non è associato a uno strumento né a un filtro e non apre nuove riprese multi-notte. Il filtro usato in **Setup** resta parte del calcolo, non un vincolo imposto al telescopio.

### B · Legato al Passenger

Seleziona **B · Legato al Passenger**. Dopo l’accesso scegli **Passenger · nome Wi-Fi**, oppure **Inserisci nome Wi-Fi…**. Usa il nome esatto della rete del tuo telescopio, non la password, il nome del modello o un nome seguito dal filtro.

In **Collegamento da un piano funzionante** scegli un riferimento dello stesso strumento e filtro o **Codice standard**. Il riferimento fornisce solo l’associazione, non gli oggetti della vecchia bozza. **Broadband** corrisponde a nessun filtro aggiuntivo (`NONE`), **CLS** a `CLS` e **Dual band** a `DUAL`. L’ultima lettura dello strumento non è una misura in tempo reale.

Per una notte singola lascia disattivata la casella delle riprese multi-notte. In Singularity verifica **Advanced observation**, strumento e filtro. Un avviso di strumento non valido non significa che la bozza non sia arrivata: controlla la connessione al Passengers giusto e il filtro fisicamente installato prima di procedere.

### C · Legato con nuove riprese multi-notte

**C è il nome della prova, non un terzo pulsante.** Parti da B e seleziona **Crea nuove riprese multi-notte per tutti i campi**. Se hai già creato B per quel sito e quella sera, scegli un nome diverso, per esempio con suffisso **V2.6 C**. Il nome non abilita la funzione.

Ogni campo selezionato richiede uno slot libero per una nuova ripresa. Il profilo Passengers analizzato prevede 10 slot complessivi, non 10 sempre disponibili. Verifica quelli liberi in Singularity sullo strumento. Creare la bozza non li riserva e non riprende una cattura già archiviata. Per continuare una ripresa esistente usa la funzione multi-notte di Singularity con lo stesso strumento e filtro.

## 5. Seleziona i campi e crea la bozza

1. Usa una rete con Internet. In **Bozza in Singularity** inserisci le credenziali dello stesso account usato nell’app, solo nella schermata locale di AstroScope. **Accedi e leggi il profilo** le inoltra via HTTPS al servizio Vaonis indicato a video. È un servizio non pubblico e può cambiare. AstroScope non salva password o token su disco. La sessione locale dura 15 minuti; **Disconnetti** la chiude senza disconnettere Singularity.
2. Scegli **Osservatorio Singularity** e un nome riconoscibile. Per B o C verifica l’associazione. Con **Target manuali** disattivato usi soltanto il catalogo. **Seleziona campi compatibili** sostituisce la selezione; apri **Esclusi** per leggere i motivi. Puoi togliere altri campi senza cambiare la notte calcolata.
3. Premi **Anteprima Singularity**. Controlla distanza dal sito, data, ora di inizio della notte, intervalli, centri, posa e gain. L’anteprima non scrive sul profilo. Se disponibile, **Rimuovi solo gli incompatibili dalla selezione** conserva le altre scelte. Ripeti l’anteprima dopo una modifica.
4. Spunta la conferma del piano e, se richiesta, quella per i nuovi target manuali. Entro **5 minuti** premi **Crea bozza in Singularity** una sola volta. Se la conferma scade, rifai l’anteprima.
5. Attendi **Bozza generica presente sul server Vaonis** o **Bozza legata al Passenger presente sul server Vaonis**. Con Internet disponibile apri **Singularity → Plan My Night**, cerca il nome e verifica ogni blocco. **Per la sola importazione, termina qui.**

### Campi senza ID Vaonis

**Target manuali** è inizialmente attivo. Per ammassi, galassie e nebulose compatibili AstroScope cerca una voce corrispondente e mostra in anteprima quelle da creare. Un gruppo omogeneo che entra in una sola inquadratura costituisce un unico puntamento al centro del gruppo, non un mosaico CovalENS. Sono esclusi più pannelli, ritagli, rotazioni non supportate, centri incerti e intervalli già iniziati o fuori finestra.

Per le impostazioni manuali usa pose intere da 1 a 15 secondi e gain da 1 a 27 dB. Con gain predefinito il catalogo usa i parametri di Singularity. Per nuovi target manuali AstroScope specifica la posa scelta e 20 dB, oppure 15 dB con Dual. Verifica i valori, non solo il nome.

Le nuove voci, con prefisso **AS**, vengono create e rilette prima del piano. Se il trasferimento si interrompe possono restare nel profilo. Controllale prima di riprovare e non eliminare quelle usate da altri piani.

## 6. Se la bozza non compare

- **Esito incerto o bozza differente:** non ripetere l’invio. Usa **Rileggi ultimo invio** nella stessa sessione. Se è scaduta, accedi di nuovo e usa **Diagnosi libreria · sola lettura**. Il conteggio mostrato all’accesso non si aggiorna da solo.
- **Presente sul server, assente nell’app:** verifica account e Internet, passa a un’altra scheda di Singularity e rientra in **Plan My Night** dopo l’aggiornamento. Non esiste un tempo massimo verificato per iOS. **Plan finished** riguarda l’ultima esecuzione, non la sincronizzazione della libreria.
- **Due dispositivi discordanti:** conserva prima i dati visibili solo localmente. Con Singularity chiusa su entrambi, esegui una diagnosi e salva una copia. Riapri l’app online su un dispositivo alla volta, ripetendo la diagnosi nella stessa sessione AstroScope. L’impronta confronta ID e versioni, non l’intero contenuto. Una lettura fallita non equivale a zero piani.

Per isolare il collegamento, **Prova A/B con un solo oggetto → Seleziona il primo campo di catalogo** imposta A ed esclude manuali e multi-notte. Non invia nulla. Se vuoi eseguire la prova, crea prima A, poi B senza ricalcolare né cambiare campi o sito. Mantieni i nomi proposti **V2.6 A** e **V2.6 B**. La riga **Prova A/B** nella diagnosi confronta i contenuti sul server. Controlla separatamente la visibilità sull’iPhone. Non avviare i piani.

### Perché ci sono campi brevissimi o orari spostati?

Ricalcola in RC5 con **Min. integrazione** e controlla sera e fuso del sito. Confronta l’anteprima con l’editor. Lo scarto di 88 minuti osservato su M44 nella prima prova non è una correzione da applicare a tutti i piani.

## 7. Conserva una copia prima di intervenire

**Salva copia locale dei piani del server** conserva l’ultima lettura in `Exports/OrionBackups/`. Il JSON può contenere dati personali. Non include credenziali, immagini, schede dei target manuali o piani rimasti soltanto sul telefono. Non è un ripristino automatico.

**La rimozione è facoltativa e distruttiva.** Se vuoi solo controllare o fare un backup, fermati qui. Per alcune bozze datate V2.1/V2.2 la diagnosi può proporre **Correzione facoltativa**: con conferma separata salva l’originale e modifica filtro e versione. Non usarla sulle bozze già funzionanti.

1. Solo se vuoi davvero eliminare dei piani, chiudi Singularity sugli altri dispositivi e apri **Gestisci rimozione dal server**. Nessuna voce è preselezionata. Scegli le singole bozze. **Solo AstroScope** riconosce il prefisso del nome, non l’autore; **Tutti** comprende anche i piani nativi.
2. **Verifica selezione e salva backup** rilegge la libreria e crea una copia verificata di tutti i piani del server. Fin qui non cancella nulla. Controlla nomi e numero di piani rimanenti. **Annulla** torna alla diagnosi.
3. Solo per procedere, entro **3 minuti** digita la frase esatta mostrata e premi **Elimina le bozze selezionate**. La rimozione può propagarsi agli altri dispositivi. Le operazioni sono individuali: dopo un’interruzione ripeti la diagnosi, non l’eliminazione. Rimuovere una bozza non arresta un piano sul telescopio.

## 8. Attivazione sul campo e controllo in sola lettura

**Prima di attivare:** salva in Singularity le immagini della notte precedente che vuoi conservare. Verifica cielo, meteo, alimentazione, spazio libero per il movimento, stabilità e livellamento, filtro e orari ancora futuri. Assicurati di sapere come interrompere il piano in Singularity.

1. Accendi il Passengers all’aperto. Collega l’iPhone al suo Wi-Fi e consenti l’accesso alla rete locale. In Singularity verifica di controllare lo strumento corretto, libero e in standby. Apri la bozza e ricontrolla sito, obiettivi e intervalli.
2. **Start plan → Delete and start** trasferisce e attiva il piano. Può eliminare i risultati precedenti. L’inizializzazione è automatica; l’attesa dell’orario previsto è già uno stato programmato. Non ripetere il comando e non contare sulla disconnessione per fermarlo.
3. In AstroScope, nella stessa rete, apri **Plan → Tonight → Vespera Passengers**. Verifica l’IPv4 proposta, normalmente `10.0.0.1`. **Stato Passenger** legge piano corrente e precedente in UTC, senza selezionare blocchi. Lo storico non conferma il nuovo invio.
4. Seleziona gli stessi blocchi e usa **Review plan → Confronta**. Gli orari sono ora quelli del sito. Il confronto verifica intervalli e ID di catalogo del piano corrente, non versione, inquadratura o parametri della fotocamera. Per i manuali può essere parziale. Il margine di prova di 60 minuti sui due orologi non è un vincolo del firmware.

Se lo stato manca, è incoerente o serve una modifica, torna in Singularity. Per interrompere usa il comando di arresto del piano e verificane l’esito prima di riprogrammare. Alla fine controlla i risultati di ogni oggetto e salva le immagini prima di attivare un’altra notte.

## 9. FAQ · Se la bozza non arriva

### AstroScope la rilegge, ma Singularity non la mostra. La reinvio?

No. **Rileggi ultimo invio** verifica il server, non l’iPhone. Se la sessione è scaduta, accedi e usa **Diagnosi libreria · sola lettura**. Controlla account e Internet, cambia scheda in Singularity e torna in **Plan My Night**. Non usare **Start plan** per forzare la sincronizzazione.

### Su due dispositivi vedo piani diversi. Quale elenco vale?

Nella prova, due letture identiche del server non garantivano che l’app fosse aggiornata. Conserva i dati solo locali, chiudi Singularity su entrambi e salva una copia dei piani del server. Riapri l’app online su un dispositivo alla volta e ripeti la diagnosi (sezione 6).

### Devo svuotare il profilo?

No. Dopo la pulizia sono apparse A, B e C, ma la causa non è stata isolata. La copia del server non include i piani solo locali. Prima di rimuovere singole bozze, salva i dati e controlla la selezione (sezione 7). La cancellazione può propagarsi.

### «Invalid instrument»: devo aggiungere «/ No filter» al nome?

No. Collega Singularity al Vespera giusto, controlla il filtro montato e usa il nome Wi-Fi esatto, senza suffisso. **No filter** è l’etichetta; **NONE** è il codice standard. Se disponibile, scegli un piano funzionante dello stesso strumento e filtro come riferimento.

### Non vedo C. Come abilito la multi-notte?

Scegli **B** e spunta **Crea nuove riprese multi-notte per tutti i campi**. Serve uno slot libero per campo. **Allow multi-night integration** da solo cambia il calcolo, non crea le riprese.

### «Plan finished» significa che sono state scattate foto?

Non necessariamente. Nella prova M45, dopo **Start plan** è apparso **Standby**. Dopo l’arresto l’app mostrava **Plan finished**, ma il telescopio riportava zero tentativi. Controlla i risultati per oggetto: lo storico non conferma l’invio di una nuova bozza.
