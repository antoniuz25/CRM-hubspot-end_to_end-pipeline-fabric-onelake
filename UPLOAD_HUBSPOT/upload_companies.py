import pandas as pd
from pathlib import Path
from UPLOAD_HUBSPOT.hubspot_client import HubSpotClient


INPUT_FILE = Path("data/mock_data/companies.csv")
OUTPUT_FILE = Path("data/mock_data/company_id_mapping.csv")


def main():
    df_companies = pd.read_csv(INPUT_FILE)

    client = HubSpotClient()
    mappings = []

    try:
        for index, row in df_companies.iterrows():
            company_data = row.to_dict()

            print(f"\nProcesando empresa {index + 1}/{len(df_companies)}")
            print(f"Mock ID: {company_data.get('company_id_mock')}")
            print(f"Nombre: {company_data.get('company_name')}")
            print(f"Dominio: {company_data.get('domain')}")

            try:
                result = client.get_or_create_company(company_data)

                hubspot_company = result["company"]
                status = result["status"]

                mappings.append({
                    "company_id_mock": company_data.get("company_id_mock"),
                    "hubspot_company_id": hubspot_company.get("id"),
                    "company_name": company_data.get("company_name"),
                    "domain": company_data.get("domain"),
                    "status": status
                })

                if status == "created":
                    print("Creada en HubSpot.")
                else:
                    print("Ya existía en HubSpot. No se duplicó.")

                print(f"HubSpot ID: {hubspot_company.get('id')}")

            except Exception as error:
                print("Error procesando esta empresa.")
                print(error)

                mappings.append({
                    "company_id_mock": company_data.get("company_id_mock"),
                    "hubspot_company_id": None,
                    "company_name": company_data.get("company_name"),
                    "domain": company_data.get("domain"),
                    "status": "error"
                })

        df_mapping = pd.DataFrame(mappings)
        df_mapping.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")

        print("\nProceso terminado.")
        print(f"Archivo mapping creado: {OUTPUT_FILE}")

    finally:
        client.close()


if __name__ == "__main__":
    main()