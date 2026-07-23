from faker import Faker
import pandas as pd
import random
from pathlib import Path
import re
import unicodedata

fake = Faker("es_ES")

Faker.seed(42)
random.seed(42)

OUTPUT_DIR = Path("data/mock_data")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# =========================
# CATÁLOGOS
# =========================

industries = [
    "Tecnología",
    "Educación",
    "Salud",
    "Retail",
    "Finanzas",
    "Inmobiliaria",
    "Logística",
    "Marketing",
    "Turismo"
]

company_sizes = [
    "1-10",
    "11-50",
    "51-200",
    "201-500",
    "500+"
]

cities = [
    "Lima",
    "Arequipa",
    "Trujillo",
    "Chiclayo",
    "Piura",
    "Cusco",
    "Cajamarca"
]

job_titles = [
    "Gerente Comercial",
    "Jefe de TI",
    "Analista de Datos",
    "Coordinador de Marketing",
    "Administrador",
    "Supervisor de Ventas",
    "Asistente Comercial",
    "Gerente General"
]

lead_sources = [
    "LinkedIn Ads",
    "Web Form",
    "Referido",
    "Llamada en frío",
    "Evento",
    "WhatsApp",
    "Google Ads"
]

lifecycle_stages = [
    "lead",
    "marketingqualifiedlead",
    "salesqualifiedlead",
    "opportunity",
    "customer"
]

deal_stages = [
    "new",
    "qualified",
    "presentation_scheduled",
    "proposal_sent",
    "negotiation",
    "closed_won",
    "closed_lost"
]

deal_types = [
    "Implementación CRM",
    "Automatización de procesos",
    "Dashboard comercial",
    "Integración API",
    "Migración de datos",
    "Soporte TI",
    "Consultoría de datos"
]


# =========================
# FUNCIONES DE LIMPIEZA
# =========================

def normalize_text_for_domain(text: str) -> str:
    text = text.lower()
    text = text.replace("&", "y")

    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")

    text = re.sub(r"[^a-z0-9]", "", text)

    if not text:
        text = "empresa"

    return text


def create_valid_domain(company_name: str, used_domains: set) -> str:
    clean_name = normalize_text_for_domain(company_name)

    domain = f"{clean_name}.com"

    counter = 1
    while domain in used_domains:
        domain = f"{clean_name}{counter}.com"
        counter += 1

    used_domains.add(domain)

    return domain


def normalize_email_text(text: str) -> str:
    text = text.lower()

    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")

    text = re.sub(r"[^a-z0-9.]", "", text)

    return text


# =========================
# FUNCIONES GENERADORAS
# =========================

def generate_companies(total_companies: int = 30) -> pd.DataFrame:
    companies = []
    used_domains = set()

    for company_id in range(1, total_companies + 1):
        company_name = fake.company()
        company_domain = create_valid_domain(company_name, used_domains)

        company = {
            "company_id_mock": company_id,
            "company_name": company_name,
            "domain": company_domain,
            "industry": random.choice(industries),
            "city": random.choice(cities),
            "country": "Perú",
            "company_size": random.choice(company_sizes)
        }

        companies.append(company)

    return pd.DataFrame(companies)


def generate_contacts(df_companies: pd.DataFrame, total_contacts: int = 100) -> pd.DataFrame:
    contacts = []
    used_emails = set()

    for contact_id in range(1, total_contacts + 1):
        company = df_companies.sample(1).iloc[0]

        first_name = fake.first_name()
        last_name = fake.last_name()
        domain = company["domain"]

        email_base = normalize_email_text(f"{first_name}.{last_name}")
        email = f"{email_base}@{domain}"

        while email in used_emails:
            email = f"{email_base}{random.randint(1, 999)}@{domain}"

        used_emails.add(email)

        contact = {
            "contact_id_mock": contact_id,
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "phone": f"9{random.randint(10000000, 99999999)}",
            "job_title": random.choice(job_titles),
            "lead_source": random.choice(lead_sources),
            "lifecycle_stage": random.choice(lifecycle_stages),
            "company_id_mock": company["company_id_mock"]
        }

        contacts.append(contact)

    return pd.DataFrame(contacts)


def generate_deals(
    df_companies: pd.DataFrame,
    df_contacts: pd.DataFrame,
    total_deals: int = 80
) -> pd.DataFrame:
    deals = []

    for deal_id in range(1, total_deals + 1):
        contact = df_contacts.sample(1).iloc[0]

        company_id = contact["company_id_mock"]
        company = df_companies[df_companies["company_id_mock"] == company_id].iloc[0]

        deal_type = random.choice(deal_types)
        deal_stage = random.choice(deal_stages)

        created_at = fake.date_between(start_date="-120d", end_date="today")

        if deal_stage in ["closed_won", "closed_lost"]:
            close_date = fake.date_between(start_date=created_at, end_date="today")
        else:
            close_date = fake.date_between(start_date="today", end_date="+60d")

        deal = {
            "deal_id_mock": deal_id,
            "deal_name": f"{deal_type} - {company['company_name']}",
            "amount": random.randint(800, 15000),
            "currency": "PEN",
            "deal_stage": deal_stage,
            "deal_type": deal_type,
            "pipeline": "sales_pipeline",
            "contact_id_mock": contact["contact_id_mock"],
            "company_id_mock": company_id,
            "created_at": created_at,
            "close_date": close_date
        }

        deals.append(deal)

    return pd.DataFrame(deals)


# =========================
# VALIDACIÓN
# =========================

def validate_data(
    df_companies: pd.DataFrame,
    df_contacts: pd.DataFrame,
    df_deals: pd.DataFrame
) -> None:
    company_ids = set(df_companies["company_id_mock"])
    contact_ids = set(df_contacts["contact_id_mock"])

    invalid_contacts = df_contacts[~df_contacts["company_id_mock"].isin(company_ids)]
    invalid_deals_companies = df_deals[~df_deals["company_id_mock"].isin(company_ids)]
    invalid_deals_contacts = df_deals[~df_deals["contact_id_mock"].isin(contact_ids)]

    print("\nValidación de integridad:")

    if invalid_contacts.empty:
        print("OK: Todos los contactos tienen empresa válida.")
    else:
        print("ERROR: Hay contactos con empresa inexistente.")

    if invalid_deals_companies.empty:
        print("OK: Todos los deals tienen empresa válida.")
    else:
        print("ERROR: Hay deals con empresa inexistente.")

    if invalid_deals_contacts.empty:
        print("OK: Todos los deals tienen contacto válido.")
    else:
        print("ERROR: Hay deals con contacto inexistente.")


# =========================
# GUARDADO
# =========================

def save_csv(df: pd.DataFrame, filename: str) -> None:
    path = OUTPUT_DIR / filename
    df.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"Archivo creado: {path}")


# =========================
# FLUJO PRINCIPAL
# =========================

def main():
    df_companies = generate_companies(total_companies=30)
    df_contacts = generate_contacts(df_companies, total_contacts=100)
    df_deals = generate_deals(df_companies, df_contacts, total_deals=80)

    print("Empresas generadas:")
    print(df_companies.head())

    print("\nContactos generados:")
    print(df_contacts.head())

    print("\nDeals generados:")
    print(df_deals.head())

    print("\nContactos por empresa:")
    print(df_contacts["company_id_mock"].value_counts().head())

    print("\nDeals por etapa:")
    print(df_deals["deal_stage"].value_counts())

    validate_data(df_companies, df_contacts, df_deals)

    save_csv(df_companies, "companies.csv")
    save_csv(df_contacts, "contacts.csv")
    save_csv(df_deals, "deals.csv")


if __name__ == "__main__":
    main()