# DWARF Mini · Programmare la notte con AstroScope

**AstroScope Balcony Edition 1.5.0 beta 1 · Mini Sync RC4 · iPhone e iPad**

Con **Mini Sync · RC4** puoi preparare la notte offline e aggiungere un piano alla coda del DWARF Mini tramite Wi-Fi. Un piano può contenere più oggetti. **Invia al Mini** autorizza la ripresa automatica: non è un semplice salvataggio.

**Hai già premuto Invia al Mini e manca la conferma?** Non premere di nuovo. Ricollega lo stesso Mini, apri la stessa installazione di AstroScope e scegli **Verifica ultimo invio**. Vedi la sezione 8.

[English](DWARF_Mini_EN.md) · [Esempi illustrati RC4](AstroScope_Mini_Sync_RC4_IT.pdf) · [Guida iOS](../../mobile_app/README.md)

## 1. Dal piano alla coda del Mini

![AstroScope invia direttamente al DWARF Mini via Wi-Fi nelle 12 ore prima del primo campo. DWARFLAB legge la stessa coda e può risincronizzare un piano modificato.](DWARF_Mini_IT.svg)

**Quando inviare.** Puoi calcolare la notte in anticipo. Se il primo campo selezionato inizia alle **04:53 del 25**, puoi inviare dalle **16:53 del 24** fino a prima delle 04:53. Dopo **Invia al Mini** non devi avviare il piano da DWARFLAB: il Mini può partire da solo.

### Vuoi modificare un piano in attesa?

1. Collega DWARFLAB allo stesso Mini. In **Programma → This Device** apri il piano e controlla data e campi. Per la sola verifica, fermati qui.
2. Se disponibile, **Edit Schedule → Continue Editing** annulla la sincronizzazione precedente. Modifica, salva e premi di nuovo **Sync**. Il solo salvataggio non riprogramma il Mini.
3. Attendi **Sync Complete** e controlla **To Be Commenced**. In AstroScope rileggi **Piani sul Mini**. Non reinviare la versione originale.

## 2. Avvia la beta e controlla la postazione

Estrai tutto lo ZIP della beta integrata in una cartella scrivibile. Se usi iCloud, attendi il download di tutti i file. Non serve installare pacchetti né avviare uno script RC4 separato. Prima di cambiare cartella o versione, risolvi eventuali invii incerti nella vecchia installazione.

| App iOS | Avvio |
|---|---|
| Pythonista 3.4 | Copia la cartella nei file di Pythonista. Apri [main.py](../../mobile_app/main.py) dentro `mobile_app` e premi Run. |
| Juno 5 | Apri come progetto la cartella che contiene `config.json`. Seleziona `mobile_app/main.py` come script, poi **Run → Output → Browser**. |

1. Lascia in esecuzione lo script. Se non vedi **Setup**, tocca la scheda già attiva per tornare in alto.
2. In **Setup → Observatories** seleziona luogo, balcone e posizione del treppiede. Controlla coordinate e fuso del sito, poi premi **Use this position**.
3. Scegli **Telescope → Dwarf Mini** e **Mount → Alt/Az**. In **Evening date** indica la data della sera, anche se il primo scatto cade dopo mezzanotte. Scegli il crepuscolo in **Twilight** e premi **View updated night**.
4. In **Balcony → Opening** verifica l’apertura dal punto di vista dell’obiettivo e salva con **Apply & replan**. I limiti di esempio non descrivono il tuo balcone. [Come misurare l’apertura](../BALCONY.md).

L’invio RC4 è sperimentale e riguarda solo il Mini in Alt/Az, con un campo nativo per oggetto. Per EQ, mosaici o ritagli usa DWARFLAB. Il modulo **Passenger V2.6** della stessa beta crea invece bozze nel profilo Singularity: l’account Vaonis e l’anticipo del Passenger non servono per il Mini.

## 3. Imposta camera, tempo utile e limite della notte

In **Setup** scegli il filtro effettivo e imposta il gain. Il valore vuoto consente di pianificare, ma **per inviare serve un gain manuale**. Premi **View updated night**. In **Plan → Imaging** inserisci i tempi in secondi, poi premi **Save and recalculate**.

| Impostazione | Valori per l’invio al Mini in Alt/Az |
|---|---|
| Filter | Astro oppure Duo-Band HO |
| Gain | Da 40 a 240, a passi di 10. È la scala DWARFLAB, non dB. |
| Frame (seconds) | 1 · 1,3 · 1,6 · 2 · 2,5 · 3,2 · 4 · 5 · 6 · 8 · 10 · 13 · 15 |
| Setup (seconds) | Tempo per puntamento, stabilizzazione e messa a fuoco. Per esempio, 120 s. |

Una posa di 10 s con gain 60 e filtro Astro è un esempio per controllare i campi, non un’impostazione universale. Il tempo di preparazione è già riservato prima del primo blocco e fra i blocchi: non sottrarlo di nuovo.

- **Min. visible (h)** filtra la somma degli intervalli visibili. Due intervalli da 50 minuti superano il filtro di un’ora, ma non danno 90 minuti consecutivi.
- **Min. integrazione → Auto** richiede almeno 90 minuti a Bortle 8–9, 60 altrove. Se inserisci **Moonless SQM**, la misura prevale: fino a 18,1 incluso valgono 90 minuti. Un valore più alto di **Min. visible** alza anche il minimo automatico, arrotondato al minuto superiore.
- **Min. integrazione** fissa: 60, 90, 120, 150, 180 o 240 minuti. Sostituisce Auto, non il filtro di visibilità. Sia il tempo stimato ancora necessario sia il blocco continuo devono raggiungere il minimo, preparazione esclusa.
- **Max oggetti / notte** va da 1 a 6, inizialmente 6. È un massimo, non un obiettivo da raggiungere.

## 4. Leggi la coda prima di aggiungere campi

Apri **Plan → Tonight → Mini Sync · RC4**. Il calcolo è locale; per leggere e programmare il Mini collega l’iPhone o l’iPad al Wi-Fi del telescopio oppure alla stessa rete locale. Consenti a Pythonista o Juno di accedere alla rete locale.

1. Verifica l’IPv4 del Mini. La beta propone `192.168.88.1`; sulla rete di casa può essere diversa. Inserisci il solo indirizzo, senza prefisso o porta.
2. Premi **Piani sul Mini**. La lettura non modifica la coda. Controlla nome, stato, sincronizzazione e date nel fuso indicato. Confronta i dati con **Programma** in DWARFLAB.
3. Se c’è già un piano della stessa notte, usa **Ricalcola dopo l’ultimo piano** quando disponibile. AstroScope riparte dopo la fine più tarda, riserva la preparazione e cerca di evitare i bersagli riconosciuti. Ricontrolla eventuali duplicati con nomi diversi.
4. Il nuovo calcolo seleziona tutti i campi proposti. **Tutta la notte** ripristina il calcolo locale completo senza cancellare nulla sul Mini. Dopo un riavvio o una modifica della coda, rileggila.

Il limite conta i campi, non i nomi dei piani. Include quelli in attesa, in ripresa o completati nella stessa notte, da mezzogiorno locale al successivo. Con due campi già presenti e limite cinque ne restano al massimo tre. Il ricalcolo può non essere disponibile se non ci sono piani per quella notte, il limite è raggiunto o il tempo residuo non basta.

**Coda vuota e nessun piano di riferimento?** Per autorizzare l’invio, RC4 deve riconoscere sullo stesso Mini almeno un piano sincronizzato tramite DWARFLAB, anche già completato. Una bozza sul telefono non basta. Se manca, gestisci il primo piano reale in DWARFLAB: non sincronizzare un piano fittizio per fare una prova.

## 5. Scegli gli oggetti e verifica il cambio di data

In **Plan → Tonight** scegli una **Scheduling strategy**. Per progetti lunghi, **Best imaging window** con **Allow multi-night integration** attivo in Setup può proporre una parte del residuo. Anche la parte proposta deve raggiungere il minimo continuo. Le altre strategie richiedono l’intero residuo stimato. La percentuale «parziale» è una stima del progresso, non un conteggio di foto.

**Esempio simulato · Milano, 24–25 dicembre 2026, CET.** Nel [capitolo illustrato, pagina 4](AstroScope_Mini_Sync_RC4_IT.pdf#page=4), NGC 1746 è già programmato fino alle 19:51 del 24. Con 120 s di preparazione, M78 può iniziare alle 19:53. Premi **Nessuno**, poi seleziona M78 e M67: l’ultimo blocco termina alle 02:20 del **25**. La data della sera rimane il **24**.

- **Tutti** seleziona ogni campo proposto. Togliere una spunta non sposta gli altri blocchi. Dopo un ricalcolo verifica nuovamente tutte le spunte.
- Controlla gli estremi in **Sky** e **Charts**. Gli intervalli del Mini sono allineati ai minuti interi, all’interno della finestra libera e con pose complete. Non riempire a mano i vuoti necessari alla preparazione.
- Se un blocco è già iniziato, deselezionalo e ricontrolla i successivi. Il Mini non usa il selettore di anticipo del Passenger. Il primo nuovo blocco deve essere futuro.

## 6. Rivedi il piano senza inviarlo

Premi **Review plan**. Controlla la sezione **MINI SYNC · anteprima ai minuti interi**: notte, fuso, località, montatura, filtro, posa, gain, durata e date di ogni campo. **Invio dalle** indica quando si apre la finestra di invio, non l’inizio della ripresa. Scorri fino al calcolo originale per verificare le coordinate.

| Comando | Risultato |
|---|---|
| Copy sheet | Copia la scheda come testo. Se la copia automatica non riesce, usa Copia sul testo selezionato. |
| Save draft | Salva la selezione in un JSON locale nella cartella `Exports/` del progetto. |
| Open saved → Read draft | Riapre una bozza. Ripristina le spunte solo se la bozza corrisponde al calcolo e alla strategia correnti; altrimenti è in sola lettura. |

Questi comandi non programmano il Mini. Non occorre salvare una bozza per inviare. Il JSON è di AstroScope, non è un file da aprire in DWARFLAB. Dopo modifiche o riapertura di una bozza ripeti **Review plan**.

**Se preferisci usare DWARFLAB**, usa la scheda per ricreare il piano in **Programma / Schedule Shooting**. Verifica gli orari, l’ascensione retta in ore e la declinazione con il segno. Salva e sincronizza nell’app ufficiale solo se vuoi programmare la ripresa. Non inviare lo stesso piano anche da AstroScope. [Procedura con l’app ufficiale](../night-plans/importazione-ios-telescopi.md#mini).

## 7. Controlla il dispositivo e conferma una sola volta

**Per una prova senza programmare il Mini, fermati dopo Check device.** Il controllo legge lo stato e la coda. Non corregge l’orologio e non garantisce che la montatura possa muoversi liberamente.

1. Premi **Check device** dopo **Review plan**, nelle 12 ore precedenti il primo campo selezionato. Per le 04:53 del 25 dicembre, la finestra si apre alle 16:53 del 24. Lascia margine prima della partenza.
2. Confronta il Mini indicato con quello fisico. Controlla orologio, sito, fuso, notte, campi, alimentazione, memoria, calibrazione e spazio per i movimenti. Verifica che il Mini non stia acquisendo e individua in DWARFLAB il comando per fermare l’attività.
3. Se il controllo segnala un conflitto, considera l’intero intervallo dal primo all’ultimo campo selezionato, compresi i vuoti. RC4 non sostituisce piani esistenti. Se la coda cambia, rileggi **Piani sul Mini** e ricalcola.
4. Solo quando appare **Pronto per la conferma**, spunta il consenso e premi **Invia al Mini** una volta entro il conto alla rovescia di circa tre minuti. Se scade o cambi app prima di confermare, ripeti il controllo. La scadenza non invia nulla.

L’invio crea un nuovo piano con le coordinate del sito e i puntamenti. In DWARFLAB i campi possono apparire come **Manual**: confronta coordinate e orari, non solo il nome. Mantieni aperta AstroScope e stabile la connessione fino alla rilettura. Resta accanto al Mini durante la prova: chiudere AstroScope non annulla un piano già ricevuto.

## 8. Leggi l’esito e recupera un invio interrotto

| Messaggio | Cosa fare |
|---|---|
| VERIFICATO SUL MINI | Il piano e i campi sono stati riletti dal dispositivo. Controlla lo stato: in attesa, in ripresa o completato. Non reinviare. |
| ESITO INCERTO o risposta assente dopo l’invio | Il piano potrebbe esserci già. Non ripetere l’invio. Segui il recupero qui sotto. |
| RIFIUTATO o Invio non eseguito | Leggi il motivo, verifica la coda anche in DWARFLAB e correggi il problema prima di una nuova anteprima. |
| Nessun blocco compatibile | Controlla apertura, intervallo continuo, residuo in Logbook, soglia e posti rimasti. Per un progetto lungo prova Best imaging window con integrazione multi-notte. |

**Recupero.** Ricollega lo stesso Mini. Se necessario, riavvia lo script dalla cartella originale. In **Plan → Tonight → Mini Sync · RC4** controlla l’IPv4 e premi **Verifica ultimo invio**. Non serve ricostruire la selezione. La verifica confronta il dispositivo con l’ultima ricevuta locale, senza creare un altro piano. Conserva `.night-transfer/latest.json` nella cartella del progetto. Un esito incerto può bloccare nuovi invii fino alla fine prevista: non aggirare il blocco cambiando installazione.

Se manca la ricevuta o il risultato resta incerto, controlla **Piani sul Mini** e **Programma → This Device** in DWARFLAB. Verifica nome, numero di campi, orari e data accanto alle 00:00. Per ritirare un piano in attesa usa **Unsync** in DWARFLAB e controlla l’esito. Non è il comando di arresto di una ripresa in corso.

**Dopo la notte.** La rilettura del piano non certifica le immagini. Controlla ogni target in DWARFLAB. In **Plan → Logbook** scegli oggetto e sera locale, verifica posizione, montatura e filtro, inserisci in **Add minutes** solo i minuti utilizzabili e premi **Save and replan**.

## 9. FAQ · Invio e sincronizzazione

### Il Mini non risponde. Da dove comincio?

Collegati al Wi-Fi del Mini o alla stessa rete locale. Consenti l’accesso alla rete locale a Pythonista o Juno. Controlla l’IPv4: `192.168.88.1` è il valore proposto, non quello di ogni rete. Prova **Piani sul Mini**, senza inviare.

### Leggo la coda, ma non posso inviare. Perché?

Controlla **Invio dalle**: la finestra si apre 12 ore prima del primo campo selezionato. Servono anche Alt/Az, gain manuale e un piano di riferimento sincronizzato sullo stesso Mini, anche già concluso. Se manca, programma il primo piano reale con DWARFLAB.

### La coda è cambiata o c’è un conflitto. Cosa faccio?

Rileggi **Piani sul Mini** e usa **Ricalcola dopo l’ultimo piano**. Anche i vuoti fra i campi selezionati contano per i conflitti. Con limite sei e due campi già in coda, ne puoi aggiungere al massimo quattro.

### È scaduta la conferma o si è interrotto l’invio?

Se non hai ancora premuto **Invia al Mini**, ripeti **Check device**. Se lo hai premuto, non reinviare: ricollega lo stesso Mini e usa **Verifica ultimo invio** dalla stessa installazione. Se resta un dubbio, confronta **This Device** in DWARFLAB.

### Dopo una modifica vedo «Pending Sync». Il piano è attivo?

La modifica non è ancora sincronizzata. Controlla orari e coda, poi completa **Sync** in DWARFLAB. Rileggi **Piani sul Mini**: **Verifica ultimo invio** confronta la vecchia ricevuta di AstroScope, non le modifiche successive.

### Vedo «Manual» o una data diversa dopo mezzanotte. È un errore?

Confronta coordinate, orari e numero di campi, non solo il nome. La sera del 24 include le 00:00 del 25. Se la data effettiva non coincide, risolvi la discrepanza in DWARFLAB prima della partenza.
