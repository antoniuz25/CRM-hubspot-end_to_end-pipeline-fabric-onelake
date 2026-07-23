import pandas as pd 
from pathlib import Path
from datetime import datetime
import json
class Silver_Pipeline():
    def __init__(self):
        
        self.Bronze_dir=Path("/lakehouse/default/Files/bronze/hubspot")
        self.Silver_dir=Path("Tables/silver/hubspot")
        self.Silver_dir.mkdir(parents=True,exist_ok=True)
    def read_bronze(self,object_type:str)->list[dict]:
        records=[]
        object_folder=self.Bronze_dir/object_type
        if not object_folder.exists():
            raise FileNotFoundError(f"No hay carpeta bronze de :{object_type}")
        json_files=sorted(object_folder.glob("*.json"))
        if not json_files :
            raise FileNotFoundError(f"No hay archivos .json para {object_type}")
        
        for file in json_files:
            with open(file,"r",encoding="utf-8") as f:
                data=json.load(f)
                if isinstance(data,list):
                    records.extend(data)
                else:
                    raise ValueError(f"Formato inesperado en {file}")
                
        return records
    
    def flatten_properties(self,records: list[dict]) -> pd.DataFrame:
        flatt=[]
        try:
            
            for record in records:
                properties=record.get("properties",{})
                flatt_record={"id_hubspot":record.get("id"),
                            "archived":record.get("archived"),
                            "url":record.get("url")}
                for key ,value in properties.items():
                        
                    flatt_record[key]=value
                    
                    
                flatt.append(flatt_record)
            return pd.DataFrame(flatt)
        except Exception as e:
            print(f"Ocurrio un error al aplanar las propiedades {e}")
    def flatten_assoc(self,records: list[dict],source_object: str)->pd.DataFrame:
        flatt_assoc=[]
        try:
            
            for record in records:
                source_id=record.get("id")
                associations=record.get("associations",{})
                for target_object,sub_dict in associations.items():
                    results=sub_dict.get("results",[])
                    
                    for r in results:
                        to_id=r.get("id")
                        to_type=r.get("type")
                        if "unlabeled" in to_type:
                            continue
                        assoc_data={"from_object":source_object,
                                    "from_id":source_id,
                                    "to_object":target_object,
                                    "to_id":to_id,
                                    "association_type":to_type
                                    }
                        
                        flatt_assoc.append(assoc_data)
            return pd.DataFrame(flatt_assoc)
        except Exception as e:
            print(f"Ocurrio un error al aplanar asociaciones{e}")
    
    def clean_unequals_properts(self,df: pd.DataFrame)->pd.DataFrame:
        df=df.copy()
        
        for col in ["hs_lastmodifieddate","closedate","lastmodifieddate","createdate"]:
            if col in df.columns:
                df[col]=pd.to_datetime(df[col],errors="coerce").dt.floor("s").dt.tz_localize(None)

        if "createdate" in df.columns:
            df.rename(columns={"createdate":"created_at"}, inplace=True)

        if "hs_lastmodifieddate" in df.columns:
            df.rename(columns={"hs_lastmodifieddate":"updated_at"}, inplace=True)

        if "amount" in df.columns:
            df["amount"]=pd.to_numeric(df["amount"],errors="coerce")

        df.drop(columns=["hs_object_id"],inplace=True,errors="ignore")
                
        return df
    def run_silver(self,object_to_process: list):
        print("Iniciando proceso de transformacion de BRONZE  a SILVER ")
        all_bridges_to=[]
        for object in object_to_process:
            print(f"Procesando [{object.upper()}]")
            
            raw_files_r=self.read_bronze(object)
            
            df_properties=self.flatten_properties(raw_files_r)
            
            df_properties_clean=self.clean_unequals_properts(df_properties)
            file_for_properties=self.Silver_dir/ f"Tables/dbo/silver_{object}"
            spark_df = spark.createDataFrame(df_properties_clean)
            spark_df.write \
                    .format("delta") \
                    .mode("overwrite") \
                    .saveAsTable(f"silver_{object}")
            

            print(f"Tabla guardada en {file_for_properties.name}({spark_df.count()} filas) ")
            
            df_bridges_objects=self.flatten_assoc(raw_files_r,object)
            all_bridges_to.append(df_bridges_objects)
        print("\n Uniendo todas las tablas puente....")
        
        df_bridges_final=pd.concat(all_bridges_to,ignore_index=True)
        
        
        df_bridges_final=df_bridges_final.drop_duplicates()
        file_for_assoc=self.Silver_dir/ "Tables/dbo/silver__associations_bridge"
        
        spark_bridge=spark.createDataFrame(df_bridges_final)
        spark_bridge.write \
        .format("delta") \
        .mode("overwrite") \
        .saveAsTable("silver_associations_bridge")
        print(F"Tabla de asociaciones guardada en {file_for_assoc} con ({spark_bridge.count()}filas)")
        
        print("Capa Silver completada")
        
if __name__=="__main__":
    pipe=Silver_Pipeline()
    objects=["contacts","deals","companies"]
    pipe.run_silver(objects)
        

    
                
            
            
        
        