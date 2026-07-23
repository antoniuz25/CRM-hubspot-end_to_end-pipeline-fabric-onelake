import pandas as pd 
from UPLOAD_HUBSPOT.hubspot_client import HubSpotClient

df_companies = pd.read_csv("data/mock_data/companies.csv")

first_company= df_companies.iloc[0].to_dict()

client=HubSpotClient()

created_company=client.create_company(first_company)

print ("Empresa creada en Hubspot:")
print (f"Id mock de la empresa {first_company}['company_id_mock']")
print (f"Id de Hubspot {created_company}['id']")
print(f"Nombre {created_company}['properties']['name']")
