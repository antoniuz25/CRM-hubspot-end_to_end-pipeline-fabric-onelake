import os
import requests
from dotenv import load_dotenv

load_dotenv()

HUBSPOT_INDUSTRY_MAP = {
        "Tecnología": "INFORMATION_TECHNOLOGY_AND_SERVICES",
        "Tecnologia": "INFORMATION_TECHNOLOGY_AND_SERVICES",
        "Educación": "EDUCATION_MANAGEMENT",
        "Educacion": "EDUCATION_MANAGEMENT",
        "Salud": "HOSPITAL_HEALTH_CARE",
        "Retail": "RETAIL",
        "Finanzas": "FINANCIAL_SERVICES",
        "Inmobiliaria": "REAL_ESTATE",
        "Logística": "LOGISTICS_AND_SUPPLY_CHAIN",
        "Logistica": "LOGISTICS_AND_SUPPLY_CHAIN",
        "Marketing": "MARKETING_AND_ADVERTISING",
        "Turismo": "LEISURE_TRAVEL_TOURISM"
        }
DEAL_STAGE_MAP = {
    "new": "appointmentscheduled",
    "qualified": "qualifiedtobuy",
    "presentation_scheduled": "presentationscheduled",
    "proposal_sent": "contractsent",
    "negotiation": "decisionmakerboughtin",
    "closed_won": "closedwon",
    "closed_lost": "closedlost"
}
def map_industry_to_hubspot(industry: str) -> str:
    industry = str(industry).strip()

    if industry not in HUBSPOT_INDUSTRY_MAP:
        raise ValueError(f"Industria no mapeada para HubSpot: {industry}")

    return HUBSPOT_INDUSTRY_MAP[industry]




class HubSpotClient:

    
    def __init__(self):
        self.base_url = "https://api.hubapi.com"
        self.token = os.getenv("HUBSPOT_ACCESS_TOKEN")

        if not self.token:
            raise ValueError("No se encontró HUBSPOT_ACCESS_TOKEN en el archivo .env")

        
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        })
        

    def create_company(self, company_data: dict) -> dict:
        url = f"{self.base_url}/crm/v3/objects/companies"
        
        industry_real=map_industry_to_hubspot(company_data["industry"])

        payload = {
            "properties": {
                "name": company_data.get("company_name"),
                "domain": company_data.get("domain"),
                "industry":industry_real,
                "city": company_data.get("city"),
                "country": company_data.get("country")
            }
        }

        
        response = self.session.post(url, json=payload)

        if response.status_code not in[200,201]:
        
            raise Exception(f"Error creando empresa: {response.status_code} - {response.text}")

        return response.json()
    
    def find_company_by_domain(self ,domain:str):
        url=f"{self.base_url}/crm/v3/objects/companies/search"
        
        payload ={
            "filterGroups":[
                {
                    "filters":[
                        {
                            "propertyName":"domain",
                            "operator":"EQ",
                            "value":domain
                        }
                    ]
                    
                }
            ],
            "properties":["name","domain","industry","city","country"],
            "limit":1
        }
        response=self.session.post(url,json=payload)
        if response.status_code not in [200,201]:
            raise Exception(f"Error en la busqueda de empresa:{response.status_code}-{response.text}")
        results= response.json().get("results",[])
        if len(results)==0:
            return None
        return results[0]
    def get_or_create_company(self,company_data:dict)-> dict:
        domain=company_data.get("domain")
        if domain :
            existing_company=self.find_company_by_domain(domain)
            if existing_company:
                return{
                    "status":"existing",
                    "company":existing_company
                }
        created_company=self.create_company(company_data)
        return{
            "status":"created",
            "company":created_company
        }
    def find_contact_by_email(self, email: str):
        url = f"{self.base_url}/crm/v3/objects/contacts/search"

        payload = {
            "filterGroups": [
                {
                    "filters": [
                        {
                            "propertyName": "email",
                            "operator": "EQ",
                            "value": email
                        }
                    ]
                }
            ],
            "properties": [
                "email",
                "firstname",
                "lastname",
                "phone",
                "jobtitle",
                "lifecyclestage"
            ],
            "limit": 1
        }

        response = self.session.post(url, json=payload)

        if response.status_code not in [200, 201]:
            raise Exception(
                f"Error buscando contacto: "
                f"{response.status_code} - {response.text}"
            )

        results = response.json().get("results", [])

        if len(results) == 0:
            return None

        return results[0]
    def create_contact(self, contact_data: dict) -> dict:
        url = f"{self.base_url}/crm/v3/objects/contacts"

        properties = {
            "email": contact_data.get("email"),
            "firstname": contact_data.get("first_name"),
            "lastname": contact_data.get("last_name"),
            "phone": str(contact_data.get("phone")),
            "jobtitle": contact_data.get("job_title"),
            "lifecyclestage": contact_data.get("lifecycle_stage")
        }

        properties = {
            key: value
            for key, value in properties.items()
            if value is not None and str(value).strip() != ""
        }

        payload = {
            "properties": properties
        }

        response = self.session.post(url, json=payload)

        if response.status_code not in [200, 201]:
            raise Exception(
                f"Error creando contacto: "
                f"{response.status_code} - {response.text}"
            )

        return response.json()
    def associate_contact_to_company(
        self,
        contact_id: str,
        company_id: str
    ) -> None:

        url = (
            f"{self.base_url}/crm/v4/objects/contact/"
            f"{contact_id}/associations/default/company/{company_id}"
        )

        response = self.session.put(url)

        if response.status_code not in [200, 201, 204]:
            raise Exception(
                f"Error asociando contacto con empresa: "
                f"{response.status_code} - {response.text}"
            )
    def get_or_create_contact(
        self,
        contact_data: dict,
        hubspot_company_id: str
    ) -> dict:

        email = contact_data.get("email")

        if not email:
            raise ValueError("El contacto no tiene email.")

        existing_contact = self.find_contact_by_email(email)

        if existing_contact:
            contact = existing_contact
            status = "existing"
        else:
            contact = self.create_contact(contact_data)
            status = "created"

        self.associate_contact_to_company(
            contact_id=str(contact["id"]),
            company_id=str(hubspot_company_id)
        )

        return {
            "status": status,
            "contact": contact
        }
    def get_deal_pipelines(self) -> dict:
        url = f"{self.base_url}/crm/v3/pipelines/deals"

        response = self.session.get(url)

        if response.status_code not in [200, 201]:
            raise Exception(
                f"Error obteniendo pipelines de deals: "
                f"{response.status_code} - {response.text}"
            )

        return response.json()
    def is_empty_value(self, value) -> bool:
        if value is None:
            return True

        if str(value).strip() == "":
            return True

        if str(value).lower() == "nan":
            return True

        return False


    def clean_properties(self, properties: dict) -> dict:
        clean_data = {}

        for key, value in properties.items():
            if not self.is_empty_value(value):
                clean_data[key] = value

        return clean_data


    def format_date_for_hubspot(self, value):
        if self.is_empty_value(value):
            return None

        value = str(value).strip()

        # Si viene como 2026-06-20, lo convertimos a datetime ISO.
        if len(value) == 10:
            return f"{value}T00:00:00.000Z"

        return value


    def map_deal_stage_to_hubspot(self, deal_stage: str) -> str:
        deal_stage = str(deal_stage).strip()

        if deal_stage not in DEAL_STAGE_MAP:
            raise ValueError(f"Deal stage no mapeado para HubSpot: {deal_stage}")

        return DEAL_STAGE_MAP[deal_stage]
    def find_deal_by_name(self, deal_name: str):
        url = f"{self.base_url}/crm/v3/objects/deals/search"

        payload = {
            "filterGroups": [
                {
                    "filters": [
                        {
                            "propertyName": "dealname",
                            "operator": "EQ",
                            "value": deal_name
                        }
                    ]
                }
            ],
            "properties": [
                "dealname",
                "amount",
                "pipeline",
                "dealstage",
                "closedate"
            ],
            "limit": 1
        }

        response = self.session.post(url, json=payload)

        if response.status_code not in [200, 201]:
            raise Exception(
                f"Error buscando deal: {response.status_code} - {response.text}"
            )

        results = response.json().get("results", [])

        if len(results) == 0:
            return None

        return results[0]
    def create_deal(self, deal_data: dict) -> dict:
        url = f"{self.base_url}/crm/v3/objects/deals"

        # Le agregamos MOCK-ID al nombre para evitar duplicados al volver a correr el script.
        deal_name = f"{deal_data.get('deal_name')} | MOCK-{deal_data.get('deal_id_mock')}"

        properties = {
            "dealname": deal_name,
            "amount": str(deal_data.get("amount")),
            "pipeline": "default",
            "dealstage": self.map_deal_stage_to_hubspot(deal_data.get("deal_stage")),
            "closedate": self.format_date_for_hubspot(deal_data.get("close_date"))
        }

        payload = {
            "properties": self.clean_properties(properties)
        }

        response = self.session.post(url, json=payload)

        if response.status_code not in [200, 201]:
            raise Exception(
                f"Error creando deal: {response.status_code} - {response.text}"
            )

        return response.json()
    def associate_deal_to_company(self, deal_id: str, company_id: str) -> None:
        url = (
            f"{self.base_url}/crm/v4/objects/deal/"
            f"{deal_id}/associations/default/company/{company_id}"
        )

        response = self.session.put(url)

        if response.status_code not in [200, 201, 204]:
            raise Exception(
                f"Error asociando deal con empresa: "
                f"{response.status_code} - {response.text}"
            )


    def associate_deal_to_contact(self, deal_id: str, contact_id: str) -> None:
        url = (
            f"{self.base_url}/crm/v4/objects/deal/"
            f"{deal_id}/associations/default/contact/{contact_id}"
        )

        response = self.session.put(url)

        if response.status_code not in [200, 201, 204]:
            raise Exception(
                f"Error asociando deal con contacto: "
                f"{response.status_code} - {response.text}"
            )
    def get_or_create_deal(
        self,
        deal_data: dict,
        hubspot_company_id: str,
        hubspot_contact_id: str
    ) -> dict:

        deal_name = f"{deal_data.get('deal_name')} | MOCK-{deal_data.get('deal_id_mock')}"

        existing_deal = self.find_deal_by_name(deal_name)

        if existing_deal:
            deal = existing_deal
            status = "existing"
        else:
            deal = self.create_deal(deal_data)
            status = "created"

        self.associate_deal_to_company(
            deal_id=str(deal["id"]),
            company_id=str(hubspot_company_id)
        )

        self.associate_deal_to_contact(
            deal_id=str(deal["id"]),
            contact_id=str(hubspot_contact_id)
        )

        return {
            "status": status,
            "deal": deal
        }

    def close(self):
            self.session.close()
