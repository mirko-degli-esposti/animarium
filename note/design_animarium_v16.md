# Animarium — documento di design

**Synthetic populations of Italian cities**
**v0.15 — 15 agosto 2026**
**v0.16 — 2 settembre 2026**

*v0.16: la scala cambia di due ordini di grandezza — **251 comuni invece di
tredici**, l'Emilia-Romagna al 95% della popolazione piu' Brescia e Mantova
come presidio lombardo (§3.1). L'atlante diventa **coropleta** (§4.8): 330
poligoni comunali dal dissolve delle sezioni, colorati sui marcatori
demografici della popolazione SINTETICA, con i comuni sotto soglia in grigio.
Il messaggio si rovescia — non piu' «undici su 328, l'assenza e'
informazione» ma la copertura come oggetto, e il grigio che continua a dire
il limite. Milano esce dal bundle pubblicato: 27 MB contro il tetto di 25 MB
per file di Cloudflare Pages (§15).*

*v0.15: nuclei familiari nel bundle e nel pannello (§4.9). `nucleo` e' il
progressivo dentro la sezione, non l'id per esteso: 0,17 MB invece di 4.
Riferimento `PF3`–`PF8` da `build_rif_nuclei.py`, con lo scarto che misura
l'attrito fra vincolo e popolazione — non l'errore del modello.*

*v0.14: il regime pubblico e' **applicato**, non piu' solo deciso —
`to_parquet` legge da `gsp.individui.esporta_pubblico` (§15). Etichette di
`zona` dal registro invece che dalla colonna `quartiere`, che il regime
toglie. `donor_id` dalla pipeline invece che dalla firma. Corretto un
`ETICHETTE_MOD` duplicato che silenziava meta' delle etichette dichiarate.*

*v0.13: meta' di `build/` e' passata a GSP — sei diagnostici e
`medie_nazionali`, che ora e' una fonte del registro (§7.1). `quartiere`
verificato uno-a-uno con `zona`, quindi eliminabile dal Parquet. Deciso cosa
fara' `--pubblico`: via e civico fuori, coordinata casuale dentro la sezione
(§15).*

Riferimento dati: `GSP_popolazioni_full_riferimento_v24.md`, **v2.4**.
I rimandi a §13, §14, §15 e §16 senza altra indicazione sono a quel documento.

*Rispetto alla v0.9: undici comuni invece di quattro, e due livelli di
constraint set. La copertura del riferimento non e' identica fra citta' ma
**fra livelli** (§3.4). Il tier fa degradare `paese` da C a D su cinque comuni
(§2). Batteria della fiducia a quattordici voci (§4.7). `n_eff` misurato su
undici comuni, con Castenaso come caso di contrasto (§2.1). `build_bundle.py`
orchestra la costruzione (§8). Nuova §4.8, l'atlante regionale.*

*v0.11: le medie nazionali della batteria non sono piu' cablate ma calcolate
dai microdati e lette dal bundle — la fonte che cercavamo non esisteva.*

*v0.12: Animarium e' uscito da `~/progetti/gsp/` e vive in
`~/progetti/animarium` con repo proprio; la dipendenza da GSP e' **dichiarata**
in `pyproject.toml` invece di essere ottenuta con `sys.path` (§7.1). Lo scarto
firme–pool di §13.3 e' **scomposto**: il −418 era una coincidenza di
configurazione, e il 99% delle collisioni sta nei donatori minori. La
questione aperta 4 — quali fonti comunali di zona esistono come livelli — e'
**chiusa** dal registro delle fonti (§11).*

---

## 0. Decisioni prese

| | scelta | stato |
|---|---|---|
| **nome** | **Animarium** — *Synthetic populations of Italian cities* | fissato |
| **stack** | pagina statica + DuckDB-WASM, senza scaffold | verificato (§7.2) |
| **riferimento** | censimento estratto da `cs_K9C.json` | fatto (§3.4) |
| **disposizione del file** | tre blocchi di colonne, righe per `zona, sezione` | verificata (§3.2) |
| **`donor_id`** | ricostruito dalla firma AVQ | **nel Parquet** (§3.3) |
| **mappa** | griglia da `lon`/`lat`, nessuna geometria | fatta (§4.3) |
| **pubblicazione** | Cloudflare Pages da cartella, repo privato | fatta, provvisoria (§15) |

### 0.1 Il metodo

Ogni errore di questo progetto e' emerso **confrontando con una
configurazione a risposta nota** — la §11.1 del riferimento, che si e'
rivelata una regola di ingegneria oltre che di statistica.

| confronto | esito |
|---|---|
| Q5 contro Q0 | la potatura delle colonne esiste (fattore 47) |
| Q3 contro Q3N | potatura per riga, a colonne pari: 10,7% |
| Q6 contro Q2 | l'ordinamento per zona serve: 22% invece di 100% |
| MAE grezzo contro normalizzato | il seam e' elevato, non dominante |
| distinti contro Kish | `n_eff` sbagliato di un fattore 2,8 |
| errore relativo contro z-score | il MRE per cella era **tutto** pavimento di rumore |
| target del blocco A contro quello del blocco B | incoerenza cross-blocco **falsificata** |
| `n_eff` sull'universo giusto contro quello sbagliato | fattore 2,1, in meglio |

**Corollario**: nessun numero entra nel design senza il suo confronto.

*Bilancio delle previsioni.* Circa meta' delle previsioni quantitative sono
state falsificate dalla misura. Due ritrattazioni e una correzione sono
registrate qui: la discrepanza «fra prodotti censuari» era rumore (z = 0,24);
l'incoerenza cross-blocco non esiste; `n_eff` della v0.6 era calcolato
sull'universo sbagliato.

---

## 1. Scopo, utenti, non-obiettivi

Tre utenti in ordine temporale: **tu adesso**, i **collaboratori**, il
**pubblico** — arrivato prima del previsto e in forma provvisoria (§15).

**Non-obiettivi**: non e' uno strumento di stima locale; non genera
popolazioni; non fa inferenza causale ne' previsione.

---

## 2. Livello di garanzia

| classe | segno | attributi | cosa garantisce |
|---|---|---|---|
| **V — vincolato** | ■ | anello 1 | riprodotto entro il rumore di campionamento |
| **A — allocato** | ◧ | `sezione`, `eta_anni`, indirizzo, coordinate | esatto per sezione, sotto le assunzioni (8)–(10) |
| **C — condizionato** | □ | `paese`, `area` | margini censuari, geografia secondo il tier |
| **D — donato** | ▨ | le 23 AVQ | **nessuna informazione geografica** (assunzione 6) |

> **Il tier fa degradare C a D.** Con tier 0 non esiste fonte locale per
> `paese`, quindi non ha **alcuna** informazione sub-comunale: si comporta
> esattamente come le AVQ. Non serve un badge nuovo — serve che la classe
> degradi, e il manifest porta `paese_classe` derivato da `G.tier()`.
> Riguarda cinque comuni su undici: Modena, Rimini, Piacenza, Ferrara,
> Castenaso.

### 2.1 Numerosita' efficace — i numeri veri

`n_eff` di Kish, `n²/Σm²`, dove `m_d` e' il numero di individui che ricevono
le AVQ dal donatore `d`.

**Misurato su undici comuni**, riferimento §13.3. La regola e' una sola:

> **`n_eff` si calcola per variabile, sul suo universo.** Sull'intera
> popolazione non e' una misura di niente.

Il perche' e' quantificato nel riferimento; qui bastano i due numeri che
governano il pannello. Su `PUNTIFI10`, universo 15 anni e piu':

| | individui | `n_eff` | `n/n_eff` | banda × |
|---|---|---|---|---|
| Bologna | 338.890 | 2.845 | 119 | **10,9** |
| Modena | 157.973 | 3.220 | 49 | 7,0 |
| Brescia | 170.704 | 5.655 | 30 | 5,5 |
| **Castenaso** | **13.910** | 2.770 | **5,0** | **2,2** |

`n_eff` sta fra 2.770 e 3.347 su nove comuni su undici — **e' il pool
regionale**, e Brescia sta a 5.655 perche' attinge a quello lombardo.

**Castenaso e' il caso da tenere a mente disegnando il pannello.** Ha 1/24
degli abitanti di Bologna e una banda **cinque volte piu' stretta** sulla
stessa statistica, perche' non satura il pool: ogni donatore porta ancora
informazione quasi indipendente. Sulle variabili donate, una popolazione
sintetica piccola e' piu' affidabile di una grande — e il pannello lo deve
far vedere, non spiegare.

**Corollario per il badge** (correzione della v0.4): l'allarme va acceso su
**`n/n_eff` alto**, non su `n_eff` basso. `n_eff` satura e non scende quasi
mai, mentre il rapporto esplode proprio sulle sottopopolazioni grandi.

### 2.2 Come riportare l'incertezza → **riferimento §13.3**

La derivazione di `n_eff`, l'interpretazione, la correzione per grappolo
familiare e i limiti da dichiarare stanno nel documento di riferimento, §13.3.
Qui restano le tre regole che governano il pannello:

1. **`n_eff` si calcola per variabile, sul suo universo.** Un solo `n_eff`
   per il blocco AVQ non esiste: gli universi vanno dal 100% di `SALUTE` al
   13% di `BMIMIN`.
2. **L'universo si dichiara, non la copertura.** «Universo: 15 anni e piu'»
   descrive il dato; «copertura 87,6%» ne descrive un sintomo.
3. **`VOTOUSL` sta fuori dalla batteria**: e' un giudizio su un servizio
   ricevuto, con universo per esperienza e mancanza **non ignorabile**.

E il numero che serve al disegno: su Modena la banda onesta e' **7,0 volte**
quella ingenua, e sale a **9,0** correggendo per il grappolo familiare.
## 3. Modello dei dati

### 3.1 Il bundle

bundle/ comuni.json indice: 251 voci, con baricentro, n_eff e marcatori geo/er_comuni.json 330 poligoni comunali ER, 302 KB (§4.8) medie_nazionali.json comuni/036023/ pop.parquet 43 colonne, 10 row group, 3,47 MB manifest.json etichette, ordini, conteggi non filtrati riferimenti.json conteggi censuari da cs_K9C.json


Fuori dal repo git, ricostruibile con **`build_bundle.py`**, che orchestra i
quattro passi su tutti i comuni del registro e stampa un riepilogo unico.
**251 citta': 99,8 MB**, 4.565.997 individui — 20,9 byte per individuo,
coerente con i 19,7 misurati su Modena alla v0.9: il formato scala, non c'e'
sorpresa nella taglia.

I **pacchetti di deposito** (`*.tar.gz` per Zenodo) stanno in `pacchetti/`,
mai in `bundle/`: `deploy.py` copia il bundle da disco e pubblicherebbe 35 MB
che non servono a nessuno. (Il filtro `ignore_patterns("*.tar.gz")` in
`deploy.py` li escludeva gia': cintura e bretelle.)

### 3.2 Disposizione fisica del file

DuckDB-WASM legge **intervalli di byte contigui, non colonne**: chiedere tre
colonne o cinque dello stesso blocco costa identico.

```
A  filtri e marginali   zona, quartiere, sesso, eta, stato_civile, cittadinanza,
                        istruzione, condizione, background, origine_genitori,
                        paese, area, eta_anni, quinq, sezione
B  AVQ                  le 21 _num + donor_id
C  pesanti (mappa)      id, indirizzo_fonte, via, civico, lon, lat
```

Righe per `zona, sezione`; row group da 20.000; `id` in
`DELTA_BINARY_PACKED`; `lon`/`lat` in `BYTE_STREAM_SPLIT`; AVQ grezze
eliminate.

**Modena**: CSV 57,76 MB → Parquet **3,469 MB (6,0%)**. Blocchi: A 0,675 ·
B 1,757 · C 0,980. **Scala linearmente** col numero di righe.

`donor_id` pesa 0,346 MB, il 10% del file: 4.199 valori quasi equiprobabili
non si comprimono, e il passaggio a `int16` non cambia nulla perche' il
dizionario stava gia' lavorando. Sta nel blocco B, quindi lo paga solo chi
apre le AVQ.

### 3.3 Colonne aggiunte

| colonna | stato |
|---|---|
| `id` int32 | fatto, delta-encoded, serve al clic sulla mappa |
| **`donor_id`** int16 | **fatto**: firma AVQ, calcolata prima del drop delle grezze |
| `quinq` int8 | fatto, candidato alla rimozione (§12) |
| `donor_anno`, `cella_avq`, `macroeta`, `istr4` | desiderabili, non bloccanti |

`donor_id` si calcola in `to_parquet.py` **prima** di `--drop-avq-raw`, perche'
la firma e' la 21-upla dei valori grezzi. La verifica e' che riproduca i
numeri di `verifica_donor.py`: Modena 4.199 firme e `n_eff` 1.520, Bologna
4.207 e 1.599. Coincidono.

### 3.4 Il riferimento censuario — dal constraint set

Ogni `alpha × N` del constraint set e' un conteggio censuario. Il riferimento
per (filtro F, attributo A) esiste se e solo se **un blocco completo contiene
F ∪ {A}**. Il livello **non e' cablato**: si risolve per glob, con K10C
escluso perche' e' materiale sperimentale e il viewer non deve mostrarlo.

**La copertura dipende dal livello, non dal comune** (misurato su undici):

| | attributi | combinazioni | coperte | |
|---|---|---|---|---|
| K9C — nove comuni | 9 | 333 | 67 | **20%** |
| K6C — Ferrara, Castenaso | 6 | 96 | 26 | **27%** |

Identica dentro ciascun livello: e' una proprieta' del template di
`build_constraints.py`. Nella v0.9 era descritta come identica *fra le quattro
citta'* — vero allora, perche' erano tutte K9C, e nessuno l'aveva scritto.

> **I conteggi non sono confrontabili, le percentuali si'.** Su un comune non
> articolato 237 delle 333 combinazioni non sono «non coperte»: sono **non
> interrogabili**, perche' `zona`, `background` e `origine_genitori` non
> esistono. E la percentuale esce piu' alta proprio perche' ci sono meno
> attributi, quindi meno incroci non vincolati.

Su un K9C, filtrando la zona:

| filtro | riferimento disponibile per |
|---|---|
| nessuno | tutti e nove gli attributi |
| **`zona`** | `sesso`, `eta`, `istruzione`, `background`, `cittadinanza` |
| `zona` | **non** per `stato_civile`, `condizione`, `origine_genitori` |
| `sesso × eta` | `stato_civile`, `cittadinanza` |
| qualunque | mai `paese`, `area` |

La copertura compare **in barra di stato** in forma breve — *riferimento 20%
degli incroci* — perche' dice, prima ancora di aprire un pannello, che quattro
incroci su cinque sono modello.

Le **fonti comunali anagrafiche** restano l'unica *validazione esterna* e non
sono ancora nel bundle.

---

## 4. Le viste

### 4.1 Esplora — i filtri

Si filtra cliccando le barre; i filtri attivi sono pillole rimovibili.
**Ogni pannello applica tutti i filtri tranne il proprio.** Ordine delle
modalita' stabile fra citta'.

**Gli attributi non sono gli stessi ovunque, e il pannello non lo sa.** Si
costruisce da `manifest.attributi`, quindi la SQL non nomina mai una colonna
che non esiste: undici pannelli sui K9C, otto sui K6C. Nessun caso speciale
nel codice.

L'etichetta del filtro spaziale segue il livello del comune — **Quartiere**
a Brescia, **Zona** a Bologna, **Area** a Ravenna, **Circoscrizione** a
Reggio. Dove `zona` esiste ma e' degenere (un valore solo, `'0'`) il manifest
la esclude: un pannello con una barra al 100% e' peggio che non averlo.

**I nomi delle zone vengono dal registro**, non dalla colonna `quartiere`
che il regime pubblico toglie. Tre ragioni, e la prima vale a prescindere
dal regime: nel registro sono **verificati per due vie indipendenti**
(baricentri dei civici ANNCSU e concentrazione dei toponimi), mentre
prenderli come moda di `quartiere` dentro ogni `zona` e' una derivazione
dai dati che puo' essere ambigua — `manifest_min` stampava un avviso
quando lo era. La ridondanza va tolta dal **dato**, non dall'**etichetta**.
E cosi' il manifest non dipende piu' da quali colonne il regime lascia
passare.

### 4.2 Marginali — tre marcatori

| | cos'e' | lo scarto misura |
|---|---|---|
| **barra** | la sottopopolazione filtrata | — |
| **tacca** | la citta' intera | l'**associazione** |
| **rombo** | il censimento al livello del filtro | l'**errore del modello** |

> **Correzione della v0.5**: la tacca **non si sposta** sotto filtro
> spaziale, il rombo si **aggiunge**. Spostarla incollerebbe il riferimento
> alla barra, perche' i marginali di zona stanno nel constraint set.

Dove il rombo non c'e', il pannello lo dichiara. Ogni pannello riporta lo
**scarto massimo fra sintetico e censimento**.

### 4.3 Mappa

**Nessuna geometria**: griglia da `lon`/`lat`, Web Mercator. Due modi —
**quota** (l'unico informativo) e **punti** con jitter deterministico e
strato grigio della citta' intera. Zoom, pan, base cartografica opzionale.

> **Debito verso §7.3**: la base cartografica e' l'unica dipendenza esterna.
> Via d'uscita: estratto `.pmtiles` di Protomaps servito da noi (§12).

### 4.4 Scheda individuo

Quaranta campi per anello col segno di garanzia, le AVQ con **i nomi delle
istituzioni** e la firma del donatore, e il rendering testuale della persona
— che e' il materiale del prompt per il tier 2. Banner **INDIVIDUO SINTETICO
— NON ESISTE**.

Cliccando due punti vicini si vede se condividono la firma: e' `n_eff` a
occhio nudo.

### 4.5 Confronta — da fare

**A — comune** · **B — distribuzione fra sezioni** (il livello giusto) ·
**C — zone**, con avviso. Avviso obbligatorio: Parma, Bologna e Modena
condividono lo stesso pool di donatori, quindi ogni differenza AVQ fra le tre
e' integralmente compositiva.

### 4.6 Metodo e qualita' — da fare

MRE e z-score per blocco · universi AVQ · riuso e `n_eff` per variabile · le
sette assunzioni cliccabili · tier del paese · l'incidente dei nomi di zona ·
i diagnostici di §13.1 · la tabella di copertura di §3.4 · l'avviso di §15.

### 4.7 Fiducia istituzionale

**Quattordici righe** su asse comune 0–10, ordinate per media, con la **media
come linea** e **due bande sovrapposte**:

- **sottile e chiara**: intervallo al 95% calcolato su `n`;
- **spessa e scura**: calcolato su `n_eff` di Kish.

La distanza fra le due e' la ragione per cui `n_eff` esiste, e mostrarla e'
piu' efficace di qualunque nota. Su Modena senza filtro il rapporto e' 7,0:
la banda ingenua e' un trattino, quella vera un blocco largo.

**Tacche punteggiate** per le medie nazionali, ora su **tutte** le righe: non
sono piu' cablate ma calcolate dai microdati AVQ e lette da
`bundle/medie_nazionali.json`.

Dal 4/8/2026 quel file **non e' piu' prodotto qui**: lo genera GSP con
`scripts/riferimenti/medie_nazionali.py`, l'uscita e' una fonte del registro
(`avq_medie_nazionali`, `derivato_da: [avq_microdati]`), e `build_bundle.py`
la copia nel bundle come copia le popolazioni. Animarium smette di lanciare
codice che elabora microdati: **GSP produce, Animarium consuma**.
Ogni variabile porta la propria precisione — `se` e soprattutto
`se_grappolo`, corretto per l'effetto di grappolo dell'indagine. E' quello
da usare per l'ampiezza della tacca: `se` da solo sottostima.

> Cinque valori circolavano nelle note **senza citazione**, e cercandone la
> fonte si scopre che non esiste in quella forma: l'ISTAT pubblica
> percentuali, non medie. Ricalcolati, risultano corretti entro 0,045 — ma
> ora sono verificati, riproducibili, coerenti col nostro universo e completi.
> Il pannello lo dichiara: *«elaborazione propria sui microdati AVQ, non una
> cifra pubblicata dall'ISTAT»*.

Il tooltip di ogni riga riporta **lo scarto dall'Italia**, e il CSV esportato
ha la colonna corrispondente. Per Caffaro serve quello: la domanda non e'
quanto Brescia si fida del Comune, ma **quanto se ne fida rispetto al resto
del paese**.

`FIDMED` e `FIDINF` — medici e infermieri del SSN — sono le due voci piu'
rilevanti per Caffaro: fiducia nel personale sanitario in un contesto di
comunicazione del rischio.

**Copertura bassa e mancanza non ignorabile sono cose diverse**, e il pannello
le tratta diversamente:

- **`FORZE_ARMATE` resta nella batteria** pur coprendo ~21%: e' a rotazione
  *dentro* l'annata 2024, quindi il sottocampione con valore e' casuale e la
  mancanza e' ignorabile. La riga porta un avviso — *«21% del campione:
  modulo a rotazione»* — perche' `n_eff` crolla e la banda si allarga, il che
  e' corretto ma va spiegato;
- **`VOTOUSL` sta in fondo, fuori batteria**: giudizio su un servizio
  ricevuto, con universo per **esperienza** — la copertura cresce con l'eta',
  0,12 a 15-24 e 0,30 a 65-74. Chi risponde e' sistematicamente piu' anziano
  e piu' malato: la mancanza **non e' ignorabile**, e la media non e' «il
  giudizio dei modenesi sull'ASL» ma «il giudizio di chi c'e' stato».

**Nota fissa in cima**: le AVQ non hanno informazione geografica
(assunzione 6), quindi filtrando una zona ogni differenza e' compositiva per
costruzione. E' cio' che rende il pannello utilizzabile su Caffaro senza
produrre l'affermazione falsa.

**La corrispondenza `PUNTIFI{n}` → istituzione viene dal codebook**, non
dalle medie: dedurla dalle medie e appaiare poi quelle stesse medie come
riferimento sarebbe circolare. I dati sono il controllo, e lo passano su
cinque ancore (§13.5).

### 4.8 Atlante regionale

Una mappa dei comuni sotto l'intestazione. Alla v0.15 serviva a **dire cosa
non copriamo**: undici comuni su 328, e l'assenza era informazione quanto la
presenza. Con 251 comuni il messaggio si rovescia — la copertura diventa
l'oggetto, e il limite si legge nel grigio.

**Coropleta, non dischi.** 330 poligoni comunali generati da
`build/geo_comuni.py`: dissolve delle sezioni di censimento per `PRO_COM`,
semplificazione a 150 m, riproiezione in WGS84. 322.177 vertici diventano
15.631 (4,9%) e il file pesa **302 KB** — un decimo di un Parquet medio. La
tolleranza ha una ragione misurata: l'atlante e' largo ~900 px per ~250 km,
quindi un pixel vale ~280 m e il dettaglio sotto i 150 m non e'
rappresentabile.

**Nessuna libreria di mappe.** I poligoni si disegnano con gli stessi
`px`/`py` che i dischi usavano — la proiezione Web Mercator era gia' isolata
in due funzioni pure, e applicarla a un anello di coordinate invece che a un
punto e' lo stesso conto. `Path2D` risolve il clic con `isPointInPath`, senza
scrivere un point-in-polygon.

**Cinque indicatori, in scala di RANGO.** Popolazione, quota di stranieri,
eta' mediana, laureati fra i 25+, banda `n/n_eff`. I tre demografici sono
aggregati dalla popolazione **sintetica** in `build_indice.py`, non letti da
ISTAT: se la geografia sociale che ne esce e' riconoscibile — Bologna 36,9%
di laureati contro Reggio 22,7%, la gerarchia universitaria della regione —
la mappa argomenta da sola. La scala e' per rango perche' quella lineare
schiaccerebbe il 99% dei comuni nel primo 2% (Bologna 390.098 contro Zerba
74): il rango mostra la geografia relativa, il valore assoluto sta nella
scheda al clic.

**Il grigio dichiara il limite.** Gli 85 comuni sotto la soglia di inclusione
(meno di 3.000 abitanti) sono disegnati ma non colorati, e la nota sotto la
mappa dice perche': sotto quella taglia il campione sarebbe piu' piccolo del
supporto del modello. Il criterio di §7 del paper finisce sotto la mappa,
dove chi guarda si chiede cosa sia quel grigio.

**Brescia e Mantova a margine, non escluse.** Stanno fuori dall'inquadratura
regionale e compaiono come pastiglie tratteggiate nell'angolo, con
l'etichetta «fuori regione». Sono le uniche col pool AVQ lombardo, quindi
`n_eff` diverso, ed e' il caso piu' istruttivo che il bundle contenga:
nasconderlo lo appiattirebbe. Sono anche le uniche a conservare i dischi —
poligoni non ne hanno, in questa vista.

**I dischi ER sono spariti.** A 238 comuni erano un groviglio illeggibile, e
sono diventati ridondanti: il colore dice il valore, il poligono il confine,
un contorno spesso il comune corrente. La repulsione e la lineetta alla
posizione vera restano nel codice per il caso senza GeoJSON — il viewer
degrada ai dischi invece di rompersi.

**Il clic apre una scheda** prima di cambiare citta': individui,
articolazione, tier, e la banda con `n/n_eff` piu' una riga che traduce il
numero. La frase e' **condizionale al rapporto**, non cablata: dire «un
comune piccolo non satura il pool» sotto la banda ×10,9 di Bologna era il
contrario della verita'.

> La copertura del constraint set (67/333 per i K9C, 26/96 per i K6C) stava
> nella scheda ed e' stata tolta il 2/9: e' una proprieta' del **disegno dei
> blocchi**, identica per tutti i comuni dello stesso livello, quindi in una
> scheda che serve a confrontarli non discrimina nulla. Resta nel pannello
> dei marginali, dove dice se QUEL filtro ha un confronto censuario.
---

### 4.9 Nuclei familiari

L'anello 4 nel bundle: `nucleo` e' il progressivo **dentro la sezione**,
`ruolo` una lettera fra `R P F G A N`. Un nucleo e' identificato dalla
**coppia** `(sezione, nucleo)` — contare i progressivi distinti da' 367
invece di 85.249, ed e' un errore che si rifa' perche' `nunique()` su una
colonna sembra la cosa ovvia da scrivere.

`nucleo = -1` **non e' un dato mancante**: e' popolazione in convivenza
anagrafica — case di riposo, studentati, caserme — dedotta dal residuo dei
vincoli censuari. L'1,1–2,3% a seconda del comune, mostrato come categoria.

**Perche' il progressivo e non l'`id_nucleo` per esteso.** La stringa
`360230002112-000003` contiene la sezione, che nella riga c'e' gia': e'
ridondanza da 4 MB dove basta un `int16` da 0,17. Verificato che nessun
nucleo stia a cavallo di due sezioni, quindi il progressivo identifica.

#### Tre blocchi, tre statuti diversi

**Famiglie per ampiezza** — l'unico col rombo censuario, da `PF3`–`PF8` del
censimento permanente 2023 (`build_rif_nuclei.py`). Ma e' **lo stesso
vincolo** da cui l'anello 4 costruisce i nuclei, quindi il rombo non
verifica che il modello indovini: verifica che il vincolo sia stato
applicato. Il totale coincide alla cifra — 85.249 famiglie su Modena — e la
distribuzione no, con scarti fra +277 e −177, meno dello 0,8%.

> **Lo scarto e' il contenuto informativo, non l'errore.** Su 2.118 sezioni
> solo 994 tornano esatte: le altre richiedono un aggiustamento — sovrastima,
> troncamento della classe aperta, convivenza — e quegli aggiustamenti
> spostano famiglie fra le classi. Il verso e' leggibile: piu' unipersonali e
> meno nuclei grandi di quanti il censimento ne dichiari, coerente col
> troncamento.

`PF8` e' la classe **«6 e oltre»**, quindi l'ultima barra e' etichettata
`6+`: senza, il confronto sembra sbagliato dove i nuclei grandi esistono.

**Tipologia familiare** — coppia con figli, monogenitore, unipersonale.
**Nessun riferimento censuario**: le configurazioni interne vengono dal
repertorio AVQ, che e' emiliano-lombardo e non comunale. E' modello, e il
pannello lo dichiara come fa per gli incroci non vincolati.

**In cifre** — e qui una distinzione che va risolta nell'etichetta, non
lasciata al lettore:

```
famiglie unipersonali    41,8%     ← quota di FAMIGLIE
persone che vivono sole  19,3%     ← quota di PERSONE
```

Entrambe vere, entrambe su Modena, e rispondono a domande diverse. Una
pagina di statistiche demografiche che ne mostra una sola invita
l'interpretazione sbagliata dell'altra.

#### La scheda di famiglia

Si apre da «mostrami una famiglia a caso» e **rispetta il filtro attivo** —
quindi «una famiglia con almeno uno straniero in questo quartiere» si
ottiene filtrando e ripescando. E' anche il modo piu' efficace per farsi
un'idea della qualita': e' cosi' che e' stato trovato il caso delle coppie
coniugato+vedovo.

Mostra i membri in ordine di ruolo, la **firma** — `RPFF`, in ordine
gerarchico e non alfabetico — e i **divari d'eta' dal riferimento**, che
rendono visibile il vincolo all'opera: generazionale 20–40 anni, fra partner
±15.

**Quando il nucleo ha coniugati spaiati, compare un avviso invece di essere
nascosto.** Capita in un caso su quattro, e la nota spiega che non e' un
difetto dell'assemblaggio: il constraint set non impone che i coniugati
siano in numero pari dentro una sezione, quindi in molte sezioni restano
spaiati. **L'anello 4 rivela un'incoerenza gia' presente nell'anello 1, non
la crea** — ed e' lo stesso schema delle 26 combinazioni impossibili di §14.2
del riferimento.

Scomposto per ruolo, il 23,6% di «coniugati incoerenti» dice l'opposto di
quel che sembra:

```
17,7%   coniugati con ruolo F, A, G, N   il ruolo stesso esclude la coppia
 6,0%   coniugati R o P spaiati          questo e' l'appaiamento
```

Tre quarti non sono un difetto: sono figli sposati che vivono coi genitori,
che in Italia esistono. La metrica aggregata mescola tre cose diverse.

In fondo alla scheda, la distinzione di statuto: **vincolato** sesso, eta',
stato civile, istruzione, cittadinanza; **derivato** il ruolo e la firma.
La scheda si legge come una famiglia, ma le due meta' non hanno lo stesso
statuto — ed e' §3.1 del piano di trattamento applicato a un gruppo invece
che a un individuo.

---

## 5. Interazione e stato

Crossfilter completo; stato interamente nell'URL, atlante, fiducia e mappa
inclusi:

```
?comune=017029&zona=17029012&istruzione=laurea_o_its&fiducia=1&mappa=1&modo=punti
```

---

## 6. Grafica

**Estetica dell'anagrafe.** Serif per titoli, monospaziato con cifre tabulari,
un solo accento. Riferimenti in neutro scuro distinti per **forma** — tacca
con testa triangolare, rombo, linea punteggiata — cosi' la distinzione
sopravvive alla stampa in bianco e nero.

---

## 7. Architettura

### 7.1 Strumenti

Nessuno scaffold: pagina singola, DuckDB-WASM da CDN, barre in HTML/CSS, SVG
d'export a mano, mappa in canvas. **Observable Framework resta rimandato.**

#### La dipendenza da GSP, dichiarata

Sette  script di `build/` importano `gsp.common` per il registro dei comuni, i
nomi delle zone e il set AVQ — che **non e' cablato qui**: `gsp.common` e' la
sola fonte. Fino al 2/8/2026 l'import si otteneva con un
`sys.path.insert("~/progetti/gsp/scripts")` in cima a ogni file: funzionava
solo perche' i due progetti stavano nella stessa macchina e nello stesso
percorso, e si e' rotto in silenzio quando GSP e' diventato un pacchetto.

#### Meta' di `build/` non era Animarium

Il 4/8/2026 `build/` e' passata da quattordici file a sette, da 3.377 righe
a 1.718: sei diagnostici e `medie_nazionali` sono andati in GSP.

Erano li' per **quando** sono stati scritti, non per **cosa** fanno. Le
etichette `F0(a)`, `F0(b)`, `F2`, `F3`, `F4` sono le lacune di questo
design, e quei diagnostici sono nati per rispondere a domande che il viewer
poneva — «il seam quinquennale si vede?», «`donor_id` dalla firma regge?».
Tre di essi si dichiaravano gia' in bilico nel titolo: «Animarium / GSP».

Restano i sette che costruiscono e pubblicano: `to_parquet`, `manifest_min`,
`build_indice`, `build_riferimenti`, `build_bundle`, `deploy`,
`serve_range` — piu' `pannello_marginali.html`, che e' il prodotto e che
`deploy.py` rinomina in `index.html`.

`verifica_vincoli.py` e `check_marginals.py` di GSP erano **lo stesso
strumento** scritto a due giorni di distanza: entrambi normalizzano l'errore
contro il pavimento di campionamento. E' rimasta la v2, l'altra e' in
archivio.

Ora la dipendenza e' **dichiarata** in `pyproject.toml`:

```toml
dependencies = ["gsp", "pandas", "pyarrow", "numpy"]
```

`gsp` non e' su PyPI, quindi si installa con `pip install -e ~/progetti/gsp`;
ma la riga esiste, e chi legge sa cosa serve. Gli script non manipolano piu'
il `sys.path` e funzionano da qualunque directory.

**E' una dipendenza di sola BUILD**: il bundle e' generato una volta e servito
staticamente, quindi il sito pubblicato non dipende da GSP. Se un domani
Animarium venisse pubblicato e GSP restasse privato, il sito funzionerebbe
ma il build non sarebbe riproducibile da fuori — il che va detto, non
risolto.

Un solo punto cabla ancora il percorso di GSP sul disco:
`build_riferimenti.py` con `GSP = ~/progetti/gsp/data/comuni`. Gli altri
arrivano ai dati tramite le primitive di `gsp.common`, che costruiscono i
percorsi da sole.

#### Due attributi che il bundle NON porta

Dal 5/8/2026 la popolazione ha due derivazioni in più: il **titolo di
studio dettagliato** (`gsp.istruzione`, dal censimento 2011) e la coppia
**settore × posizione professionale** (`gsp.lavoro`).

Nessuna delle due entra nel Parquet, ed è una scelta coerente col regime
pubblico: sono attributi che rendono riconoscibile una **persona**, non
che servono a una mappa o a un marginale. Vivono nei regimi `persona` e
`narrativo`, generati da Python quando servono.

Il che significa anche che il pannello non li può filtrare né mostrare,
e non deve prometterlo.

### 7.2 Il modello di costo

```
costo(query) = footer + Σ  peso(blocco) × (row group non potati / totale)
```

Init 0,7 s · prima query 0,79 MB · **filtri successivi 0 byte e 100–220 ms** ·
mappa ~1 MB su richiesta · fiducia ~1,8 MB su richiesta · scheda individuo
~0,15 MB la prima volta.

### 7.3 Cosa costa zero adesso e molto dopo

1. **`--pubblico` in `to_parquet.py`** — ancora non scritto, e ora serve (§15);
2. etichettatura — **fatta**: banner globale, avvertenza nella scheda,
   `noindex`;
3. **nessuna dipendenza da servizi esterni** — violato dalla base cartografica;
4. il sito e' online (§15).

---

## 8. Estensibilita'

```
python build/build_bundle.py                  # tutti i comuni del registro
python build/build_bundle.py 038008 039014    # solo alcuni
```

Orchestra i quattro passi, **salta chi e' gia' aggiornato** confrontando le
date di Parquet e sorgente, **non si ferma al primo errore** e stampa un
riepilogo unico con livello, tier, zone, attributi e copertura.

**Provato su 251 comuni senza toccare l'interfaccia** — la prova richiesta
alla v0.9 con undici, rifatta a scala di due ordini di grandezza superiore.
Fra loro due livelli (K9C ×11, K6C ×240), quattro denominazioni di zona,
quattro tier e comuni da 799 a 390.098 abitanti: il pannello si adatta dal
manifest. 252 su 253 in 474 secondi; l'unico fuori e' San Vito dei Normanni,
segnalato come sorgente assente, che non blocca gli altri.

**Un comune si esclude dal bundle con `bundle: false` nel registro**, e
l'esclusione compare nel riepilogo invece di essere subita in silenzio.
Milano e' esclusa dal 2/9: 27 MB contro il tetto di 25 MB per file di
Cloudflare Pages. Resta generata e resta nel report come caso di scala
metropolitana; rientra col passaggio dei dati su R2 (§7), che quel tetto non
ce l'ha.

251 citta' ≈ 4,57 milioni di individui e **99,8 MB** di bundle, di cui ~2,5
scaricati per sessione.
---

## 9. Prestazioni — misurate

| operazione | misurato |
|---|---|
| init DuckDB-WASM | 0,69–0,77 s |
| prima query, marginali | 0,79 MB · ~1,3 s |
| filtri successivi | **0 byte** · 100–220 ms |
| filtro su una zona | 0,23 MB |
| mappa (blocco C) | ~1 MB, su richiesta |
| fiducia (blocco B) | ~1,8 MB, su richiesta |
| scheda individuo | ~0,15 MB la prima, 0 dopo |

---

## 10. Fasi

**F0** ✔ diagnostici, Modena e Parma (§13.1) — mancano Bologna e Brescia.
**F1** ✔ smoke test dello stack (§13.2).
**F2** ✔ `donor_id` dalla firma AVQ (§13.3), **ora nel Parquet**.
**F3** ✔ pannello dei marginali.
**F4** ✔ riferimento censuario dal constraint set.
**F5** ◧ mappa: quota, punti, navigazione, base cartografica.
**F6** ✔ fiducia istituzionale, a quattordici voci, con `n_eff` per variabile.
**F7** ✔ **nuclei familiari** (§4.9): ampiezza col rombo censuario, tipologia
dichiarata come modello, scheda di famiglia con firma e divari d'eta'.

**Undici comuni** ✔ due livelli, quattro tier, `build_bundle.py`. Il pannello
non e' stato toccato per adattarsi: si costruisce dal manifest.

**Pubblicazione** ✔ provvisoria (§15).

**Prossime:**

**F8 — le altre AVQ**, con la stessa disciplina: universo dichiarato, banda su
`n_eff` della variabile, riga di scomposizione compositiva. `BMI` e `BMIMIN`
vanno unite — stessa misura su due universi — e `BMIMIN` non e' nemmeno nel
set attuale, che il registro esclude di proposito. Non serve rigenerare: le
23 AVQ sono gia' nel Parquet.
**F9 — Confronta** fra citta'. L'atlante ne e' gia' meta' (§4.8).
**F10 — Metodo**: la pagina che rende l'app difendibile.
**F11 — grafica** e pubblicazione definitiva.

---

## 11. Questioni aperte

**Sul viewer:**

1. **Le altre nove AVQ** nel pannello, con la disciplina di §4.7: universo
   dichiarato, banda su `n_eff` della variabile, riga di scomposizione
   compositiva. `BMI` e `BMIMIN` vanno unite — sono la stessa misura su due
   universi. **Non serve rigenerare niente**: sono gia' nel Parquet.
2. **`nucleo` e `ruolo` stanno nel blocco A**, quindi ogni sessione paga
   0,22 MB anche senza aprire la pagina dei nuclei — il blocco dei filtri
   cresce del 33%. Accettabile oggi; se pesasse, andrebbero in un blocco
   proprio letto su richiesta, come le AVQ e la mappa.
3. **Il rombo dell'ampiezza compare solo senza filtro.** `rif_nuclei.json`
   ha le sezioni, quindi tecnicamente si potrebbe filtrare per zona — ma
   filtrando per eta' o istruzione i nuclei si **spezzano**, e confrontare
   mezze famiglie col censimento non ha senso. Oggi il rombo sparisce in
   entrambi i casi; distinguere i filtri spaziali dagli altri lo renderebbe
   disponibile dove e' lecito.
4. ~~Fonte delle medie nazionali AVQ 2024~~ — **risolta** il 2/8/2026, ma non
   trovandola: non esiste. Ricalcolate da `medie_nazionali.py` sui microdati,
   coincidono entro 0,045 con quelle cablate e ora coprono tutte e ventitre
   le variabili (§4.7, riferimento §2.2).
5. ~~`--pubblico` in `to_parquet.py`~~ — **risolto** il 15/8/2026, e non
   scrivendolo: il regime esisteva gia' in `gsp.individui`, mancava il
   collegamento. `to_parquet` chiama ora `esporta_pubblico` (§15).
6. ~~**Fonti comunali di zona** come *validazione esterna*: quali sono
   disponibili come livelli?~~ — **chiusa** il 2/8/2026 dal registro delle
   fonti di GSP, che le ha censite tutte e sei con il loro tier:

   | comune | tier | unita' | paesi | residuo | sesso | eta' |
   |---|---|---|---|---|---|---|
   | Parma | 3 | **1.320 sezioni** | 151 | — | si' | si' |
   | Bologna | 2 | 19 zone | 155 | **0%** | si' | no |
   | Forli' | 1 | 41 sub-quartieri | 42 | **16,5%** | si' | no |
   | Brescia | 1 | 33 quartieri | 8–33 per file | variabile | no | no |
   | Ravenna | 1 | 10 aree | ~40 | — | si' | no |
   | Reggio E. | 1 | 4 circoscrizioni | 25 | **6,1%** | no | no |

   Il **residuo** e' la quota di stranieri che finisce nel gruppo «altre
   nazionalita'» invece di essere nominata: e' la misura di quanta geografia
   la fonte osserva davvero contro quanta ne ricostruisce per differenza. Su
   Forli' e' un sesto. **Sono numeri da mostrare accanto al rombo**, perche'
   un rombo pieno da una fonte con il 16,5% di residuo non vale quanto uno
   da Bologna, che ha residuo zero e 155 paesi nominati contro i 119 che il
   censimento produce.

   Documentazione: `fonti/registro.yaml` in GSP e
   `note/fonti_e_pacchetto_v3.md`.
7. **Emilia-Romagna**: quanti capoluoghi, e la vista regionale entra o resta
   predisposta?

**Sulla pipeline**, tutte migrate al documento di riferimento:

| | dove |
|---|---|
| `CRONI` fra le opzionali, `FORZE_ARMATE`, `ISTRMi`=99, ICC, deff | §13.6 |
| 26 esclusioni α=0, blocco `background × origine_genitori`, MRE in `fit_cs.py` | §14 |
| permutazione di `istruzione`, assunzione (9), diagnostici su Bologna e Brescia | §15.4 |

**Su SimComm**: campionamento degli agenti per firma invece che per
individuo (§14 di questo documento).

## 12. Registro dei miglioramenti

### Fatti

| | effetto |
|---|---|
| colonne in tre blocchi per uso | Q5 da 2,297 a 0,915 MB |
| righe per `zona, sezione` | filtro di zona al 22% |
| `id` DELTA_BINARY_PACKED | 0,79 → <0,09 MB |
| AVQ grezze eliminate | blocco B 2,659 → 1,411 MB |
| `donor_id` dalla firma, nel Parquet | sblocca `n_eff` senza rilanciare la pipeline |
| `n_eff` di Kish invece dei distinti | fattore 2,8 |
| **`n_eff` per universo di variabile** | **fattore 2,1, in meglio** |
| z-score invece dell'errore relativo | il MRE per cella era tutto rumore |
| riferimento da `cs_K9C.json` | F4 senza fonti esterne |
| crossfilter che esclude la propria dimensione | il pannello non collassa |
| jitter deterministico | punti fermi, e quindi cliccabili |
| percorso del bundle risolto a runtime | stesso file in locale e online |
| due bande sovrapposte nel pannello fiducia | `n_eff` diventa visibile |
| dipendenza da GSP dichiarata invece che via `sys.path` | il build non si rompe in silenzio |
| coropleta invece dei dischi nell'atlante | 238 comuni leggibili invece di un groviglio |
| scala di rango invece che lineare | Bologna non schiaccia piu' 250 comuni nel primo 2% |
| geometrie dal dissolve delle sezioni | 302 KB, nessuna fonte esterna |
| marcatori demografici in `comuni.json` | la mappa colora la popolazione sintetica, non ISTAT |
| `allow_nan=False` in `build_indice` | il NaN falliva in scrittura invece di rompere il viewer |
| `bundle: false` nel registro | Milano fuori dal pubblicato, dichiarato nel riepilogo |

### Proposti

- **`--pubblico` in `to_parquet.py`** (§15);
- **base cartografica `.pmtiles`**: toglie l'unica dipendenza esterna. Qualche
  decina di MB per regione, **piu' di tutti i Parquet insieme** → host separato;
- **`FORZE_ARMATE`** nella lista AVQ;
- rimuovere `quinq` e `quartiere` dal Parquet. **`quartiere` verificato
  uno-a-uno con `zona`** il 4/8/2026: quattro e quattro a Modena, diciotto e
  diciotto a Bologna, coppie distinte pari al numero di zone. E' il nome di
  `zona`, e il manifest lo fornisce gia' come etichetta. Nessun individuo si
  sposta;
- `donor_anno` per ricostruire il *planned missing*;
- correggere `MRE att` in `verifica_vincoli.py` col fattore `√(2/π)`.
- **avviso nella mappa del comune per i 13 senza coordinate**: la collocazione
  per sezione c'e' (64, 32, 75 sezioni distinte su tre campioni), ma `lon` e'
  nullo — la tela resta vuota senza dire perche'. Causa a monte, da guardare:
  quasi tutti piacentini e parmensi, quindi un pattern nell'ANNCSU o
  nell'aggancio civici-sezioni, non un caso;
- **`deploy.py` scriva un'intestazione «GENERATO — non modificare qui»** in
  cima a `deploy/index.html`: mezza giornata persa il 2/9 modificando la copia
  invece del sorgente (`build/pannello_marginali.html`), e il primo deploy l'ha
  sovrascritta;
- **`serve_range.py` suggerisca `deploy/index.html`** invece dei prototipi in
  `build/`: i suggerimenti stampati all'avvio sono fermi a quando il pannello
  era l'unica cosa che esisteva.

### Scartati, col motivo

- **spezzare il blocco AVQ**: il pannello fiducia legge tutte le `PUNTIFI`
  insieme, quindi Q4 non era una query realistica;
- **AVQ in int8**: il dizionario e' gia' a 4 bit;
- **`donor_id` in int16 per risparmiare**: il dizionario stava gia' lavorando,
  il peso non cambia;
- **modo densita' nella mappa**: riproduce la densita' di popolazione;
- **geometrie per la mappa**: la griglia da `lon`/`lat` basta;
- **rigenerare le popolazioni** per i 3 record impossibili;
- **GitHub Pages per la prova**: avrebbe richiesto di rendere pubblico il repo.

---

## 13. Diario delle misure

### 13.1 Diagnostici sull'anello 3 → **riferimento §15**

Il seam quinquennale, lo scarto entro bin verso il giovane (dieci prove su
dieci) e l'incoerenza eta'–istruzione (2,64% e 2,74%) sono risultati sulla
pipeline e stanno nel documento di riferimento, §15 — insieme alla
ritrattazione di una discrepanza che si era rivelata rumore di campionamento.

Quel che ricade sul viewer: la pagina Metodo dovra' mostrarli, e la mappa del
residuo per sezione e' la resa naturale del primo (§4.6).
### 13.2 F1 — smoke test DuckDB-WASM

Sette misure su otto entro il 20% del modello di costo. **Q3/Q3N = 10,7%**,
**Q6/Q2 = 21,8%**.

### 13.3 F2 — `donor_id` dalla firma AVQ

Firme distinte contro donatori dichiarati: circa **un donatore su dieci ha un
gemello indistinguibile**, in tutti i pool. L'errore va nella direzione
prudente.

*Una versione precedente riportava «−418 in tutte e tre le citta' emiliane»:
era una **coincidenza di configurazione**, misurata su citta' che saturavano
il pool allo stesso modo (riferimento §13.3).*

**Scomposto il 2/8/2026.** Lo scarto somma due componenti, e ora sono
separate perche' `assign_avq.py` stampa i donatori effettivamente estratti:

| | pool | estratti | firme | saturaz. incompleta | collisioni |
|---|---|---|---|---|---|
| Brescia | 8.111 | 8.111 (**100%**) | 7.226 | **0** | 885 |
| Modena | 4.629 | 4.617 (99,7%) | 4.161 | 12 | 456 |
| Castenaso | 4.629 | 4.336 (93,7%) | 3.890 | **293** | 446 |

E le collisioni sono **localizzate**: 452 su 456 stanno nei donatori con
19–21 variabili mancanti su 23, cioe' i **minori**, ai quali le domande su
fiducia, salute percepita, fumo, benessere psicologico e antropometria non
vengono poste. Dove le variabili ci sono, le collisioni sono cinque su 4.107
donatori.

**Conseguenza per il viewer**: `donor_id` ricostruito dalla firma e' esatto
per gli adulti e inaffidabile per i minori. Va bene per `n_eff` calcolato
**per universo di variabile** (§13.6), che e' la forma che usiamo; non va
bene come identificatore individuale. La soluzione definitiva e' la colonna
`idx_don` scritta a monte da `assign_avq.py`, prevista per il prossimo ciclo
di rigenerazione.

**Perché la colonna sull'intera popolazione era rotta, e l'altra no**
(misurato il 2/8/2026, con `donor_id` scritto a monte da assign_avq.py).

Con l'identificatore vero, `n_eff` sull'intera popolazione quadruplica:
862 → 3.741 a Modena, 741 → 3.205 a Castenaso, 1.093 → 6.618 a Brescia. E
smette di essere erratico: Brescia sta al doppio degli altri due perché
attinge al pool lombardo (8.111 contro 4.629), rapporto 1,77 contro il
1,75 dei pool. Segue il pool regionale, esattamente come faceva già la
colonna sull'universo della variabile.

Sull'universo della variabile invece **non cambia nulla**: 3.220 → 3.227
su Modena, +0,2%, e i donatori distinti su PUNTIFI10 sono 4.010 con la
colonna contro 4.012 con la firma. Le collisioni stanno interamente fra i
minori, che l'universo 15+ esclude per costruzione: la contaminazione non
poteva arrivarci.

Quindi la raccomandazione di §13.3 — `n_eff` per variabile, sul suo
universo — non era solo più corretta statisticamente: era **immune al
difetto dell'identificatore**. Nessuna banda pubblicata era sbagliata.

### 13.4 Constraint set e stato del pool → **riferimento §14**

L'anatomia dei sedici blocchi, la distinzione fra cella *assente* e cella *a
zero*, le 26 coppie impossibili non vincolate e lo stato del pool
(`sd(z)` = 1,030, fattore di inflazione della varianza 1,06) sono risultati
sulla pipeline e stanno nel documento di riferimento, §14.

Quel che ricade sul viewer e' solo questo: **lo stato di verifica non puo'
appoggiarsi al MRE aggregato**, che media su centinaia di celle e nasconde
scarti per cella dell'ordine dell'1%. Il pannello usa lo scarto massimo sulla
distribuzione mostrata, calcolato dal vivo (§4.2).
### 13.5 F6 — la batteria della fiducia

**La corrispondenza viene dal codebook**; i dati sono il controllo e lo
passano su cinque ancore nazionali:

| | Modena | Italia |
|---|---|---|
| `PUNTIFI12` vigili del fuoco | 8,26 | 8,10 |
| `PUNTIFI3` forze dell'ordine | 6,71 | 6,70 |
| `VOTOUSL` ASL | 6,80 | 6,34 |
| `PUNTIFI10` governo comunale | 5,48 | 5,13 |
| `PUNTIFI8` governo regionale | 5,28 | 4,65 |

Tutte nel verso giusto, con Modena sopra la media nazionale. E `PUNTIFI4`
partiti politici e' **il minimo assoluto** a 3,40.

**Una voce manca.** Nel tracciato la batteria occupa dodici posizioni
consecutive (525–536) con la stessa scala e la stessa formulazione. Undici si
chiamano `PUNTIFI{n}`; **la dodicesima si chiama `FORZE_ARMATE`**, alla
posizione 534, ed e' sfuggita alla lista di `assign_avq.py`, che seleziona per
prefisso. La numerazione salta il 9 e l'11 perche' una delle due e' stata
pubblicata col nome dell'istituzione.

Nella popolazione la batteria e' quindi **incompleta di una voce su dodici**.
Non cambia niente per il pannello; cambia per un paper che dichiara cosa
contiene la popolazione sintetica.

> **Corollario di metodo**: una lista di variabili compilata su un prefisso e'
> fragile a un rinomino della fonte. Le altre liste della pipeline che
> funzionano per pattern meritano lo stesso controllo.

**Universi misurati** (Modena, per classe d'eta'):

- **universo 15 anni e piu'**: tutte le `PUNTIFI`, `MH`, `AMBIENTE`, `FIDUCIA`
  — zero nei primi due bin, ~0,98 dopo;
- **planned missing**: `PUNTIFI6`, `PUNTIFI7`, `PUNTIFI13` a **0,49 costante
  in ogni classe**. Una mancanza che non dipende da nulla dell'individuo e'
  per disegno: chieste in una annata su due;
- **filtro per esperienza**: `VOTOUSL` cresce con l'eta' (0,12 → 0,30). Non
  ignorabile (§2.2);
- **`BMI` e `BMIMIN` sono complementari** — la stessa misura su due universi,
  adulti e minori. Nel pannello vanno unite;
- **`SALUTE`** e' l'unica a 1,00 ovunque: chiesta davvero a tutti.

### 13.6 `n_eff` per universo di variabile

```
Modena, popolazione intera   n = 184.597   n_eff = 1.520   efficienza 0,36
Modena, PUNTIFI10 (15+)      n = 157.974   n_eff = 3.220   efficienza 0,80
                                           donatori 4.006   banda × 7,0
```

Il fattore 2,1 viene dalle firme dei minori, che collassano su quattro valori
e dominavano `Σm²` pur non partecipando alla variabile. Derivazione, limiti e
correzione per grappolo familiare: **riferimento §13.3**.

### 13.7 La scala v2 — 251 comuni (2 settembre 2026)

| misura | valore |
|---|---|
| comuni nel bundle | 251 (240 K6C + 11 K9C) |
| individui | 4.565.997 |
| bundle | 99,8 MB · **20,9 byte/individuo** |
| byte/individuo per fascia | <3k: 31,2 · 3-10k: 24,3 · 10-50k: 21,3 · >50k: 20,0 |
| costruzione | 474 s per 252 comuni |
| geometrie | 330 poligoni, 15.631 vertici, 302 KB |

L'overhead dei file piccoli esiste ma e' modesto (+55% sui microcomuni, 0,2 MB
in tutto): i metadati Parquet non si ammortizzano su 799 individui, ma la
scala regge senza interventi.

**Marcatori, primi valori** (aggregati dalla popolazione sintetica):

| comune | stranieri | eta' mediana | laureati 25+ |
|---|---:|---:|---:|
| Bologna | 15,2% | 47 | 36,9% |
| Brescia | 18,9% | 48 | 26,1% |
| Parma | 17,4% | 47 | 29,3% |
| Modena | 15,4% | 48 | 27,8% |
| Reggio nell'Emilia | 16,8% | 46 | 22,7% |

La gerarchia dei laureati riproduce quella universitaria della regione senza
esserci stata messa a mano: e' il tipo di conferma che una coropleta puo'
dare e una tabella no.

> **L'eta' mediana esce a numeri interi** (46, 47, 48): `eta_anni` e' intera e
> la mediana di una popolazione grande cade quasi sempre su un intero. Per una
> coropleta significa pochi gradini di colore — la media, o meglio l'indice di
> vecchiaia (65+/under-15), sarebbe piu' discriminante. Da valutare.

**13 comuni senza baricentro.** `lon`/`lat` nulli in Rottofreno, Pontenure,
Caorso, Ponte dell'Olio, Sarmato, Vernasca, Busseto, Fornovo di Taro, Soragna,
Polesine Zibello, Savignano sul Rubicone, Novafeltria, Voghiera: la
collocazione per sezione c'e', le coordinate no. `json.dump` scriveva `NaN`,
che non e' JSON valido, e il viewer moriva su `.json()` con un errore che
sembrava tutt'altro — l'indice intero rotto da 13 comuni su 251. Cura doppia:
la chiave non si scrive se il valore non e' finito, e `allow_nan=False` fa
fallire la scrittura invece di produrre un file che rompe il lettore.

## 14. Cosa significa per SimComm

**La diversita' psicologica effettiva di una popolazione di agenti e' quella
di alcune migliaia di donatori**, non dei suoi individui, e non cresce
prendendo una citta' piu' grande. Col numero corretto per universo, su una
variabile di fiducia sono ~3.200 a Modena.

**Il secondo ordine e' piu' insidioso.** Due agenti che condividono la firma
hanno profili **identici**, non simili: in una simulazione LLM le loro
risposte sono correlate per costruzione e non sono evidenza indipendente.

**Domanda di disegno sperimentale**: conviene campionare gli agenti **per
firma** invece che per individuo? Garantirebbe profili distinti al prezzo di
distorcere le quote demografiche — che sono cio' che il tier 1 esiste per
garantire. Va deciso e dichiarato nel paper. E va misurato: in una campagna
gia' eseguita, quante coppie di agenti condividevano la firma?

**E la diversità apparente è cresciuta senza che quella reale cambi.**
Un persona-prompt oggi porta nome, titolo di studio dettagliato, settore
e posizione professionale: un agente sembra molto più individuato di sei
mesi fa. Ma titolo e mestiere sono **derivazioni deterministiche** da
attributi già presenti, non informazione nuova — due agenti con la stessa
firma AVQ e lo stesso profilo demografico restano identici dove conta,
e ora si assomigliano meno in superficie. È un peggioramento del
problema, non un miglioramento: rende più difficile accorgersene.

---

## 15. Pubblicazione

### Il flusso, e dove si modifica cosa (2 settembre 2026)

`build/pannello_marginali.html` **e' il viewer**; `deploy/index.html` ne e'
una copia rinominata da `deploy.py`, insieme a `deploy/bundle/`. Modificare
la copia e' lavoro perso: il primo `deploy.py` la sovrascrive.
```
build/pannello_marginali.html          sorgente — QUI si modifica
        ↓ deploy.py
deploy/index.html + deploy/bundle/     copia di pubblicazione — generata
        ↓ wrangler pages deploy
animarium.pages.dev
```


Per provare la pubblicazione: `serve_range.py --dir deploy`, e la pagina e'
`localhost:8000/index.html`. Per lo sviluppo: `serve_range.py` dalla radice, e
la pagina e' `localhost:8000/deploy/index.html` — ma allora `trovaBundle()`
risolve su `deploy/bundle/`, che e' la copia dell'ultima pubblicazione e non i
dati di lavoro. Le due modalita' non si mescolano.

**Il tetto di Cloudflare Pages e' 25 MB per file.** Milano (27 MB) lo supera
ed e' esclusa con `bundle: false`. Il passaggio dei dati su R2 (§7) toglie il
limite e alleggerisce il deploy di 100 MB: e' la soluzione strutturale, non
urgente finche' il bundle sta sotto i limiti di Pages.

**Stato**: online su Cloudflare Pages, `animarium.pages.dev`.
Il sito nasce da una cartella, non da git: nessun ramo lo descrive.

Dal 2/8/2026 il progetto vive in `~/progetti/animarium` con repo proprio
(`github.com/mirko-degli-esposti/Animarium`), fuori da GSP. Prima era una
cartella **annidata dentro `gsp/` e ignorata dal suo `.gitignore`**: lo stato
peggiore, perche' `git status` in GSP non la vedeva e chi apriva la cartella
non capiva se fosse tracciata. La separazione e' deliberata — GSP genera,
Animarium mostra, e i due hanno cicli di vita diversi — ma richiedeva che la
dipendenza fosse **dichiarata** (§7.1), non ottenuta per posizione.

`bundle/` e `deploy/` restano generati e non versionati: 74 MB su 74,7 di
cartella, 28 file tracciati in tutto.

**Perche' non GitHub Pages**: su repo privati richiede un piano a pagamento, e
rendere pubblico il repo era una decisione da prendere con calma. Cloudflare
da cartella non lascia niente da ripulire, si spegne davvero, e consente un
accesso ristretto (Access, gratuito fino a 50 persone).

Il rovescio: **il deploy non e' versionato**.

**Cosa e' esposto**: `index.html`, `smoke.html` e il bundle **in regime
pubblico**. Chiunque abbia l'URL puo' scaricare `pop.parquet` — e questo
resta deliberato, ma dal 15/8/2026 il file che scarica non contiene piu'
indirizzi:

- **nessuna divulgazione statistica** — ANNCSU, microdati AVQ *public use* e
  tavole censuarie sono gia' pubblici, e la popolazione e' una ricombinazione
  di cose pubbliche;
- **il rischio e' di interpretazione**: qualcuno produce una mappa della
  sfiducia nel Comune via per via da un dataset che sulla sfiducia non ha
  *nessuna* informazione geografica. Su Caffaro non e' un'ipotesi di scuola;

### Il regime pubblico, applicato

Il banner del pannello dichiarava gia' che «l'assegnazione di un individuo
a un civico non porta informazione: il modello colloca le persone dentro
la sezione in modo arbitrario». Era l'argomento corretto, ma **il banner
non viaggia con il file**: `pop.parquet` e' servito staticamente e
chiunque puo' scaricarlo.

Dal 15/8/2026 il divario e' chiuso **nel dato** invece che
nell'avvertenza. `to_parquet.py` non legge piu' il CSV completo: chiede a
`gsp.individui.esporta_pubblico` la popolazione gia' proiettata nel regime
`pubblico`, e produce per **default** un Parquet che ha:

- **`lon` e `lat` sono un punto casuale dentro la sezione**, non il
  civico assegnato;
- **`via`, `civico` e `indirizzo_fonte` non ci sono**: la scheda
  individuo dice «Cittadella, sezione 034027001042» senza perdere nulla
  di analitico;
- **`quartiere` non c'e'**, essendo uno-a-uno con `zona` e gia' fornito
  come etichetta dal manifest;
- **`uid` non c'e'**: e' la chiave onomastica, e il viewer non mostra
  nomi.

**La randomizzazione non perde niente**, ed e' per questo che e' la
scelta giusta invece di un compromesso: l'assegnazione al civico era gia'
casuale dentro la sezione, quindi la coordinata non portava informazione
oltre a «abita in questa sezione». La mappa resta visivamente identica,
la densita' per sezione e' la stessa, e il file diventa **autoprotettivo**
— «il punto e' casuale dentro la sezione» e' una frase che non ammette
repliche, mentre «spostato di trenta metri» inviterebbe la domanda «e se
fossero venti?».

**La proiezione non e' fatta qui.** `to_parquet.py` chiama
`gsp.individui.esporta_pubblico`, che applica `REGIMI["pubblico"]` — lo
stesso punto in cui sono definiti `persona` e `narrativo`. Replicare le
regole nel viewer avrebbe prodotto due copie destinate a divergere in
silenzio, ed e' esattamente cio' che era gia' successo: fino al 15/8 il
piano di trattamento **descriveva** un regime che il bundle non applicava.
La correzione non e' stata riscrivere la regola ma **collegare il
percorso**.

Il seme della randomizzazione e' derivato dal codice del comune, non
passato: due bundle dello stesso comune escono identici, quindi resta
possibile distinguere «rigenerato uguale» da «rigenerato diverso».

**Misurato su Modena**: 100% dei punti resta dentro la propria sezione,
spostamento mediano **87 m**, p95 **308 m** — la scala di una sezione
urbana. Il file passa da 3,65 a 3,30 MB e le coordinate randomizzate si
comprimono come prima (`lon` 0,351 contro 0,349 MB): la protezione non
costa nulla.

`--completo` tiene tutto, e serve alle diagnosi locali. E' un'**opzione**,
non il default, perche' la scelta permissiva dev'essere un atto e non
un'omissione: `--drop-avq-raw` ha insegnato che un flag che vive in un
posto solo prima o poi si dimentica. Chi lo usa riceve un avviso a video
che quel file non va pubblicato.

I tre regimi — `pubblico`, `persona`, `narrativo` — sono definiti in
`gsp.individui` (§8 di `note/fonti_e_pacchetto_v6.md`). Il Parquet e' il
primo; il campione narrativo e i persona-prompt per un SIVE-like sono gli
altri due, e vivono in Python: **il nome non sta in nessun file**, e'
generato da `gsp.nomi` al momento del bisogno dalla chiave `uid`.

La popolazione completa con i civici veri resta in `data/`, dove serve
alla pipeline e a qualunque verifica.

`--pubblico` chiude il divario:

- **toglie `via` e `civico`** — la scheda individuo dice «Cittadella,
  sezione 036023001042» senza perdere nulla di analitico;
- **sostituisce `lon`/`lat` con un punto casuale dentro la sezione**.

La seconda **non perde niente**, ed e' la ragione per cui e' la scelta
giusta: l'assegnazione al civico e' gia' casuale dentro la sezione, quindi la
coordinata non porta informazione oltre a «abita in questa sezione». La
mappa resta visivamente identica, la densita' per sezione e' la stessa, e il
file diventa **autoprotettivo** — «il punto e' casuale dentro la sezione» e'
una frase che non ammette repliche, mentre «spostato di trenta metri» invita
la domanda «e se fossero venti?».

Nello stesso passaggio esce `quartiere`.

La popolazione completa con i civici veri resta in `data/`, dove serve alla
pipeline e a qualunque verifica.

`noindex, noarchive` nel `<head>`. **Spegnere il sito non ritira quello che e'
gia' stato scaricato.**

**Procedura**:

```
python build/deploy.py
npx wrangler pages deploy deploy/ --project-name animarium --branch main
```

I due comandi vanno **sempre in coppia**: `deploy.py` copia il bundle da
disco, quindi rigenerare i Parquet senza rifare `deploy.py` pubblicherebbe la
versione precedente.

**Cosa manca**: `--pubblico`, accesso ristretto, versionamento del deploy.

**Per arXiv la configurazione si rovescia**: codice pubblico e citabile, piu'
un bundle **degradato** di una citta' sola per riprodurre le figure, con i
dati completi su richiesta. Un referee ragionevole chiedera' di poter rifare
almeno una figura, e «il codice senza dati» non basta.


### Base cartografica: CARTO disattivato (26 agosto 2026)

Il selettore del fondo offriva due provider esterni, CARTO e
OpenStreetMap, con CARTO come default fino alla patch del 25/8 che ha
reso il fondo opt-in. Il 26/8, senza modifiche al nostro codice — il
deploy in produzione era fermo alle 10:32 dello stesso giorno — le tile
CARTO hanno iniziato a tornare come immagini di errore con la scritta
*API KEY REQUIRED*: il loro CDN ha smesso di servire richieste anonime.
OSM continua a funzionare.

L'opzione CARTO è **commentata nel markup** (entrambi i selettori,
mappa e atlante), non rimossa: il codice che costruisce l'URL delle
tile e l'attribuzione restano, così riattivarla è togliere due commenti
se la policy cambia o se si decide di gestire una chiave.

Il fatto vale più della patch: è la dimostrazione empirica
dell'argomento con cui il fondo era stato reso opt-in il giorno prima.
Un servizio esterno può smettere di rispondere senza preavviso, e con
il fondo attivo di default il sito si sarebbe presentato rotto a ogni
visitatore, per una ragione che non dipende da noi e su cui non
possiamo intervenire. La sostituzione progettata — un estratto PMTiles
servito dalla stessa origine del bundle (v1.1, `nota_pmtiles_v0.1`) —
non ha questo modo di fallire.


### Ritiro dell'AVQ dal rilascio pubblico (11 dicembre 2026)

Il bundle pubblico e il pannello non portano piu' le variabili AVQ
(anello 2: salute, fiducia, ambiente) ne' `donor_id`. La pipeline le
produce ancora; non escono piu' in regime pubblico.

**Perche'.** Le AVQ sono il solo pezzo del record copiato da un
rispondente vero, e comprendono salute percepita, cronicita', BMI, fumo.
La scheda le affiancava a sezione, eta' in anni, sesso, stato civile,
titolo, condizione e cittadinanza. La misura
(`note/misure/unicita_profili.py`, risultati in
`unicita_profili_20261211.txt`): dentro la sezione e' unico l'82% degli
individui sulla scheda intera, e ogni sezione ne contiene almeno uno. Il
dato sanitario e' casuale rispetto al residente, ma un'informazione
riferibile a una persona non deve essere vera per essere un dato
personale. «NON ESISTE» e la coordinata ridisegnata attenuano, non
eliminano.

**Una soglia sulla dimensione della sezione non bastava**: l'unicita' e'
al 99% nelle sezioni fino a 20 abitanti e ancora al 65% sopra i 500.

**Cosa e' cambiato.**
- la regola sta in `gsp.individui.REGIMI["pubblico"]` (per qualche ora,
  l'11/12, e' stata solo in `to_parquet.py`: due punti, quindi sanata).
  `to_parquet.py` ora VERIFICA che le AVQ non ci siano e si ferma se le
  trova. Tenerle e' un atto (`--con-avq`), come per le coordinate esatte.
- pannello (v8): via il pannello della fiducia, la sezione AVQ della
  scheda, la frase sulla fiducia nel governo comunale, l'indicatore
  `n/n_eff` dell'atlante. La classe D, che voleva dire «donato
  dall'indagine AVQ», ora dice «senza informazione sub-comunale»: resta
  per `paese` e `area` a tier 0.
- `medie_nazionali.json` non si copia piu' nel bundle.
- Verifica: 332 comuni, 4.699.241 individui, le colonne rimaste sono
  identiche bit a bit a quelle del bundle precedente. Il bundle passa da
  113 a 57 MB.

**Cosa NON e' cambiato, e resta aperto.**
- Il deposito Zenodo v2.1 (`10.5281/zenodo.24438118`) contiene le AVQ.
- Le vecchie pubblicazioni su Cloudflare Pages restano raggiungibili ai
  loro indirizzi `*.pages.dev` finche' non si cancellano dal pannello.
- `background` e `origine_genitori` sono nel file dei comuni articolati
  (K9C) e nella scheda. Non sono dati dell'art. 9 in senso stretto, ma
  sono vicini all'origine etnica.

**Sull'anello 1 nei comuni piccoli.** Tolte le AVQ, cio' che resta di
vero nel record e' gia' pubblicato da ISTAT (C1: sesso × eta' × stato
civile per comune; i conteggi di sezione), e il resto e' estratto a
caso. A livello di comune il profilo C1 e' unico per il 17,8% degli
individui sotto i 1.000 abitanti (21 comuni; il piu' piccolo ne ha 72) e
per lo 0,5% nel complesso. ISTAT diffonde i dati censuari anche sotto le
tre unita' per una norma che riguarda ISTAT (l. 205/2017, art. 1, c.
232, lett. c): la nota metodologica dei dati per sezione non dichiara
alcun trattamento di riservatezza. Quella copertura non passa a chi
riusa i dati; e' la domanda da portare al DPO di Ateneo.


### Nessuna risorsa da terzi (11 dicembre 2026)

DuckDB-WASM arrivava da cdn.jsdelivr.net: ogni visitatore contattava un
terzo che ne vedeva l'IP, senza avviso. Ora e' servito dal sito
(`build/vendor_duckdb.py`, `<sito>/duckdb/`). I due `.wasm` pesano 36 e
41 MB contro il limite di 25 MiB di Pages: viaggiano gzippati (7 e 8 MB)
e il pannello li decomprime con `DecompressionStream`. Verificato sul
sito pubblicato con un browser a cui era raggiungibile solo
animarium.it. Resta esterno, e spento finche' non lo si accende, il
fondo OpenStreetMap.

Il sito non ha cookie, statistiche, moduli ne' storage. L'informativa
privacy e' scritta in due lingue ma non pubblicata: mancano titolare e
contatto, e `deploy.py` la trattiene finche' ha i segnaposto.
