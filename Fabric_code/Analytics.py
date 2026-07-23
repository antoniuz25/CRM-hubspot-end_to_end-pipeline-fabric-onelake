from pathlib import Path
from pyspark.sql import functions as F
class Gold_Pipeline():

    def __init__(self):

        self.Silver_tables = [
            "silver_contacts",
            "silver_companies",
            "silver_deals",
            "silver_associations_bridge"
        ]


    def build_monthly_report(self, df_fact):

        print("\nGenerando reporte mensual")

        df_report = (
            df_fact
            .withColumn(
                "mes_ano",
                F.date_format(
                    F.col("created_at"),
                    "yyyy-MM"
                )
            )
            .groupBy("mes_ano")
            .agg(
                F.sum("amount").alias("Total_ingesos_usd"),
                F.count("amount").alias("cantidad_negocios_total")
            )
        )


        df_report.write \
            .format("delta") \
            .mode("overwrite") \
            .saveAsTable("gold_rep_desempeno_mensual")


        print("Reporte mensual creado")


    def build_star_schema(self):

        print("Inicio proceso GOLD\n")


        df_deals = spark.table("silver_deals")

        df_bridge = spark.table(
            "silver_associations_bridge"
        )


        deals_to_contacts = (
            df_bridge
            .filter(
                (F.col("from_object") == "contacts") &
                (F.col("to_object") == "deals")
            )
            .select(
                F.col("from_id").alias("contact_id"),
                F.col("to_id").alias("deal_id")
            )
        )


        companies_to_deals = (
            df_bridge
            .filter(
                (F.col("from_object") == "companies") &
                (F.col("to_object") == "deals")
            )
            .select(
                F.col("from_id").alias("company_id"),
                F.col("to_id").alias("deal_id")
            )
        )


        fact_ventas = (
            df_deals
            .withColumnRenamed(
                "id_hubspot",
                "deal_id"
            )
            .join(
                deals_to_contacts,
                "deal_id",
                "left"
            )
            .join(
                companies_to_deals,
                "deal_id",
                "left"
            )
        )


        columnas_fact = [
            "deal_id",
            "contact_id",
            "company_id",
            "amount",
            "created_at",
            "updated_at",
            "closedate",
            "dealstage"
        ]


        fact_ventas = fact_ventas.select(
            [
                c for c in columnas_fact
                if c in fact_ventas.columns
            ]
        )


        fact_ventas.write \
            .format("delta") \
            .mode("overwrite") \
            .saveAsTable("gold_fact_ventas")


        print(
            f"Tabla hechos creada: {fact_ventas.count()} filas"
        )


        for dim in ["contacts", "companies"]:


            df_dim = spark.table(
                f"silver_{dim}"
            )


            if dim == "contacts":

                df_dim = df_dim.withColumnRenamed(
                    "id_hubspot",
                    "contact_id"
                )

            else:

                df_dim = df_dim.withColumnRenamed(
                    "id_hubspot",
                    "company_id"
                )


            df_dim.write \
                .format("delta") \
                .mode("overwrite") \
                .saveAsTable(
                    f"gold_dim_{dim}"
                )


            print(
                f"Dimensión {dim} creada: {df_dim.count()} filas"
            )


        self.build_monthly_report(
            fact_ventas
        )


        print("\nModelo estrella Gold completado")


if __name__ == "__main__":

    pipeline = Gold_Pipeline()

    pipeline.build_star_schema()