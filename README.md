# HubSpot CRM Data Upload and Fabric Analytics

This project creates a small, relational mock CRM dataset, uploads it to HubSpot, and provides a workspace for the Microsoft Fabric analytics layer.

<img src="HUBSPOT_ETL_PIPELINE/images/Pyspark.png" alt="Project architecture" width="800">

The local upload scripts are the source of truth for creating sample CRM records. The Fabric notebooks consume the resulting HubSpot data for ingestion, transformation, and analysis; they do not create the same CRM records again.

## Scope

This README documents the following components:

- `UPLOAD_HUBSPOT/` — local Python scripts that generate mock data and load it into HubSpot.

<img src="HUBSPOT_ETL_PIPELINE/images/Companiesh.png" alt="HubSpot companies" width="500">

<img src="HUBSPOT_ETL_PIPELINE/images/Contactsh.png" alt="HubSpot contacts" width="500">

<img src="HUBSPOT_ETL_PIPELINE/images/Dealh.png" alt="HubSpot deals" width="500">

- `Fabric_code/` — the Microsoft Fabric notebook structure.

<img src="HUBSPOT_ETL_PIPELINE/images/Note_semantic.png" alt="Fabric semantic model" width="500">

## Workflow

```text
Generate mock CSV files
        |
        v
Upload companies to HubSpot
        |
        v
Upload and associate contacts
        |
        v
Upload and associate deals
        |
        v
HubSpot CRM data --> Fabric ingestion --> transformation --> analytics
```

<img src="HUBSPOT_ETL_PIPELINE/images/Mockdata.png" alt="Mock data" width="500">

<img src="HUBSPOT_ETL_PIPELINE/images/Workspacefabric.png" alt="Microsoft Fabric workspace" width="1000">

## Prerequisites

- Python 3.10 or later
- A HubSpot private-app access token with permissions to create and read companies, contacts, and deals
- Microsoft Fabric access for the medallion architecture and notebook layer

Install the local Python dependencies:

```bash
pip install pandas Faker requests python-dotenv
```

Create a `.env` file in the repository root:

```env
HUBSPOT_ACCESS_TOKEN=your_hubspot_private_app_token
```

Keep this file private. It is already excluded by `.gitignore`.

## Local HubSpot upload

Run all commands from the repository root.

### 1. Generate mock data

```bash
python UPLOAD_HUBSPOT/generate_mock_data.py
```

The script creates UTF-8 CSV files in `data/mock_data/`:

- `companies.csv` — 30 mock companies.
- `contacts.csv` — 100 mock contacts, each linked to a mock company.
- `deals.csv` — 80 mock deals, each linked to a mock company and contact.

It also validates that the generated company, contact, and deal relationships are internally consistent.

### 2. Upload companies

```bash
python -m UPLOAD_HUBSPOT.upload_companies
```

Companies are matched by domain before creation, which helps avoid duplicates on reruns. The result is saved as `data/mock_data/company_id_mapping.csv`, mapping local mock IDs to HubSpot company IDs.

### 3. Upload contacts

```bash
python -m UPLOAD_HUBSPOT.upload_contacts
```

Contacts are matched by email, created if needed, and associated with their HubSpot company. The script requires the company mapping from the previous step and writes `data/mock_data/contact_id_mapping.csv`.

### 4. Upload deals

```bash
python -m UPLOAD_HUBSPOT.upload_deals
```

Deals are matched by their generated name, created if needed, then associated with both their company and contact. The script requires the company and contact mappings and writes `data/mock_data/deal_id_mapping.csv`.

## HubSpot mapping behavior

The upload client translates local values to HubSpot-compatible values:

- Company industries are converted to HubSpot industry values.
- Mock deal stages are mapped to the default HubSpot deal pipeline stages.
- Deal close dates are formatted for the HubSpot API.
- Empty values are removed from deal payloads.

Use the following helper script to inspect the deal pipelines and stage IDs available in the connected HubSpot account:

```bash
python -m UPLOAD_HUBSPOT.inspect_deal_pipelines
```

## Microsoft Fabric notebooks

`Fabric_code/` separates the Microsoft Fabric workflow into ingestion, transformation, and analytics notebooks.

| File | Intended responsibility |
| --- | --- |
| `Ingest.py` | Reserved for HubSpot CRM ingestion into the Fabric lakehouse Bronze layer. |
| `Transform.py` | Reads Bronze JSON files, flattens CRM properties and associations, and creates Silver tables. |
| `Analytics.py` | Creates Gold fact and dimension tables, plus a monthly performance report. |

At the end of the pipeline, a Power BI report can be created using Gold-layer tables such as `Fact_ventas`.

<img src="HUBSPOT_ETL_PIPELINE/images/DASHBOARD.png" alt="Power BI dashboard" width="800">

## Execution order

1. Generate the mock CSV files locally.
2. Upload companies, contacts, and deals to HubSpot in that order.
3. Run the Fabric ingestion notebook to retrieve HubSpot CRM data.
4. Run the transformation and analytics notebooks.

## Project structure

```text
UPLOAD_HUBSPOT/
  generate_mock_data.py       # Generates companies, contacts, and deals CSV files
  hubspot_client.py           # HubSpot API client and entity associations
  upload_companies.py         # Uploads companies and creates ID mappings
  upload_contacts.py          # Uploads contacts and associates them with companies
  upload_deals.py             # Uploads deals and associates them with companies and contacts
  inspect_deal_pipelines.py   # Lists available HubSpot deal pipelines and stages

Fabric_code/
  Ingest.py                   # Reserved Fabric ingestion notebook
  Transform.py                # Bronze-to-Silver transformation notebook
  Analytics.py                # Gold analytics notebook
```
