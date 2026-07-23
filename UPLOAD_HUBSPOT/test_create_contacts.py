import pandas as pd
from pathlib import Path

from UPLOAD_HUBSPOT.hubspot_client import HubSpotClient


CONTACTS_FILE = Path("data/mock_data/contacts.csv")
COMPANY_MAPPING_FILE = Path(
    "data/mock_data/company_id_mapping.csv"
)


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

    # Solo necesitamos estas columnas del mapping.
    mapping_columns = df_company_mapping[
        [
            "company_id_mock",
            "hubspot_company_id"
        ]
    ]

    # Equivalente a un JOIN entre contactos y empresas.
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
        raise ValueError(
            "Hay contactos cuya empresa no tiene HubSpot ID."
        )

    first_contact = df_ready.iloc[0].to_dict()

    print("Contacto que se enviará:")
    print("Mock ID:", first_contact["contact_id_mock"])
    print("Nombre:", first_contact["first_name"])
    print("Email:", first_contact["email"])
    print(
        "HubSpot Company ID:",
        first_contact["hubspot_company_id"]
    )

    client = HubSpotClient()

    try:
        result = client.get_or_create_contact(
            contact_data=first_contact,
            hubspot_company_id=first_contact[
                "hubspot_company_id"
            ]
        )

        hubspot_contact = result["contact"]

        print("\nProceso correcto:")
        print("Estado:", result["status"])
        print("HubSpot Contact ID:", hubspot_contact["id"])
        print(
            "Email:",
            hubspot_contact["properties"]["email"]
        )
        print("Contacto asociado con su empresa.")

    finally:
        client.close()


if __name__ == "__main__":
    main()