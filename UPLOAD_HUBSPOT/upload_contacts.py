import pandas as pd
from pathlib import Path

from UPLOAD_HUBSPOT.hubspot_client import HubSpotClient


CONTACTS_FILE = Path("data/mock_data/contacts.csv")
COMPANY_MAPPING_FILE = Path("data/mock_data/company_id_mapping.csv")
OUTPUT_FILE = Path("data/mock_data/contact_id_mapping.csv")


def main():
    df_contacts = pd.read_csv(
        CONTACTS_FILE,
        dtype={
            "contact_id_mock": "Int64",
            "company_id_mock": "Int64",
            "phone": "string"
        }
    )

    df_company_mapping = pd.read_csv(
        COMPANY_MAPPING_FILE,
        dtype={
            "company_id_mock": "Int64",
            "hubspot_company_id": "string"
        }
    )

    mapping_columns = df_company_mapping[
        [
            "company_id_mock",
            "hubspot_company_id"
        ]
    ]

    df_ready = df_contacts.merge(
        mapping_columns,
        on="company_id_mock",
        how="left",
        validate="many_to_one"
    )

    contacts_without_company = df_ready[
        df_ready["hubspot_company_id"].isna()
    ]

    if not contacts_without_company.empty:
        print("ERROR: Hay contactos sin empresa válida en HubSpot.")
        print(contacts_without_company[["contact_id_mock", "email", "company_id_mock"]])
        return

    client = HubSpotClient()
    mappings = []

    try:
        for index, row in df_ready.iterrows():
            contact_data = row.to_dict()

            print(f"\nProcesando contacto {index + 1}/{len(df_ready)}")
            print(f"Mock ID: {contact_data.get('contact_id_mock')}")
            print(f"Email: {contact_data.get('email')}")
            print(f"HubSpot Company ID: {contact_data.get('hubspot_company_id')}")

            try:
                result = client.get_or_create_contact(
                    contact_data=contact_data,
                    hubspot_company_id=contact_data.get("hubspot_company_id")
                )

                hubspot_contact = result["contact"]
                status = result["status"]

                mappings.append({
                    "contact_id_mock": contact_data.get("contact_id_mock"),
                    "hubspot_contact_id": hubspot_contact.get("id"),
                    "email": contact_data.get("email"),
                    "company_id_mock": contact_data.get("company_id_mock"),
                    "hubspot_company_id": contact_data.get("hubspot_company_id"),
                    "status": status
                })

                if status == "created":
                    print("Contacto creado en HubSpot.")
                else:
                    print("Contacto ya existía en HubSpot.")

                print(f"HubSpot Contact ID: {hubspot_contact.get('id')}")
                print("Asociado con empresa correctamente.")

            except Exception as error:
                print("Error procesando este contacto.")
                print(error)

                mappings.append({
                    "contact_id_mock": contact_data.get("contact_id_mock"),
                    "hubspot_contact_id": None,
                    "email": contact_data.get("email"),
                    "company_id_mock": contact_data.get("company_id_mock"),
                    "hubspot_company_id": contact_data.get("hubspot_company_id"),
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