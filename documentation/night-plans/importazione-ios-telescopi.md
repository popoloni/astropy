# Da AstroScope al telescopio con iPhone o iPad

> **Versione 1.5.0 beta 1:** [comandi implementati, limiti e collaudo](README.md). Le sezioni sotto descrivono la base 1.4.2 e il progetto originale. Per la beta prevalgono le istruzioni aggiornate; il collaudo sui dispositivi fisici è ancora da effettuare.

**Guida da campo · DWARF Mini e Vespera Passengers · 23 dicembre 2026**

[Preparazione](#preparazione) · [DWARF Mini](#mini) · [Vespera Passengers](#passengers) · [Futuro invio senza app ufficiale](#diretto) · [Piano tecnico](./piani-notturni.md#piano-ios)

**Con AstroScope 1.4.2 non si apre un JSON nel telescopio.** Oggi puoi preparare la notte in Pythonista o Juno, trascriverla nell’editor del produttore e da lì trasferire il piano nativo allo strumento. Non risulta documentato un comando iOS per importare in queste due app il file di un pianificatore esterno. **Salva** crea una bozza; **Sync** o **Start plan** possono mettere realmente in funzione la montatura.

| Strumento | Dove preparare la bozza | Azione che la trasferisce | Riscontro prima di lasciare il telefono |
|---|---|---|---|
| DWARF Mini | DWARFLAB → Schedule Shooting | **Sync** | Sincronizzazione completata, piano in attesa e presente in **This Device** sul Mini giusto |
| Vespera Passengers | Singularity → Plan My Night | **Start plan** | Stato del piano attivo sullo strumento: attesa con partenza prevista, inizializzazione o osservazione coerente |

Le procedure si basano sui manuali ufficiali e sul [codice Android esaminato](./piani-notturni.md#verifica-app). Le diciture in inglese servono a riconoscere i controlli; possono variare su iOS e tra versioni. Non è stato eseguito un trasferimento fisico. Per la prima prova scegli un solo oggetto di cielo profondo, campo singolo, Alt/Az, avvio futuro e un intervallo comodo, per esempio 30 minuti se il balcone lo permette. Rimani presente per verificare partenza e arresto.

<a id="preparazione"></a>

## 1. Preparare la notte in AstroScope — disponibile ora

1. **Apri l’intero progetto** già scaricato in una cartella scrivibile. In **Pythonista 3.4** apri [mobile_app/main.py](../../mobile_app/main.py) e tocca Run. In **Juno 5** apri la cartella contenente [config.json](../../config.json), scegli lo stesso script come destinazione, esegui e vai in **Output → Browser**. Non aprire direttamente la pagina HTML. [Istruzioni del progetto](../../documentation/mobile-app/SETUP_GUIDE.md#L7).
2. In **Setup** scegli sito, balcone, posizione effettiva del treppiede, modello e montatura. Imposta la data della **sera di inizio**, anche se il primo oggetto è dopo la mezzanotte. Controlla il fuso del luogo e l’ora del telefono. Usa **Balcony → Opening** per verificare il campo libero da quella posizione.
3. Scegli il filtro reale. In **Plan → Imaging** imposta posa e tempo di preparazione, poi **Save and recalculate**. In **Plan → Tonight** scegli **una** strategia. Per ciascun blocco controlla **Sky** e **Charts**, in particolare inizio e fine. I tempi di preparazione sono già riservati dal planner: non sottrarli di nuovo. Il firmware potrebbe spendere parte del blocco per prepararsi, quindi la durata prenotata non garantisce altrettanti minuti di integrazione.
4. Usa **Report → Copy report**, incolla il testo in una nota locale e tieni solo la strategia scelta. Verifica gli orari sulla pagina **Tonight**: [il comando copia il rapporto completo](../../mobile_app/planner.js#L707), non un ordine pronto per l’invio. Se il rapporto non mostra un dato, completa la nota dalla schermata dell’oggetto e da **Setup**. Conserva la nota prima di cambiare app o Wi-Fi: iOS può sospendere l’interprete. **Setup → Observatories → Export** trasferisce una località, non il piano.
5. Prepara una riga per blocco: **data e ora locale di inizio e fine, nome/ID, centro ed epoca, posa, gain, filtro, campo, eventuale ritaglio**. Segna il giorno successivo esplicitamente. Se il selettore dell’app accetta solo minuti interi, sposta l’inizio in avanti e la fine indietro al minuto disponibile e ricontrolla la durata. Se il blocco non entra, ripianifica. Non allargarlo verso un ostacolo.
6. Sul posto controlla base stabile, alimentazione, spazio per le immagini, meteo, campo e percorso meccanico libero per apertura, puntamento, calibrazione e chiusura. La maschera del balcone descrive la visibilità, non le collisioni. Se prepari due strumenti, usa due piani distinti. Se hanno hotspot separati, completa la verifica sul primo prima di cambiare rete.

### Esempio verificabile, non una previsione di visibilità

Una riga di prova con il centro M42 del [catalogo incluso](../../catalogs/objects.json#L2879). Gli orari sono scelti solo per illustrare il passaggio di data; non trasferirli senza un nuovo calcolo per il tuo balcone.

| Campo | Valore da leggere o trascrivere |
|---|---|
| Sera e fuso | 10 gennaio 2027, Europe/Rome, CET (UTC+1) |
| Intervallo locale | **10/01 23:50 → 11/01 00:20**, durata 30 minuti, non 00:20 dello stesso giorno |
| Intervallo UTC di controllo | 10/01 22:50Z → 10/01 23:20Z |
| Oggetto | M42 / NGC 1976. Centro di esempio: AR 83,725° = 05 h 34 min 54 s; Dec −05° 30′ 00″ |
| Se stai usando il Mini | Posa 10 s, gain manuale 60, filtro Astro. Non digitare l’indice interno 150 come secondi. |
| Se stai usando il Passengers | Posa 10 s e gain manuale 20 dB se impostabili, altrimenti dichiarare e valutare la differenza. Non digitare 10.000.000 o 200 nei cursori utente. |

**Controllo per lo sviluppo:** corrisponde a secondi Unix `1799621400 → 1799623200` sul Mini e millisecondi `1799621400000 → 1799623200000` sul Passengers. AR numerica nel task Mini ≈5,5816667 ore; nel corpo Vaonis 83,725 gradi. Negli editor usare le unità mostrate a schermo. Un nome di catalogo non garantisce che il centro coincida con un ritaglio o un mosaico.

<a id="mini"></a>

## 2. DWARF Mini — trasferimento con DWARFLAB

Riferimento: [manuale ufficiale DWARF Mini, §§1.1.6–1.1.7 e 3.6.1–3.6.7](https://help.dwarflab.com/docs/DWARF-mini-Smart-Telescope-User-Manual?locale=en). Non applicare al Mini i parametri del DWARF 2, 3 o Draco.

### A. Creare la bozza

1. Apri **DWARFLAB**. Se è il primo utilizzo, completa la configurazione e scarica il catalogo Atlas mentre hai Internet. Da **Home → Connect** scegli il tuo **DWARF Mini**. Puoi usare la rete diretta del Mini oppure una LAN già configurata in modalità STA. Controlla nome, modello e ruolo di controllo. La connessione è necessaria per sincronizzare, non per ogni passaggio di preparazione.
2. In **Home → Schedule Shooting** crea un nuovo piano. Assegna un nome riconoscibile, per esempio *Balcone-Mini-20270110-A*. Scegli il Mini se richiesto, il luogo in cui si troverà lo strumento e la data della sera. Controlla tramonto e alba proposti, poi **Save**. Se pianifichi da un altro luogo non accettare automaticamente la posizione del telefono.
3. Apri il piano. Tocca **+** in basso a destra o una fascia libera. Usa **Add Recommended Target** per cercare l’oggetto, oppure **Input Coordinates** per il centro manuale. Nel secondo caso controlla AR in ore/minuti/secondi e declinazione con il segno anche tra −1° e 0°. Non immettere l’AR in gradi in una casella che accetta ore. [Riferimento dell’editor](../../../dwarflab/sources/com/convergence/dwarflab/ui/fragment/schedule/ScheduleDetailDialog.java#L2885).
4. Sulla curva dell’altezza imposta entrambi gli estremi del blocco. Ogni attività richiede **almeno 10 minuti**. I target possono essere contigui per DWARFLAB, ma mantieni i vuoti lasciati da AstroScope. Un tratto sopra l’orizzonte non garantisce che il balcone sia libero.
5. Imposta **Shutter**, **Gain** e filtro; ricontrolla eventuali valori suggeriti in automatico. Se un valore non è selezionabile, torna al planner e rivaluta il piano con un valore ammesso. In Alt/Az mantieni il limite AstroScope di 15 s. **Non inserire il numero di frame:** lo strumento ne acquisisce quanti riesce nel tempo disponibile. Salva il target e ripeti in ordine cronologico.
6. In **Scheduled Capture Options** lascia **Lock Focus** e **Skip Calibration** disattivati nella prima prova. Sono impostazioni globali. Usale solo se hai già eseguito la preparazione corrispondente e non hai spostato lo strumento. Per un mosaico, prepara separatamente l’allineamento EQ e usa **Atlas → inquadratura → Add to Schedule**; ricontrolla le ore nella scheda. Non imporre una rotazione libera sul Mini.

### B. Sincronizzare e provare che il piano è sul Mini

1. Per una partenza ordinaria sincronizza **nelle 12 ore precedenti**, con margine prima dell’inizio. Se è troppo presto segui l’ora mostrata dall’app. Il manuale (§3.6.5) descrive anche un recupero tardivo: i target scaduti vengono saltati e quello corrente può partire **subito**, oppure fallire se resta troppo poco tempo. Non provarlo come semplice verifica di collegamento.
2. Collega il Mini corretto, controlla che non stia acquisendo e apri il piano **Pending Sync**. Rivedi nome, data, luogo, primo e ultimo orario, numero di target e alimentazione. Tocca **Sync** una volta. Se compare un conflitto, non scegliere la sostituzione per tentativi: torna all’elenco e risolvi la sovrapposizione.
3. Attendi **Sync Complete → OK**. Verifica lo stato **To Be Commenced** e il comando **Edit Schedule**. Da **This Device**, visibile con il telescopio collegato, riapri la voce e confronta nome, data, orari e parametri. Una copia presente solo nell’elenco generale e ancora **Pending Sync** non è programmata.
4. Solo ora puoi scollegare il telefono. Lascia il Mini fermo e alimentato. **Sleep Mode non è lo spegnimento.** Controlla anche **Me → My Device → Auto Power Off**. Se serve risvegliarlo, premi brevemente una sola volta. Una pressione lunga lo spegne e può cancellare la programmazione: riaccendi, controlla le sincronizzazioni residue, annulla quella non più valida se presente e sincronizza nuovamente.
5. Prima dell’avvio, **Edit Schedule → Continue Editing** libera la sincronizzazione: modifica, salva e ripeti **Sync** e la rilettura. Per ritirare il piano in attesa usa **Unsync**, conferma e verifica lo stato; non confonderlo con **Delete**. [Il menu cambia con lo stato](../../../dwarflab/sources/defpackage/zub.java#L86): durante l’acquisizione non fare affidamento su Unsync come arresto d’emergenza. Individua prima della prova il controllo di arresto dell’attività corrente nella versione installata.
6. Alla riconnessione esamina il risultato **di ciascun target**, non solo lo stato complessivo. Verifica immagini e pose effettive prima di aggiornare **Plan → Logbook**. Un successo può includere una [riduzione della posa per problemi di guida](../../../dwarflab/sources/com/convergence/dwarflab/data/bean/schedule/ScheduleTaskIssuePolicy.java#L38).

<a id="passengers"></a>

## 3. Vespera Passengers — trasferimento con Singularity

Riferimenti: [tutorial Plan My Night](https://support.vaonis.com/portal/en/kb/articles/plan-my-night-tutorial-24-3-2023), [guida Vaonis all’esecuzione](https://vaonis.com/blogs/travel-journal/a-comprehensive-guide-to-using-plan-my-night) e [Sky Map e opzioni avanzate](https://support.vaonis.com/portal/en/kb/articles/singularity-sky-map). Il flusso ordinario passa da Singularity: [FTP serve a recuperare immagini](https://support.vaonis.com/portal/en/kb/articles/will-we-be-able-to-connect-vespera-to-a-computer), non a caricare piani.

### A. Creare la bozza

1. Completa l’accesso e configura l’osservatorio in Singularity prima di andare sul campo. Verifica luogo, data e zona di cielo visibile. Settore in azimut e limiti in altezza dell’app non sostituiscono le ostruzioni dettagliate del balcone. Il piano semplice si può preparare senza strumento connesso.
2. Preferisci il catalogo quando il centro coincide. Se serve un oggetto manuale, crealo **prima** in **Catalog → Manual → Add a manual target by entering coordinates**. Inserisci nome, tipo, puntamento e coordinate **J2000**, poi **Save**. Nel pianificatore scegli il filtro dei target manuali. [Creazione](https://support.vaonis.com/portal/en/kb/articles/how-to-create-a-manual-target-in-singularity) · [Uso nel piano](https://support.vaonis.com/portal/en/kb/articles/how-to-use-plan-my-night-with-manual-targets). Non cancellare l’oggetto dopo averlo referenziato.
3. Per mosaici o riprese multi-notte, **prima di creare il piano** connettiti allo specifico Passengers e monta il filtro previsto. In **Plan My Night → + Create a plan** scegli osservatorio, data e nome. Attiva **Advanced observations** se necessario: il piano avanzato è legato allo strumento e alla configurazione del filtro. Per la prima prova semplice lascia disattivate le opzioni avanzate non necessarie.
4. Cerca il primo oggetto e tocca il nome o la barra blu. Regola inizio **e** fine, senza accettare automaticamente l’intera visibilità proposta. Usa **Add** e ripeti. Se una parte della fascia è disabilitata, usa solo l’intersezione con la finestra libera di AstroScope. L’editor Android osservato applica circa −10° di altezza del Sole e una selezione minima di 5 minuti: non sono limiti firmware accertati. Non usare l’estensione grafica del crepuscolo come tempo prenotabile.
5. Nelle versioni compatibili apri le impostazioni del target nel piano. La [guida Sky Map](https://support.vaonis.com/portal/en/kb/articles/singularity-sky-map) distingue **Expert Mode**, richiesto per posa e gain, dalle opzioni di inquadratura/mosaico. Non premere **Observe** sulla mappa per programmare il futuro: quel comando avvia un’osservazione immediata. Verifica visivamente il centro e i bordi sul Passengers, non sul Vespera II.
6. Per una [nuova ripresa multi-notte](https://support.vaonis.com/portal/en/kb/articles/multi-night-starting-a-new-multi-night-observation-from-plan-my-night) usa la matita, scegli campo singolo o Live Mosaic e attiva **Multi-Night Observation**. Per [riprendere una cattura esistente](https://support.vaonis.com/portal/en/kb/articles/multi-nights) seleziona la voce contrassegnata da ∞ sullo stesso strumento con filtro compatibile. Il residuo di AstroScope non crea quella voce.
7. Premi **Save** e riapri il piano dall’elenco. Controlla data, oggetti, durata, filtro e eventuali avvisi. **Plan saved** significa solo che la bozza è stata salvata.

### B. Attivare e verificare sul Passengers

1. Prima di attivare un nuovo programma salva le immagini ancora necessarie del precedente: i risultati possono essere eliminati. Verifica alimentazione per l’intera sessione: Vaonis indica per il Passengers circa [4 ore a 20 °C, 2,5 con riscaldamento anticondensa](https://support.vaonis.com/portal/en/kb/articles/what-is-vespera-s-autonomy-time) nelle condizioni di riferimento. Per una notte più lunga prevedi alimentazione esterna adeguata.
2. Accendi lo strumento e collega l’iPhone/iPad alla [rete Wi-Fi emessa da Vespera](https://support.vaonis.com/portal/en/kb/articles/is-it-necessary-to-be-connected-to-the-internet-to-use-vespera). È normale che non fornisca Internet. In Singularity verifica l’identità dello strumento e il [ruolo di amministratore](https://support.vaonis.com/portal/en/kb/articles/can-several-people-connect-to-the-same-vespera-passengers). Lascia il telescopio disponibile, senza un’altra acquisizione. Per il programma pianificato l’inizializzazione può avvenire automaticamente prima della partenza.
3. Apri **Plan My Night → il tuo piano → Start plan**. Controlla ogni avviso, in particolare la cancellazione dei risultati precedenti. Conferma solo quando sei pronto all’esecuzione. Se il comando è disabilitato, verifica strumento, controllo, filtro, osservatorio, data, target manuali e disponibilità di slot multi-notte. [Messaggi del client](../../../vaonis/resources/res/values/strings.xml#L1040).
4. Verifica il programma attivo **sullo strumento**: nome giusto, ora prevista e stato del piano **Standby** oppure inizializzazione/avanzamento. La sola condizione di standby del telescopio prima dell’invio non è una conferma. Se appare **Running other version**, non considerare trasferita l’ultima modifica. [Stati del piano](../../../vaonis/resources/res/values/strings.xml#L3307).
5. Dopo l’attivazione confermata, il programma è eseguito dallo strumento e il monitoraggio è facoltativo, come descritto nel [tutorial integrato](../../../vaonis/resources/res/values/strings.xml#L3272). Non spegnere lo strumento. Per cambiare un piano già attivo, **Stop the plan**, conferma, verifica la cessazione, modifica, salva e avvia di nuovo. Una modifica alla bozza non aggiorna il programma in corso.
6. Alla fine riconnettiti, apri **Plan My Night → Plan finished**, controlla tentativi, errori e immagini dei singoli oggetti. Salva le immagini desiderate **prima del programma successivo**. Riporta in AstroScope solo l’integrazione effettivamente accettata.

<a id="diretto"></a>

## 4. Come dovrà funzionare l’invio diretto da iOS — non disponibile in 1.4.2

Questa è la procedura di accettazione per lo sviluppo, **non una serie di pulsanti già presenti**. [Architettura, controlli e protocollo](./piani-notturni.md#piano-ios).

1. In **Plan → Tonight**, scegli la strategia e tocca **Verifica piano**. Correggi incompatibilità o rigenera la notte. Per l’invio immediato non serve passare da File. Per preparare la notte in anticipo scegli **Salva piano**: il progetto conterrà una copia locale, per esempio `Exports/2027-01-10_mini_A.json`. Alla riapertura dello stesso progetto scegli **Riapri piano** e verifica di nuovo sito e assetto. Il file è per AstroScope, non per l’app del produttore. Nessuna di queste operazioni tocca il telescopio.
2. Collegati alla rete locale dell’esemplare. Torna in Pythonista o Juno, autorizza l’accesso alla rete locale dell’host se richiesto e mantienilo in primo piano. Se iOS ha fermato lo script, riavvialo e riapri la bozza. Non è prevista una connessione notturna persistente.
3. Seleziona il dispositivo configurato per quella rete, non solo il nome del modello. Per un primo collaudo usa l’indirizzo locale noto dello strumento; può cambiare passando dall’hotspot alla rete domestica. **Verifica strumento** deve mostrare identità, firmware, ruolo, stato, orologio se disponibile e possibili conflitti. Confronta strumento e sito; rivedi qualsiasi variazione di orari, posa, filtro o inquadratura. Se rete o ruolo non sono disponibili, torna alla procedura assistita del modello.
4. **Mini:** dopo collaudo del relativo adattatore, scegli **Programma sul Mini** e conferma una volta. Il telefono converte e invia l’intero programma, non una sequenza di puntamenti. La ricevuta deve indicare l’ID restituito e il confronto con la rilettura di orari, target e impostazioni. Solo **Verificato sul dispositivo** conclude il trasferimento. L’eventuale abbinamento iniziale richiesto dal firmware è una verifica separata.
5. **Passengers:** finché manca una sessione di comando autorizzata per un client indipendente, il percorso si ferma alla **scheda per Singularity**. Non copiare il JSON via FTP. Se il supporto diretto diventerà possibile, la conferma dovrà indicare l’attivazione dell’intero piano e la verifica della stessa versione tra le operazioni attuali, non il solo salvataggio.
6. **Se cade la rete dopo la conferma**, considera l’esito incerto. Non creare un duplicato e non inviare di nuovo. Ricollega lo stesso strumento, verifica l’elenco Mini o il programma attivo Vaonis e confronta la ricevuta. Se non riesci a stabilire cosa sia stato programmato, non lasciare l’apparato incustodito. La chiusura dell’app non annulla un piano già accettato.

**Criterio della prima prova senza app ufficiale:** una volta confermato il trasferimento, scollega l’host iOS, osserva l’avvio e la conclusione restando presente, poi riconnettiti e confronta i risultati. Se per procedere serve un processo sul telefono, la prova di autonomia non è superata.
