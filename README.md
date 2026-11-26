# 🛋️ NordicDecor – Enterprise Data Hub (Microsoft Fabric)

## 🎯 Project context

NordicDecor is a large (fictional) chain of furniture stores. The goal of this project is to modernise after-sales service tracking and to calculate, in real time, the **"blocked financial value"** tied up in customer returns, in order to improve cash management.

The project was built entirely on **Microsoft Fabric** and uses a dual architecture: **batch** processing for historical data, and **streaming** (second-by-second) processing for operational monitoring.

## 🗺️ Architecture overview

```mermaid
flowchart LR
    subgraph RT["⚡ Real-time path"]
        direction LR
        S1["Website clicks<br/>& delivery events"] --> ES["Eventstream"]
        ES --> EH[("Eventhouse<br/>KQL database")]
        EH --> RD["Real-Time<br/>Dashboard"]
    end
    subgraph BT["💾 Batch path – medallion lakehouse"]
        direction LR
        S2["Daily CSV files"] --> BR[("🥉 Bronze<br/>Files")]
        BR -- "PySpark<br/>cleansing" --> SV[("🥈 Silver<br/>Delta")]
        SV -- "PySpark<br/>star schema" --> GD[("🥇 Gold<br/>Delta")]
        GD --> PB["Semantic model<br/>+ Power BI report"]
    end
    PL{{"Data Pipeline<br/>on-success chain"}} -. "orchestrates" .-> BT
    RLS{{"Row-Level Security<br/>T-SQL"}} -. "filters per store" .-> GD
```

## 🏗️ 1. Real-time architecture (streaming)

**Goal:** give logistics a live monitor (continuous refresh) to follow deliveries and ongoing trips.

- **Ingestion (high velocity):** a Fabric **Eventstream** able to capture thousands of events per second.
- **Analytical storage:** events are routed to a **KQL database (Eventhouse)**.
- **Transformation & visualisation:** **Kusto Query Language (KQL)** with time windows (`bin()`) feeding a live **Real-Time Dashboard**.

📁 See the KQL code of the live monitor in [`/scripts`](scripts/04_monitoring_live.kql)

<img width="1717" height="1247" alt="Real-time dashboard" src="https://github.com/user-attachments/assets/1ea5a1cb-162a-43cc-8bbe-62602f8dcefe" />

<img width="1718" height="1282" alt="KQL query" src="https://github.com/user-attachments/assets/8cbf9a08-e4b7-4c5f-bf8a-7f2175a10750" />

## 💾 2. Batch architecture (medallion pattern)

**Goal:** clean and model the daily history for management reporting.

- **Bronze layer (ingestion):** flat `.csv` files land in a drop zone.
- **Silver layer (cleaned):** data cleansing with **PySpark** (null handling, deduplication, standardisation).
- **Gold layer (curated):** enrichment and **star-schema** modelling with PySpark, stored in **Delta Parquet** format.

📁 See the PySpark scripts in [`/scripts`](scripts)

## ⚙️ 3. Orchestration & automation (Data Factory)

Batch processing is orchestrated with **Fabric Data Pipelines**.
The pipeline is a DAG (directed acyclic graph): the Gold layer is only refreshed if the Silver step succeeds (**"on success" dependency**).

<img width="1720" height="1169" alt="Data pipeline" src="https://github.com/user-attachments/assets/3bf9a351-dddc-42f4-a520-ee79d61b7c9b" />

## 🔒 4. Governance & security (row-level security)

To meet production and confidentiality standards, **Row-Level Security (RLS)** is implemented in **T-SQL** directly on the **SQL analytics endpoint**.

**Result:** when a store manager opens the report, the database filters the rows at the source, so they only see the money blocked in their own store.

📁 See the RLS SQL code in [`/scripts`](scripts/03_securite_rls.sql)

<img width="1719" height="1112" alt="RLS code" src="https://github.com/user-attachments/assets/a6fea5d4-ce72-4147-80b4-7cf6d7580a30" />

## 🔄 5. CI/CD & source control

The Fabric development workspace is synchronised with this GitHub repository.
PySpark notebooks, KQL queries, semantic models and pipelines are versioned on the `main` branch.

<img width="1713" height="1143" alt="Git integration" src="https://github.com/user-attachments/assets/9b343e98-42d5-4991-b0b7-e00df4e16553" />

## 🧰 Tech stack

Microsoft Fabric · OneLake · Eventstream · Eventhouse (KQL) · PySpark · Delta Lake · Data Pipelines · T-SQL · Power BI · Git / GitHub
