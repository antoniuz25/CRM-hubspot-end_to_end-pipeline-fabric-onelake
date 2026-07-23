import os
from dotenv import load_dotenv
import requests
from datetime import datetime
import json
import time
load_dotenv()
hubs_key=os.getenv("HUBSPOT_ACCESS_TOKEN")
if not hubs_key:
    raise ValueError("Problema con la apikey en .env")

class Pipeline_bronze:
    ASSOC_MAP={
            "contacts":["deals","companies"],
            "deals":["contacts","companies"],
            "companies":["contacts","deals"]
        }
    OBJECT_PROPERTIES = {
        "contacts": [
            "email",
            "firstname",
            "lastname",
            "phone",
            "jobtitle",
            "lifecyclestage"
        ],
        "companies": [
            "name",
            "domain",
            "industry",
            "city",
            "country"
        ],
        "deals": [
            "dealname",
            "amount",
            "pipeline",
            "dealstage",
            "closedate"
        ]
    }
    def __init__(self):
        
        self.session=requests.session()
        self.session.headers.update({"Authorization":f"Bearer {hubs_key}",
                                     "Accept":"application/json"})
        self.output_folder="data/bronze/hubspot"
        self.url_base="https://api.hubapi.com"
    def get_association(self,object_type):
        return self.ASSOC_MAP.get(object_type,[])
    def get_properties(self,object_type):
        return self.OBJECT_PROPERTIES.get(object_type,[])
    
    def get_all_pages(self,url,object_type,limit: int=100):
        pages=0
        max_pages=500
        params={"limit":limit}
        properties=self.get_properties(object_type)
        if properties:
            params["properties"]=",".join(properties)
        associations=self.get_association(object_type)
        if associations:
            params["associations"]=",".join(associations)
        while pages<max_pages:
            response=self.session.get(url,params=params,timeout=10)
            response.raise_for_status()
            
            data=response.json()
            results=data.get("results",[])
            if not results:
                break
            yield results
            
            after_token=data.get("paging",{}).get("next",{}).get("after")
            if not after_token:
                break
            params["after"]=after_token
            pages+=1
            time.sleep(0.1)

    def extract_object(self,object_type):
        object_folder=os.path.join(self.output_folder,object_type)
        os.makedirs(object_folder,exist_ok=True)
        
        url_obj = f"{self.url_base}/crm/v3/objects/{object_type}"
        pages_num=1
        timestamp=datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        
        print(f"Iniciando extraccion de :[{object_type.upper()}]")
        try:
            for data_batch in self.get_all_pages(url_obj,object_type):
                file_name=f"{object_type}_{timestamp}_page{pages_num}.json"
                file_path=os.path.join(object_folder,file_name)
                
                with open(file_path,"w",encoding="utf-8") as f:
                    json.dump(data_batch,f,ensure_ascii=False,indent=4)
                    
                print(f"[{object_type}] Pagina{pages_num} guardada en {file_name}")
                pages_num+=1
                
            print(f"Extraccion de [{object_type.upper()}] finalizada")
        except requests.exceptions.HTTPError as htt_error:
            print(f"Hubo un error con la api en [{object_type}]: {htt_error}")
        except Exception as e :
            print(f"Hubo un error en el code [{object_type}]: {e}")
    def run_pipe(self,object):
        print("++++++Iniciando pipeline para la capa bronze++++++")
        
        for ob in object:
            self.extract_object(ob)
        self.session.close()
        print("Se termino la session")
        
if __name__=="__main__":
    pipe=Pipeline_bronze()
    
    objects=["contacts","deals","companies"]
    pipe.run_pipe(objects)


