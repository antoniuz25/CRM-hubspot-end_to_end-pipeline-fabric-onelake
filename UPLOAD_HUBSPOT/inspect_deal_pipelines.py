from UPLOAD_HUBSPOT.hubspot_client import HubSpotClient


def main():
    client = HubSpotClient()

    try:
        data = client.get_deal_pipelines()

        pipelines = data.get("results", [])

        print("\nPipelines encontrados:")

        for pipeline in pipelines:
            print("\n==============================")
            print("Pipeline label:", pipeline.get("label"))
            print("Pipeline ID:", pipeline.get("id"))
            print("==============================")

            stages = pipeline.get("stages", [])

            for stage in stages:
                print(
                    f"- Stage label: {stage.get('label')} | "
                    f"Stage ID: {stage.get('id')}"
                )

    finally:
        client.close()


if __name__ == "__main__":
    main()