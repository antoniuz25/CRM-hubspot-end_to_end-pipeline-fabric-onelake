import os 
from dotenv import load_dotenv

load_dotenv()
token= os.getenv("HUBSPOT_TOKEN_ACCESS")

if token:
    print("Token leido correctanmente")
    print("Primeros caracteres",token[:8])

else:
    print("Error en la lectura del token")