# 🛋️ NordicDecor – Enterprise Data Hub (Microsoft Fabric)

## 🎯 Project context

NordicDecor is a large (fictional) chain of furniture stores. The goal of this project is to modernise after-sales service tracking and to calculate every day the **"blocked financial value"**: the money tied up in customer returns that are not settled yet, in order to improve cash management.

The project was built entirely on **Microsoft Fabric** and uses a dual architecture: **batch** processing for the returns history, and **streaming** processing for live operational monitoring.

> **About the data:** the returns and parts data are fictional CSV files. The real-time path uses Fabric's **NYC Taxi sample stream** as a stand-in for delivery events, so the live tables keep the taxi column names (`tpep_pickup_datetime`, `fare_amount`…).

## 🗺️ Architecture overview

```mermaid
flowchart LR
    subgraph RT["⚡ Real-time path"]
        direction LR
        S1["Sample event stream<br/>(NYC Taxi, stand-in<br/>for deliveries)"] --> ES["Eventstream"]
        ES --> EH[("Eventhouse<br/>KQL database")]
        EH --> RD["Real-Time<br/>Dashboard"]
    end
    subgraph BT["💾 Batch path – medallion lakehouse"]
        direction LR
        S2["Daily CSV files"] --> BR[("🥉 Bronze<br/>Files")]
        BR -- "PySpark<br/>cleansing" --> SV[("🥈 Silver<br/>Delta")]
        SV -- "PySpark<br/>join & business metric" --> GD[("🥇 Gold<br/>Delta")]
        GD --> PB["Semantic model<br/>+ Power BI report"]
    end
    PL{{"Data Pipeline<br/>on-success chain"}} -. "orchestrates" .-> BT
    RLS{{"Row-Level Security<br/>T-SQL"}} -. "filters per store" .-> GD
```

## 🏗️ 1. Real-time architecture (streaming)

**Goal:** give logistics a live monitor (continuous refresh) to follow deliveries and ongoing trips.

- **Ingestion:** a Fabric **Eventstream** receives the event stream continuously.
- **Analytical storage:** events are routed to a **KQL database (Eventhouse)**.
- **Transformation & visualisation:** **Kusto Query Language (KQL)** with time windows (`bin()`) feeding a live **Real-Time Dashboard**.

📁 See the KQL code of the live monitor in [`/scripts`](scripts/04_monitoring_live.kql)

<img width="1717" height="1247" alt="Real-time dashboard" src="https://github.com/user-attachments/assets/1ea5a1cb-162a-43cc-8bbe-62602f8dcefe" />

<img width="1718" height="1282" alt="KQL query" src="https://github.com/user-attachments/assets/8cbf9a08-e4b7-4c5f-bf8a-7f2175a10750" />

## 💾 2. Batch architecture (medallion pattern)

**Goal:** clean and model the daily history for management reporting.

- **Bronze layer (ingestion):** flat `.csv` files land in a drop zone.
- **Silver layer (cleaned & typed):** **PySpark** enforces data types (dates, decimal prices), trims text, replaces missing part ids, and deduplicates on the business keys (`Id_Retour`, `ID_Piece`). A short quality report counts the rows with invalid dates or prices.
- **Gold layer (curated):** returns joined to the parts catalogue, with the `Valeur_Bloquee` metric (part price for returns still *En attente* / *En cours*, otherwise 0). Stored as a **Delta** table and served to Power BI in **Direct Lake** mode.

The notebooks live in `NB_01_Bronze_to_Silver.Notebook` and `NB_02_Silver_to_Gold.Notebook`; a plain copy of their code is in [`/scripts`](scripts).

## ⚙️ 3. Orchestration & automation (Data Factory)

Batch processing is orchestrated with **Fabric Data Pipelines**.
The pipeline is a DAG (directed acyclic graph): the Gold layer is only refreshed if the Silver step succeeds (**"on success" dependency**). Each notebook activity retries twice before the run is marked as failed. It is built to run once a day; in this dev workspace the schedule is switched off and runs are triggered manually, so the Fabric capacity can stay paused between sessions.

<img width="1720" height="1169" alt="Data pipeline" src="https://github.com/user-attachments/assets/3bf9a351-dddc-42f4-a520-ee79d61b7c9b" />

## 🔒 4. Governance & security (row-level security)

**Row-Level Security (RLS)** is implemented in **T-SQL** directly on the **SQL analytics endpoint**.

**Result:** when a store manager opens the report, the database filters the rows at the source, so they only see the money blocked in their own store.

📁 See the RLS SQL code in [`/scripts`](scripts/03_securite_rls.sql)

<img width="1719" height="1112" alt="RLS code" src="https://github.com/user-attachments/assets/a6fea5d4-ce72-4147-80b4-7cf6d7580a30" />

## 🔄 5. Source control (Git integration)

The Fabric workspace is synchronised with this GitHub repository through Fabric Git integration.
Notebooks, the pipeline, the Eventstream, the Eventhouse, the semantic model and the report are versioned on the `main` branch.

<img width="1713" height="1143" alt="Git integration" src="https://github.com/user-attachments/assets/9b343e98-42d5-4991-b0b7-e00df4e16553" />

## 🧰 Tech stack

Microsoft Fabric · OneLake · Eventstream · Eventhouse (KQL) · PySpark · Delta Lake · Data Pipelines · T-SQL · Power BI · Git / GitHub

## 🚧 Limitations & next steps

This is a learning project; these are the gaps I know about and what I would do next:

- **Full reloads:** every run overwrites Silver and Gold. Next: incremental loads with a Delta `MERGE`.
- **Data quality:** invalid rows are counted, not isolated. Next: send them to a quarantine table and alert on them.
- **Pipeline alerting:** each notebook activity retries twice (2-minute interval, 1-hour timeout), but there is no failure alert yet. Next: an Outlook or Teams activity on the failure path.
- **Deployment:** a single workspace synced to `main`. Next: a Fabric deployment pipeline (dev → test → prod).
- **Real-time source:** a sample stream, not real delivery events.

