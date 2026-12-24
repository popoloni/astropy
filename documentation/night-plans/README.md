# AstroScope 1.5.0 beta 1 · RC5

| Telescope | English · PDF | Italiano · PDF |
|---|---|---|
| DWARFLAB · DWARF Mini | [Mini field guide](../guide/DWARF_Mini_EN.pdf) | [Manuale Mini](../guide/DWARF_Mini_IT.pdf) |
| Vaonis · Vespera Passengers | [Passengers field guide](../guide/Vespera_Passengers_EN.pdf) | [Manuale Passengers](../guide/Vespera_Passengers_IT.pdf) |

**Mini Sync RC4 e Passenger V2.6 sono integrati.** La creazione delle tre varianti nel profilo Singularity è stata confermata su iPhone. Leggi la [procedura Vaonis](#orion) o la procedura Mini qui sotto. Il Mini viene programmato direttamente; per il Passenger si salva una bozza nel profilo e si attiva separatamente in Singularity.

**Schemi e FAQ.** Nei manuali trovi il percorso del piano a pagina 2 e le risposte ai problemi più comuni a pagina 10.

- [AstroScope → DWARF Mini ↔ DWARFLAB](../guide/DWARF_Mini_IT.svg) · [FAQ Mini](../guide/DWARF_Mini_IT.pdf#page=10). Invia al massimo 12 ore prima del primo campo. Se modifichi un piano in attesa con **Edit Schedule → Continue Editing**, la sincronizzazione precedente viene annullata. Dopo aver salvato, ripeti **Sync** in DWARFLAB e verifica **Piani sul Mini**.
- [AstroScope → profilo remoto Vaonis → Singularity → Vespera](../guide/Vespera_Passengers_IT.svg) · [FAQ Vaonis](../guide/Vespera_Passengers_IT.pdf#page=10). Per la sola importazione fermati in **Plan My Night** dopo la sincronizzazione via Internet. L’invio al telescopio avviene separatamente con **Start plan**.

## Preparare la notte

1. Chiudi la sessione precedente. Avvia il comando rapido **AstroScope Beta** con Internet disponibile oppure estrai lo ZIP beta in una cartella scrivibile separata. In Pythonista 3.4 avvia [mobile_app/main.py](../../mobile_app/main.py). In Juno 5 apri l’intera cartella e usa lo stesso script con **Run → Output → Browser**. Il vecchio script RC4 separato non serve più.
2. In **Setup** seleziona osservatorio, posizione, DWARF Mini e Alt/Az. Scegli la data della sera, anche se il primo scatto cade dopo mezzanotte. Controlla fuso, apertura del balcone, crepuscolo e tempo di preparazione. Per l’invio scegli campi singoli, posa supportata e gain manuale.
3. **Min. visible (h)** filtra la visibilità totale. **Min. integrazione** richiede un blocco continuo di ripresa e un residuo almeno pari alla soglia. La preparazione è separata. In **Auto** il minimo è 90 minuti a Bortle 8–9, 60 altrove. Se hai inserito una misura SQM senza Luna, prevale quella. Fino a 18,1 incluso valgono 90 minuti. Una soglia di visibilità più alta alza anche il minimo automatico. Puoi scegliere un minimo fisso fra 60, 90, 120, 150, 180 e 240 minuti mantenendo il filtro di visibilità.
4. **Max oggetti / notte** accetta da 1 a 6, con 6 come valore iniziale. Premi **View updated night**. Tutte le strategie rispettano il limite. Solo **Best imaging window** con **Allow multi-night integration** attivo accetta un’integrazione parziale che raggiunga il minimo. I mosaici e i campi con ritaglio restano esclusi dal piano automatico per il Mini Alt/Az.

## Leggere la coda e aggiungere più oggetti

1. Apri **Plan → Tonight → Mini Sync · RC4**. Collegati al Wi-Fi del Mini o alla stessa rete locale. Verifica l’IPv4 e consenti all’app di accedere alla rete locale.
2. **Piani sul Mini** legge la coda senza modificarla. Se hai già programmato il telescopio, scegli **Ricalcola dopo l’ultimo piano** quando disponibile. Il calcolo riserva anche la preparazione, considera gli oggetti già prenotati nel limite e preseleziona tutti i nuovi campi. Con **Tutta la notte** torni alla proposta iniziale. Nessun piano viene cancellato.
3. Seleziona i campi desiderati. **Review plan** mostra data e ora locali di ogni blocco arrotondato a minuti interi entro la finestra utile. Per una notte del 24 dicembre la mezzanotte deve riportare il 25 dicembre. Controlla anche filtro, posa e gain. **Copy sheet** copia il riepilogo.
4. Per conservare una bozza usa **Save draft**. **Open saved → Read draft** rilegge il JSON locale in `Exports/`. La selezione si può ripristinare se il calcolo corrisponde. Le bozze non trasmettono comandi. Per usare le app ufficiali vedi la [guida operativa](importazione-ios-telescopi.md).

## Inviare e verificare

1. Premi **Check device** nelle 12 ore precedenti il primo blocco. Il controllo verifica la coda, i conflitti e il riferimento nativo. Serve un piano sincronizzato riconoscibile in DWARFLAB. Il campo hardware può essere assente. Se mancano dati o la coda è cambiata, rileggi i piani e ricalcola. Il controllo lascia intatti i piani presenti.
2. Controlla fisicamente strumento, orologio, luogo, alimentazione e spazio di movimento. Verifica data e orari. Se corrispondono, spunta il consenso e premi **Invia al Mini** una volta entro tre minuti. L’invio comprende le coordinate del sito. Lascia aperta la schermata. Scaduto il tempo, ripeti il controllo.
3. **VERIFICATO SUL MINI** indica che AstroScope ha riletto i dati programmati. In DWARFLAB apri **Programma** senza modificare il piano e controlla la data alla riga delle 00:00. Verifica poi l’avvio e le immagini acquisite. Se l’esito è incerto usa **Verifica ultimo invio** sulla stessa installazione. La verifica legge la ricevuta locale e il dispositivo. Evita un secondo invio.

## Vespera Passenger

<a id="orion"></a>

### Passenger V2.6 · piano generico o legato al Passenger

In **Plan → Tonight → Vespera Passengers → Bozza in Singularity** scegli il tipo di piano prima o dopo l’accesso. **A · Generico** è la scelta iniziale. Non invia strumento, filtro o riferimenti a catture esistenti e non richiede una connessione al Passenger. **B · Legato al Passenger** abilita Advanced observation, il nome Wi-Fi e il filtro. Entrambi salvano una bozza nel profilo, non sul telescopio. Cambiare modalità annulla la conferma in sospeso e non modifica una bozza già creata.

#### Prova A/B del collegamento

1. Con Internet disponibile e senza avviare il telescopio, scegli l’osservatorio e fai una **Diagnosi libreria** iniziale. Per la prova apri **Prova A/B con un solo oggetto → Seleziona il primo campo di catalogo**. Viene scelto un solo campo compatibile, senza target manuali né riprese multi-notte. Non viene inviata alcuna richiesta di creazione.
2. Lascia il nome proposto con suffisso **V2.6 A**. Controlla l’anteprima, conferma e crea la bozza. Verifica che il server la restituisca come generica.
3. Nello stesso calcolo seleziona **B · Legato al Passenger**. Il nome predefinito termina ora con **V2.6 B**. Controlla strumento e filtro. Non modificare la selezione, la data o l’osservatorio e non abilitare la multi-notte. Ripeti anteprima e conferma.
4. Premi **Diagnosi libreria · sola lettura**: cerca la riga **Prova A/B**. Con i nomi predefiniti la diagnosi controlla che i due piani abbiano davvero contenuti equivalenti salvo nome, identificativi e collegamento. Se differiscono, il confronto non isola il collegamento.
5. Con lo stesso account apri Plan My Night in Singularity e confronta le due voci, su un dispositivo alla volta. Se sul server ci sono entrambe ma sul telefono compare solo A, il problema interessa la ricezione o la visualizzazione di B: non significa che B sia solo locale. Se mancano entrambe, controlla prima la sincronizzazione e gli avvisi della diagnosi. **Non premere Start plan** per questa prova.

#### Diagnosi della libreria

**Se i due dispositivi mostrano piani diversi**, non creare duplicati, cancellare altre bozze o reinstallare l’app. Prima di riconnetterli conserva schermate e dati dei piani che compaiono solo su uno dei due. L’apertura di Singularity online potrebbe sincronizzare modifiche o cancellazioni in sospeso. AstroScope non legge i database privati dei dispositivi.

#### Confronto fra due dispositivi senza scritture da AstroScope

1. Lascia Singularity chiusa su entrambi i dispositivi. Con Internet disponibile entra in **Plan → Tonight → Vespera Passengers → Bozza in Singularity → Accedi e leggi il profilo → Diagnosi libreria · sola lettura**. Premi **Salva copia locale dei piani del server** se vuoi conservare lo stato iniziale. Il JSON contiene solo i piani di questa lettura, non credenziali, immagini, schede dei target manuali o dati rimasti solo sul telefono. Non è un ripristino automatico e può contenere dati personali.
2. Nella stessa sessione di AstroScope apri Singularity online solo su A. Passa da Space Center a Catalog e Plan My Night; lascia all’app il tempo di aggiornarsi e rientra nella scheda. [Vaonis descrive questo passaggio per la galleria](https://support.vaonis.com/portal/en/kb/articles/how-do-i-synchronize-the-images-in-my-gallery), non garantisce un refresh dei piani. Ripeti **Diagnosi libreria** e annota il risultato.
3. Chiudi Singularity su A, ripeti su B e fai una terza diagnosi. Non usare **Correzione** durante questa prova.

Il confronto usa gli ID completi e le versioni, non l’ordine o il titolo. L’impronta riassume le coppie ID/versione, non identifica l’account e non verifica ogni singolo campo. A parità di impronta con elenchi diversi in Singularity, indagare copia locale, sincronizzazione o lettura dei dati. Variazioni sul server non dicono da sole chi le abbia causate. Una richiesta fallita non equivale a una libreria vuota. La lettura precedente resta in memoria durante la sessione; disconnessione o riavvio azzerano il confronto.

#### Controlli dopo la prova

1. In AstroScope apri **Plan → Tonight → Vespera Passengers → Bozza in Singularity → Accedi e leggi il profilo → Diagnosi libreria · sola lettura**. Non serve selezionare oggetti o premere Crea. Il primo conteggio risale al login; la diagnosi fa una nuova lettura datata, compresi i piani AstroScope.
2. Confronta i nomi con l’app. Se un piano recente creato su iPhone non è neppure sul server, verifica rete e account prima di correggere dati. Se la bozza è visibile sul telefono, non occorre modificarla.
3. Solo se una bozza AstroScope V2.1 o V2.2 resta invisibile e ha un filtro anomalo, puoi aprire **Correzione facoltativa**. Verifica nome e conversione proposta. Con la tua conferma, il programma controlla che la bozza sia immutata, salva il piano originale in `Exports/OrionBackups/` e chiede al server di modificare solo filtro e versione. Non invia un nuovo piano né avvia il Passenger. Il backup può contenere dati personali: non condividerlo.
4. Ripeti **Diagnosi libreria** dopo ogni intervento. In caso di esito incerto, non ripetere la scrittura né cancellare le bozze. Verifica prima che i dati corrispondano. Una correzione riuscita sul server non garantisce la visualizzazione in Singularity.

#### Pulizia selettiva del profilo · V2.6

La diagnosi resta in sola lettura. **La rimozione è separata e può propagarsi agli altri dispositivi.** Non risolve necessariamente un problema di sincronizzazione. Prima conserva i dati delle bozze visibili solo localmente, chiudi Singularity sugli altri dispositivi e verifica che nel profilo non ci siano piani da conservare. Non avviare il telescopio.

1. Dopo **Diagnosi libreria** apri **Gestisci rimozione dal server**. Nessuna riga è selezionata inizialmente. Se il problema riguarda le prove precedenti, preferisci selezionare solo quelle righe. **Solo AstroScope** seleziona per prefisso del nome, non per autore verificato; **Tutti** include anche i piani nativi. Controlla ogni voce.
2. **Verifica selezione e salva backup** rilegge l’elenco, confronta le bozze e salva tutti i piani del server in `Exports/OrionBackups/`. Il backup viene verificato e può contenere dati personali. Non include credenziali, immagini, dati del telescopio, schede dei target manuali o piani rimasti solo nell’app. Non garantisce un ripristino automatico. Fin qui nessuna cancellazione.
3. Rivedi i nomi e quanti piani resteranno. Solo se vuoi procedere, digita la frase di conferma mostrata entro tre minuti e premi **Elimina le bozze selezionate**. Con **Annulla** si torna alla diagnosi. Non sono previste cancellazioni del profilo, degli osservatori, dei target manuali o delle immagini.
4. Le operazioni sono individuali, non atomiche. Un’interruzione può lasciare la pulizia parziale. Ripeti **Diagnosi libreria** per controllare i nomi effettivamente rimasti; non ripetere l’operazione alla cieca. Riapri Singularity su un solo dispositivo alla volta, verificando se ricompare un vecchio piano o sparisce un altro.

### Creare una bozza nel profilo Singularity

**Passenger V2.6 è incluso nella beta RC5.** Non serve accendere il telescopio per questa prova. Il calcolo è offline; il trasferimento della bozza usa Internet, non il Wi-Fi del Passenger. L’integrazione usa il servizio non pubblico osservato nel client Android. Il servizio potrebbe cambiare: una risposta positiva del server non basta a dimostrare la comparsa sul telefono.

1. Estrai lo ZIP RC5 in una cartella separata. In Pythonista 3.4 o Juno 5 apri [main.py](../../mobile_app/main.py). In Juno usa **Run → Output → Browser**. In Setup scegli osservatorio, sera e Vespera Passenger in Alt/Az. Controlla **Min. integrazione**, **Max oggetti / notte** e **Anticipo minimo per stasera**. Premi **View updated night** e apri **Plan → Tonight → Vespera Passengers · Singularity V2.6**.
2. Scegli la strategia. Apri **Bozza in Singularity**. Per usare solo il catalogo disattiva **Target manuali**, proposto per i campi singoli senza ID. Premi **Seleziona campi compatibili**: il pulsante sostituisce la selezione con i campi candidati e spiega le esclusioni. Puoi deselezionare altri oggetti. Se hai già scelto un sottoinsieme, dopo un errore di anteprima usa invece **Rimuovi solo gli incompatibili dalla selezione**. Non riaggiungerà i campi che avevi tolto.
3. Premi **Accedi e leggi il profilo** usando l’account dell’app sullo stesso dispositivo o su un altro. Inserisci le credenziali solo nella schermata locale, mai in chat. La richiesta va via HTTPS al servizio di Singularity. Il programma non scrive password o token su disco. La sessione locale scade dopo 15 minuti; **Disconnetti** chiude solo la sessione locale.
4. Scegli l’osservatorio. Per **A · Generico** non devi scegliere uno strumento. Per **B · Legato al Passenger** verifica il nome Wi-Fi esatto del Passenger (senza barra, filtro o password). In **Collegamento da un piano funzionante** scegli un riferimento compatibile o il codice standard. Premi **Anteprima Singularity** e controlla distanza, inizio notte, oggetti e orari di entrambi i giorni.
5. Se tutto coincide, spunta il consenso e premi **Crea bozza in Singularity** una volta entro cinque minuti. Se l’anteprima propone nuovi target manuali serve anche il consenso specifico. La creazione non sovrascrive né cancella. **Bozza presente sul server Vaonis** significa che il profilo restituisce la stessa versione, lo stesso osservatorio e i blocchi attesi. Se manca la conferma, premi **Rileggi ultimo invio** nella stessa sessione; non creare un’altra copia.
6. Sull’iPhone con Internet apri Singularity con lo stesso account, torna a **Plan My Night**, cerca il nome scelto e verifica i contenuti. Se manca, lascia che l’app si sincronizzi, cambia schermata e riaprila. Verifica che il fuso usato dall’iPhone corrisponda al sito. Non è stato verificato un tempo massimo di sincronizzazione.

**Fermati qui per importare senza attivare.** Non premere **Start plan** durante la prova in casa: l’attivazione può cancellare i risultati precedenti e abilita l’inizializzazione automatica. Il file di **Save draft** è locale e non sostituisce la bozza sul profilo.

#### Verificare il collegamento in V2.6

Il nome Wi-Fi e il filtro sono campi separati. In Setup scegli Broadband per **No filter**, CLS per **CLS**, Dual per **Dual**. **Filtri nei piani di questo strumento** mostra i valori restituiti dal profilo per i piani non denominati AstroScope; “nessun riferimento” non prova che il filtro non sia supportato. I valori sconosciuti sono visibili sotto “Altri” e non vengono applicati.

Il codice standard per le nuove bozze avanzate è **NONE**, **CLS** o **DUAL**, distinto dalle scritte a video. Il selettore non riutilizza le etichette come codici. Se il collegamento del riferimento coincide già con quello della V2, prova prima ad aprire la V2 quando Singularity è effettivamente connessa al Passenger con lo stesso filtro, senza azionare Start plan.

#### Durata e modalità avanzata

- **Auto** usa almeno 90 minuti netti a Bortle 8–9 o SQM ≤ 18,1, 60 altrove. Prevale lo SQM misurato e una soglia di visibilità più alta può alzare Auto. In alternativa scegli 60, 90, 120, 150, 180 o 240 minuti. Il calcolo cerca intervalli continui e cicli completi, con massimo 1–6 oggetti. L’anticipo iniziale, predefinito 60 minuti per le prove, si somma una sola volta alla preparazione. Non sostituisce la verifica dell’orario quando si attiva un piano.
- **Advanced observation** lega il piano allo strumento e al filtro. Non significa che ogni blocco diventi un mosaico o una ripresa multi-notte. Per una nuova acquisizione su più notti spunta **Crea nuove riprese multi-notte** solo se vuoi conservarle per tutti i campi e hai slot liberi. Non riprende una cattura già archiviata. **Allow multi-night integration** in Setup consente al calcolo di proporre l’integrazione parziale, non riserva slot sullo strumento.
- **Verifica su iPhone**: controlla il nome V2.6, Advanced observation, lo strumento, il filtro e gli orari nell’editor. Per Milano 24/12/2026 la notte attesa è 17:44–07:02. Se è presente M44 nel caso di prova delle 18:38, deve comparire il 25/12 intorno alle 00:44–02:14, non 02:12–03:42. Le bozze precedenti non sono aggiornate automaticamente.

#### Come funzionano i target manuali

L’opzione segue la distinzione di [Plan My Night](https://support.vaonis.com/portal/en/kb/articles/how-to-use-plan-my-night-with-manual-targets) tra il target manuale, che deve esistere nella libreria, e il blocco della notte che lo richiama. **Anteprima** legge soltanto: mostra centro J2000, tipo, posa e gain delle voci esistenti o da creare. Il centro deve corrispondere al campo calcolato. I gruppi omogenei che entrano in un solo fotogramma diventano un unico puntamento al centro del gruppo, non un mosaico CovalENS. Restano esclusi campi a più pannelli, ritagli, tipi incerti, blocchi già iniziati, troppo brevi o fuori dalla notte.

Con gain Auto i manuali di cielo profondo hanno valori espliciti in anteprima: durata della posa scelta in AstroScope e 20 dB di riferimento (15 con Dual). Il nome delle nuove voci inizia con **AS**. Con la conferma, ogni nuova voce viene creata e riletta prima del piano. Le voci già create restano nel profilo se una fase successiva fallisce. In caso di errore, verifica la libreria nell’app prima di riprovare. Non cancellare i target usati da una bozza. Per una prova senza nuove voci disattiva **Target manuali**, quindi ripeti la selezione e l’anteprima.

### Stato locale del telescopio (V0 e successive)

In **Plan → Tonight** apri il pannello Vespera Passengers. Collegati al Wi-Fi del Passenger e verifica l’IPv4 proposta, normalmente 10.0.0.1.

1. **Stato Passenger** legge piano corrente e precedente anche senza selezionare un blocco. Orari UTC. Un piano in attesa è già programmato, anche senza un telefono collegato. Un piano interrotto rimane nello storico.
2. Seleziona i blocchi e premi **Review plan**. La scheda è seguita da una simulazione dei dati per i campi di catalogo compatibili. Il testo non è importabile. **Save draft** conserva soltanto una bozza AstroScope.
3. **Confronta** rilegge lo stato e mostra gli orari locali dell’osservatorio. Confronta gli ID di catalogo e gli intervalli del piano corrente, non certifica inquadratura, versione o impostazioni. Il margine di 60 minuti serve soltanto per le prove in casa, non è un limite del firmware.

**Nessuna attivazione del Passenger da AstroScope.** Solo in Singularity, quando sei pronto all’esecuzione, usa **Start plan → Delete and start**. Questo può eliminare i risultati precedenti. [Procedura da campo](importazione-ios-telescopi.md#passengers).

## Verifiche tecniche

Dal repository completo esegui `python3 -B -S -m unittest tests.test_mini_sync tests.test_night_files tests.test_mobile_hosts tests.test_night_transport tests.test_vaonis tests.test_orion tests.test_orion_plan tests.test_passenger_schedule`. I test simulano i dispositivi e il profilo. Per il pacchetto iOS esegui `python3 -B -S utilities/build_ios.py`.

Nel repository sono disponibili il [rapporto originale](piani-notturni.md), i [formati](https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/documentation/night-plans/formati-piani-notturni.json) e il [protocollo](https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/documentation/night-plans/protocolli/dwarf/shooting_schedule.proto). Le procedure RC4 di questa pagina prevalgono sulle ipotesi di sviluppo del rapporto.
