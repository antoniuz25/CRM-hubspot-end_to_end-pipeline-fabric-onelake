import pandas as pd
from pathlib import Path

class Gold_Pipeline():
    def __init__(self):
        self.Silver_dir = Path("data/silver/hubspot")
        self.Gold_dir = Path("data/gold/hubspot")
        self.Gold_dir.mkdir(parents=True, exist_ok=True)
        
    def build_monthly_report(self, df_fact: pd.DataFrame):

        print("\n Generando reporte de agregación ")
        
        df = df_fact.copy()

        df["created_at"] = pd.to_datetime(df["created_at"])

        df["mes_ano"] = df["created_at"].dt.to_period("M").astype("string")

        df_reporte = df.groupby("mes_ano").agg(
            revenue_usd=("amount", "sum"),      
            cantidad_negocios_total=("amount", "count") 
        ).reset_index() 

        
        file_reporte = self.Gold_dir / "rep_desempeno_mensual.csv"
        df_reporte.to_csv(file_reporte, index=False, encoding="utf-8-sig")
        print(f" Reporte  guardado en: {file_reporte.name}")
        print(df_reporte.head()) 


    def build_star_schema(self):
        print("Inicio de pipe para la capa GOLD\n")

        
        df_deals = pd.read_csv(self.Silver_dir / "silver_deals.csv")
        df_bridge = pd.read_csv(self.Silver_dir / "silver_associations_bridge.csv")

        
        deals_to_contacts = df_bridge[
            (df_bridge["source_object"] == "contacts") & (df_bridge["target_object"] == "deals")
        ][["source_id", "target_id"]].rename(columns={"source_id": "contact_id", "target_id": "id_hubspot"})

        
        companies_to_deals = df_bridge[
            (df_bridge["source_object"] == "companies") & (df_bridge["target_object"] == "deals")
        ][["source_id", "target_id"]].rename(columns={"source_id": "company_id", "target_id": "id_hubspot"})

        fact_ventas = pd.merge(df_deals, deals_to_contacts, on="id_hubspot", how="left")
        

        fact_ventas = pd.merge(fact_ventas, companies_to_deals, on="id_hubspot", how="left")

    
        columnas_fact = ["id_hubspot", "contact_id", "company_id", "amount", "created_at", "updated_at", "closedate", "dealstage"]
        
        fact_ventas = fact_ventas[[col for col in columnas_fact if col in fact_ventas.columns]]
        
        fact_ventas = fact_ventas.rename(columns={"id_hubspot": "deal_id"})

        
        file_fact = self.Gold_dir / "fact_ventas.csv"
        fact_ventas.to_csv(file_fact, index=False, encoding="utf-8-sig")
        print(f"Tabla de Hechos creada: {file_fact.name} ({len(fact_ventas)} filas)")

        
        for dim in ["contacts", "companies"]:
            df_dim = pd.read_csv(self.Silver_dir / f"silver_{dim}.csv")
            
            id_name = "contact_id" if dim == "contacts" else "company_id"
            df_dim = df_dim.rename(columns={"id_hubspot": id_name})
            
            file_dim = self.Gold_dir / f"dim_{dim}.csv"
            df_dim.to_csv(file_dim, index=False, encoding="utf-8-sig")
            print(f"Dimensión creada: {file_dim.name} ({len(df_dim)} filas)")
            
            self.build_monthly_report(fact_ventas)

        print("\nModelo ESTRELLA completo en la capa Gold!")

if __name__ == "__main__":
    pipeline = Gold_Pipeline()
    pipeline.build_star_schema()
