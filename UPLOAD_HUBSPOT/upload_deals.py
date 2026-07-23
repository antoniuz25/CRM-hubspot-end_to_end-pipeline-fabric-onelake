import pandas as pd
from pathlib import Path

from UPLOAD_HUBSPOT.hubspot_client import HubSpotClient


DEALS_FILE = Path("data/mock_data/deals.csv")
COMPANY_MAPPING_FILE = Path("data/mock_data/company_id_mapping.csv")
CONTACT_MAPPING_FILE = Path("data/mock_data/contact_id_mapping.csv")
OUTPUT_FILE = Path("data/mock_data/deal_id_mapping.csv")


def main():
    df_deals = pd.read_csv(
        DEALS_FILE,
        dtype={
            "deal_id_mock": "Int64",
            "company_id_mock": "Int64",
            "contact_id_mock": "Int64"
        }
    )

    df_company_mapping = pd.read_csv(
        COMPANY_MAPPING_FILE,
        dtype={
            "company_id_mock": "Int64",
            "hubspot_company_id": "string"
        }
    )

    df_contact_mapping = pd.read_csv(
        CONTACT_MAPPING_FILE,
        dtype={
            "contact_id_mock": "Int64",
            "hubspot_contact_id": "string"
        }
    )

    # Solo usamos las columnas necesarias de cada mapping
    df_company_mapping = df_company_mapping[
        ["company_id_mock", "hubspot_company_id"]
    ]

    df_contact_mapping = df_contact_mapping[
        ["contact_id_mock", "hubspot_contact_id"]
    ]

    # JOIN 1: deals con empresas
    df_ready = df_deals.merge(
        df_company_mapping,
        on="company_id_mock",
        how="left",
        validate="many_to_one"
    )

    # JOIN 2: deals con contactos
    df_ready = df_ready.merge(
        df_contact_mapping,
        on="contact_id_mock",
        how="left",
        validate="many_to_one"
    )

    # Validación: ningún deal debe quedar sin empresa
    deals_without_company = df_ready[
        df_ready["hubspot_company_id"].isna()
    ]

    # Validación: ningún deal debe quedar sin contacto
    deals_without_contact = df_ready[
        df_ready["hubspot_contact_id"].isna()
    ]

    if not deals_without_company.empty:
        print("ERROR: Hay deals sin empresa válida en HubSpot.")
        print(
            deals_without_company[
                ["deal_id_mock", "deal_name", "company_id_mock"]
            ]
        )
        return

    if not deals_without_contact.empty:
        print("ERROR: Hay deals sin contacto válido en HubSpot.")
        print(
            deals_without_contact[
                ["deal_id_mock", "deal_name", "contact_id_mock"]
            ]
        )
        return

    client = HubSpotClient()
    mappings = []

    try:
        for index, row in df_ready.iterrows():
            deal_data = row.to_dict()

            print(f"\nProcesando deal {index + 1}/{len(df_ready)}")
            print(f"Mock ID: {deal_data.get('deal_id_mock')}")
            print(f"Nombre: {deal_data.get('deal_name')}")
            print(f"Monto: {deal_data.get('amount')}")
            print(f"Stage mock: {deal_data.get('deal_stage')}")
            print(f"HubSpot Company ID: {deal_data.get('hubspot_company_id')}")
            print(f"HubSpot Contact ID: {deal_data.get('hubspot_contact_id')}")

            try:
                result = client.get_or_create_deal(
                    deal_data=deal_data,
                    hubspot_company_id=deal_data.get("hubspot_company_id"),
                    hubspot_contact_id=deal_data.get("hubspot_contact_id")
                )

                hubspot_deal = result["deal"]
                status = result["status"]

                mappings.append({
                    "deal_id_mock": deal_data.get("deal_id_mock"),
                    "hubspot_deal_id": hubspot_deal.get("id"),
                    "deal_name": deal_data.get("deal_name"),
                    "company_id_mock": deal_data.get("company_id_mock"),
                    "contact_id_mock": deal_data.get("contact_id_mock"),
                    "hubspot_company_id": deal_data.get("hubspot_company_id"),
                    "hubspot_contact_id": deal_data.get("hubspot_contact_id"),
                    "status": status
                })

                if status == "created":
                    print("Deal creado en HubSpot.")
                else:
                    print("Deal ya existía en HubSpot.")

                print(f"HubSpot Deal ID: {hubspot_deal.get('id')}")
                print("Asociado con empresa y contacto correctamente.")

            except Exception as error:
                print("Error procesando este deal.")
                print(error)

                mappings.append({
                    "deal_id_mock": deal_data.get("deal_id_mock"),
                    "hubspot_deal_id": None,
                    "deal_name": deal_data.get("deal_name"),
                    "company_id_mock": deal_data.get("company_id_mock"),
                    "contact_id_mock": deal_data.get("contact_id_mock"),
                    "hubspot_company_id": deal_data.get("hubspot_company_id"),
                    "hubspot_contact_id": deal_data.get("hubspot_contact_id"),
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