# AstroScope 1.5.0 beta 1 · Mini Sync RC4

**[Manuale illustrato RC4](../guide/AstroScope_Mini_Sync_RC4_IT.pdf)** · [English guide](../guide/AstroScope_Mini_Sync_RC4_EN.pdf) · [Download e manuali generali](https://popoloni.github.io/astropy/#beta)

RC4 è integrata nella beta. Questo capitolo aggiorna la procedura del Mini descritta nelle guide generali. La pianificazione funziona offline. Il trasferimento usa la rete locale e richiede una conferma esplicita. Il Mini può muoversi automaticamente. Sorveglia la prova e tieni a disposizione il comando di arresto in DWARFLAB.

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

In **Plan → Tonight → Night file & telescope · Beta** prepara la scheda. **Check device** legge lo stato sulla rete locale. Usa Singularity per programmare lo strumento. I vincoli di integrazione RC4 descritti sopra riguardano il profilo Mini Alt/Az.

## Verifiche tecniche

Dal repository completo esegui `python3 -B -S -m unittest tests.test_mini_sync tests.test_night_files tests.test_mobile_hosts tests.test_night_transport`. I test simulano le risposte del Mini. Per il pacchetto iOS esegui `python3 -B -S utilities/build_ios.py`.

Nel repository sono disponibili il [rapporto originale](piani-notturni.md), i [formati](formati-piani-notturni.json) e il [protocollo](protocolli/dwarf/shooting_schedule.proto). Le procedure RC4 di questa pagina prevalgono sulle ipotesi di sviluppo del rapporto.
