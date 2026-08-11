import vertexai

PROJECT_ID = "qwiklabs-gcp-04-4629a299dea0"
LOCATION = "us-east1"

print(f"Connecting to Vertex AI in project={PROJECT_ID}, location={LOCATION}...")
client = vertexai.Client(project=PROJECT_ID, location=LOCATION)

print("Creating Memory Bank Agent Engine instance...")
memory_bank = client.agent_engines.create()
resource_name = memory_bank.api_resource.name
memory_bank_id = resource_name.split("/")[-1]

print("==========================================")
print("MEMORY_BANK_ID:", memory_bank_id)
print("Resource Name:", resource_name)
print("==========================================")
