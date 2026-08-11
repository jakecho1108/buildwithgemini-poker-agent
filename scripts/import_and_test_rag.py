import vertexai
from vertexai.preview import rag

PROJECT_ID = "qwiklabs-gcp-04-4629a299dea0"
LOCATION = "us-central1"
CORPUS_NAME = "projects/qwiklabs-gcp-04-4629a299dea0/locations/us-central1/ragCorpora/7370184770656927744"
GCS_PATH = "gs://poker-agent-media-qwiklabs-gcp-04-4629a299dea0/rag/poker_strategy_guide.txt"

def import_and_test():
    vertexai.init(project=PROJECT_ID, location=LOCATION)

    print(f"Importing {GCS_PATH} into corpus {CORPUS_NAME}...")
    try:
        resp = rag.import_files(
            corpus_name=CORPUS_NAME,
            paths=[GCS_PATH],
            transformation_config=rag.TransformationConfig(
                chunking_config=rag.ChunkingConfig(chunk_size=512, chunk_overlap=100)
            ),
        )
        print(f"Import response: {resp}")
    except Exception as e:
        print(f"Import note: {e}")

    print("\nTesting retrieval query on 'pot odds rule of 4 and 2'...")
    res = rag.retrieval_query(
        text="pot odds rule of 4 and 2 flush draw outs",
        rag_resources=[rag.RagResource(rag_corpus=CORPUS_NAME)],
        rag_retrieval_config=rag.RagRetrievalConfig(top_k=3),
    )
    print("\nRetrieved contexts:")
    for ctx in res.contexts.contexts:
        print("--- MATCH ---")
        print(ctx.text)

if __name__ == "__main__":
    import_and_test()
