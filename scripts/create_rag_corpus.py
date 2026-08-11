import vertexai
from vertexai.preview import rag
from vertexai.preview.rag.utils import resources as rr

PROJECT_ID = "qwiklabs-gcp-04-4629a299dea0"
LOCATION = "us-central1"  # Serverless RAG Engine is us-central1 only
GCS_PATH = "gs://poker-agent-media-qwiklabs-gcp-04-4629a299dea0/rag/poker_strategy_guide.txt"

PARSING_PROMPT = (
    "Extract all poker hand rankings, pot odds rules, out calculations, "
    "positional advantages, and bankroll SPR guidance from this strategy guide."
)

def create_rag_corpus():
    print(f"Initializing Vertex AI RAG Engine in project={PROJECT_ID}, location={LOCATION}...")
    vertexai.init(project=PROJECT_ID, location=LOCATION)

    # 1. Switch the region's RAG managed DB to serverless mode (project-level)
    cfg_name = f"projects/{PROJECT_ID}/locations/{LOCATION}/ragEngineConfig"
    try:
        rag.update_rag_engine_config(
            rag_engine_config=rag.RagEngineConfig(
                name=cfg_name,
                rag_managed_db_config=rag.RagManagedDbConfig(mode=rr.Serverless()),
            )
        )
        print("Updated RAG engine config to Serverless mode.")
    except Exception as e:
        print(f"Serverless mode config note: {e}")

    # 2. Create the RAG corpus with text-embedding-005
    print("Creating serverless RAG corpus 'poker-strategy-corpus'...")
    corpus = rag.create_corpus(
        display_name="poker-strategy-corpus",
        embedding_model_config=rag.EmbeddingModelConfig(
            publisher_model="publishers/google/models/text-embedding-005"
        ),
    )
    print("==========================================")
    print("CORPUS_NAME:", corpus.name)
    print("==========================================")

    # 3. Import, parse, chunk, and embed documents
    print(f"Importing document from {GCS_PATH}...")
    resp = rag.import_files(
        corpus_name=corpus.name,
        paths=[GCS_PATH],
        transformation_config=rag.TransformationConfig(
            chunking_config=rag.ChunkingConfig(chunk_size=512, chunk_overlap=100)
        ),
        llm_parser=rag.LlmParserConfig(
            model_name="gemini-2.5-flash",
            custom_parsing_prompt=PARSING_PROMPT,
        ),
    )
    print(f"Successfully imported {resp.imported_rag_files_count} file(s) into RAG corpus!")
    return corpus.name

if __name__ == "__main__":
    create_rag_corpus()
