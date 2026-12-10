import time, requests
import flask_app  # starts the /vectors server
import weaviate

def wait_for(url, timeout=120):
    start = time.time()
    while time.time() - start < timeout:
        try:
            if requests.get(url, timeout=2).status_code == 200:
                return
        except requests.exceptions.RequestException:
            pass
        time.sleep(1)
    raise RuntimeError(f"{url} not ready")

wait_for("http://127.0.0.1:5000/.well-known/ready")

client = weaviate.connect_to_embedded(
    version="1.40.2",
    persistence_data_path="./.collections",
    environment_variables={
        "ENABLE_API_BASED_MODULES": "true",
        "ENABLE_MODULES": "text2vec-transformers,reranker-transformers",
        "TRANSFORMERS_INFERENCE_API": "http://127.0.0.1:5000",
        "RERANKER_INFERENCE_API": "http://127.0.0.1:5000",
    },
)

try:
    collection = client.collections.get("example_collection")
    print("Objects stored:", collection.aggregate.over_all(total_count=True).total_count)

    res = collection.query.near_text(query="statins and breast cancer", limit=3)
    for o in res.objects:
        print(o.properties["doc_id"], "-", o.properties["title"])
finally:
    client.close()