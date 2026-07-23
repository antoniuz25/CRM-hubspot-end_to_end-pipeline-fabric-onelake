import pandas as pd
from pathlib import Path

from UPLOAD_HUBSPOT.hubspot_client import HubSpotClient


DEALS_FILE = Path("data/mock_data/deals.csv")
COMPANY_MAPPING_FILE = Path("data/mock_data/company_id_mapping.csv")
CONTACT_MAPPING_FILE = Path("data/mock_data/contact_id_mapping.csv")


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

    df_ready = df_deals.merge(
        df_company_mapping[["company_id_mock", "hubspot_company_id"]],
        on="company_id_mock",
        how="left",
        validate="many_to_one"
    )

    df_ready = df_ready.merge(
        df_contact_mapping[["contact_id_mock", "hubspot_contact_id"]],
        on="contact_id_mock",
        how="left",
        validate="many_to_one"
    )

    deals_without_company = df_ready[df_ready["hubspot_company_id"].isna()]
    deals_without_contact = df_ready[df_ready["hubspot_contact_id"].isna()]

    if not deals_without_company.empty:
        raise ValueError("Hay deals sin empresa de HubSpot.")

    if not deals_without_contact.empty:
        raise ValueError("Hay deals sin contacto de HubSpot.")

    first_deal = df_ready.iloc[0].to_dict()

    print("Deal que se enviará:")
    print("Mock ID:", first_deal["deal_id_mock"])
    print("Nombre:", first_deal["deal_name"])
    print("Monto:", first_deal["amount"])
    print("Stage mock:", first_deal["deal_stage"])
    print("HubSpot Company ID:", first_deal["hubspot_company_id"])
    print("HubSpot Contact ID:", first_deal["hubspot_contact_id"])

    client = HubSpotClient()

    try:
        result = client.get_or_create_deal(
            deal_data=first_deal,
            hubspot_company_id=first_deal["hubspot_company_id"],
            hubspot_contact_id=first_deal["hubspot_contact_id"]
        )

        hubspot_deal = result["deal"]

        print("\nProceso correcto:")
        print("Estado:", result["status"])
        print("HubSpot Deal ID:", hubspot_deal["id"])
        print("Nombre:", hubspot_deal["properties"]["dealname"])
        print("Deal asociado con empresa y contacto.")

    finally:
        client.close()


if __name__ == "__main__":
    main()