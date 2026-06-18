# Studio e sperimentazione del sistema NoSQL Apache Cassandra

## Descrizione

Questo repository contiene il materiale sviluppato per l'attività di Big Data relativo allo studio e alla sperimentazione del database NoSQL Apache Cassandra.

L'obiettivo principale è analizzare il comportamento del sistema rispetto ai concetti teorici trattati durante il corso, con particolare attenzione a:

* Tunable Consistency
* Fault Tolerance
* Teorema CAP
* Disponibilità e consistenza in presenza di guasti

---

## Struttura del repository

```text
repository/
│
├── docker/
│   └── docker_compose_consistency.yaml
│
├── schema/
│   └── init_consistency.cql
│
├── scripts/
│   └── consistency_test.py
│
├── results/
│   └── results.csv
│
└── README.md
```

---

## Requisiti

Software necessario:

* Docker Desktop
* Python 3.10 o superiore
* Apache Cassandra Docker Image

docker pull cassandra:latest -> per l'installazione di Cassandra in Docker.

Verificare l'installazione con:

```bash
docker --version
python --version
```

---

## Avvio del cluster Cassandra

Posizionarsi nella cartella principale del progetto ed eseguire:

```bash
docker compose -f docker/docker_compose_consistency.yaml up -d
```

Verificare che i container siano attivi:

```bash
docker ps
```

Controllare lo stato del cluster:

```bash
docker exec -it cassandra1 nodetool status
```

Attendere che tutti i nodi risultino nello stato:

```text
UN
```

(Up e Normal).

---

## Creazione del database

Creare keyspace e tabella tramite:

```bash
Get-Content .\schema\init_consistency.cql | docker exec -i cassandra1 cqlsh
```

Verificare la corretta creazione:

```bash
docker exec -it cassandra1 cqlsh
```

e successivamente:

```sql
DESCRIBE KEYSPACES;

USE experiment;

DESCRIBE TABLE sensor_data;
```

---

## Esecuzione degli esperimenti

Lo script Python esegue automaticamente:

* svuotamento della tabella;
* generazione delle query di inserimento;
* esecuzione del benchmark;
* salvataggio dei risultati in formato CSV.

### Cluster operativo

```bash
python .\scripts\consistency_test.py ONE all_nodes

python .\scripts\consistency_test.py QUORUM all_nodes

python .\scripts\consistency_test.py ALL all_nodes
```

### Simulazione di guasto

Arrestare un nodo:

```bash
docker stop cassandra2
```

Eseguire nuovamente i test:

```bash
python .\scripts\consistency_test.py ONE node_down

python .\scripts\consistency_test.py QUORUM node_down

python .\scripts\consistency_test.py ALL node_down
```

---

## Risultati

I risultati vengono salvati automaticamente nel file:

```text
results/results.csv
```

Per ogni esecuzione vengono registrati:

* timestamp
* scenario
* consistency level
* numero di inserimenti
* tempo di esecuzione
* throughput
* esito dell'operazione

---

## Arresto del cluster

Per fermare i container:

```bash
docker stop cassandra1 cassandra2 cassandra3
```

Per riavviarli:

```bash
docker start cassandra1 cassandra2 cassandra3
```
----------------------------------------------------------------------------------------
----------------------------------------------------------------------------------------
Analisi degli Indici: Storage Attached Indexing (SAI)
Descrizione

Questa seconda sperimentazione analizza il comportamento degli indici in Apache Cassandra 5.0, confrontando:

Nessun indice
Secondary Index (2i)
Storage Attached Index (SAI)

L'obiettivo è valutare:

supporto alle query su colonne non appartenenti alla partition key;
supporto alle query multi-colonna;
supporto alle query range;
impatto sullo spazio occupato dalle SSTable;
impatto sulle prestazioni di scrittura.
Struttura del repository
repository/
│
├── docker/
│   └── docker_compose_sai.yaml
│
├── schema/
│   └── init_sai.cql
│
├── profiles/
│   ├── sensor_noindex.yaml
│   ├── sensor_2i.yaml
│   └── sensor_sai.yaml
│
├── scripts/
│   ├── load_data.py
│   └── sai_benchmark.py
│
├── results/
│   ├── 2i_location.txt
│   ├── 2i_multi.txt
│   ├── 2i_range.txt
│   ├── sai_location.txt
│   ├── sai_multi.txt
│   ├── sai_range.txt
│   ├── counts.txt
│   └── tablestats.txt
│
└── README.md
Avvio del cluster

Posizionarsi nella cartella principale del progetto:

docker compose -f docker/docker_compose_sai.yaml up -d

Verificare che il nodo sia operativo:

docker exec cassandra1 nodetool status

Attendere che lo stato sia:

UN

(Up e Normal).

Creazione dello schema

Caricare lo schema Cassandra:

Get-Content .\schema\init_sai.cql | docker exec -i cassandra1 cqlsh

Verificare la corretta creazione:

docker exec -it cassandra1 cqlsh

e successivamente:

DESCRIBE KEYSPACE experiment;

DESCRIBE TABLE experiment.sensor_noindex;

DESCRIBE TABLE experiment.sensor_2i;

DESCRIBE TABLE experiment.sensor_sai;
Caricamento del dataset

Lo script load_data.py genera un dataset sintetico di 100.000 record e lo carica automaticamente nelle tre tabelle.

Esecuzione:

python .\scripts\load_data.py

Verifica:

docker exec cassandra1 cqlsh -e "SELECT COUNT(*) FROM experiment.sensor_noindex"

docker exec cassandra1 cqlsh -e "SELECT COUNT(*) FROM experiment.sensor_2i"

docker exec cassandra1 cqlsh -e "SELECT COUNT(*) FROM experiment.sensor_sai"

Ogni tabella deve contenere:

100000

record.

Esecuzione del benchmark

Lo script esegue automaticamente:

ricreazione dello schema;
caricamento del dataset;
benchmark delle query;
flush delle SSTable;
raccolta delle statistiche;
salvataggio dei risultati.

Esecuzione:

python .\scripts\sai_benchmark.py
Query testate
Uguaglianza su singola colonna
SELECT * FROM experiment.sensor_2i
WHERE location = 1;

SELECT * FROM experiment.sensor_sai
WHERE location = 1;
Query multi-colonna
SELECT * FROM experiment.sensor_2i
WHERE location = 1
AND sensor_type = 1;

SELECT * FROM experiment.sensor_sai
WHERE location = 1
AND sensor_type = 1;
Query range
SELECT * FROM experiment.sensor_2i
WHERE value > 80;

SELECT * FROM experiment.sensor_sai
WHERE value > 80;
Risultati prodotti

I risultati vengono salvati nella cartella:

results/

File generati:

2i_location.txt
sai_location.txt
2i_multi.txt
sai_multi.txt
2i_range.txt
sai_range.txt
counts.txt
tablestats.txt
Interpretazione dei risultati
Query singola colonna

Confronto tra Secondary Index e SAI per:

WHERE location = 1
Query multi-colonna

Confronto tra:

WHERE location = 1
AND sensor_type = 1

In Cassandra i Secondary Index tradizionali non supportano efficientemente questa tipologia di query e possono richiedere ALLOW FILTERING.

SAI supporta direttamente query con più predicati.

Query range

Confronto tra:

WHERE value > 80

Le query range rappresentano uno dei principali casi d'uso di SAI.

Statistiche delle SSTable

Lo script esegue automaticamente:

docker exec cassandra1 nodetool flush

e successivamente:

docker exec cassandra1 nodetool tablestats experiment

Le informazioni raccolte consentono di confrontare:

spazio occupato dalle SSTable;
numero di SSTable generate;
statistiche degli indici;
metriche specifiche SAI.
Arresto del cluster

Per fermare il container:

docker stop cassandra1

Per riavviarlo:

docker start cassandra1

Verificare sempre lo stato:

docker exec cassandra1 nodetool status

prima di eseguire nuovi benchmark.

Con questa sezione, se tra una settimana spegni tutto e riapri il repository, ti basta:

docker compose -f docker/docker_compose_sai.yaml up -d
python .\scripts\sai_benchmark.py

e l'intera sperimentazione viene ricreata automaticamente da zero.

## Autore

Samuel Bondavalli

Corso di Laurea Magistrale in Informatica.
