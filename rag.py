from datasets import load_dataset
from weaviate.classes.config import Configure, Property, DataType
from weaviate.classes.query import Filter
from typing import List
from tqdm import tqdm
import joblib
import weaviate
import re
from weaviate.util import generate_uuid5
from pprint import pprint
import os
from pprint import pprint
import time 
import requests

from utils import (
    suppress_subprocess_output, 
    #generate_with_single_input, 
    print_object_properties,
    kill_processes_on_ports
)

# Kill processes on ports before importing flask_app
# WARNING: Running this cell twice may kill the active kernel
kill_processes_on_ports([5000, 8080, 8097, 50050, 50051, 8079])

def wait_for(url, timeout=120):
    start = time.time()
    while time.time() - start < timeout:
        try:
            if requests.get(url, timeout=2).status_code == 200:
                return
        except requests.exceptions.RequestException:
            pass
        time.sleep(1)
    raise RuntimeError(f"{url} not ready after {timeout}s")

import flask_app

# after: import flask_app
wait_for("http://127.0.0.1:5000/.well-known/ready")

import requests
# after: import flask_app
wait_for("http://127.0.0.1:5000/.well-known/ready")

# BeIR/nfcorpus has 3 splits
corpus = load_dataset("BeIR/nfcorpus", "corpus", split="corpus")   # 3,633 docs: _id, title, text
queries = load_dataset("BeIR/nfcorpus", "queries", split="queries") # 323 queries

#pprint(corpus[:5])

# Rename the '_id' column to 'doc_id' as required by Weaviate
corpus = corpus.rename_column('_id', 'doc_id')
# Display the new structure
#print(corpus[0])

#with suppress_subprocess_output():
client = weaviate.connect_to_embedded(
        persistence_data_path="./.collections", # This is the path where the collections will be saved and persisted. It has a default value, but you can add a custom path
        environment_variables={
            "ENABLE_API_BASED_MODULES": "true", # Enable API based modules
            "ENABLE_MODULES": 'text2vec-transformers, reranker-transformers', # We will be using a transformer model
            "TRANSFORMERS_INFERENCE_API":"http://127.0.0.1:5000", # The endpoint the weaviate API will be using to vectorize
            "RERANKER_INFERENCE_API":"http://127.0.0.1:5000" # The endpoint the weaviate API will be using to rerank
        }
    )

vectorizer_config = [Configure.NamedVectors.text2vec_transformers(
                name="vector", # This is the name you will need to access the vectors of the objects in your collection
                source_properties=['doc_id', 'title', 'text'], # which properties should be used to generate a vector, they will be appended to each other when vectorizing
                vectorize_collection_name = False, # This tells the client to not vectorize the collection name.
                                                   # If True, it will be appended at the beginning of the text to be vectorized
                inference_url="http://127.0.0.1:5000", # Since we are using an API based vectorizer, you need to pass the URL used to make the calls
                                                       # This was setup in our Flask application
            )]

# Delete the collection in case it exists
""" if client.collections.exists("example_collection"):
    client.collections.delete("example_collection")

if not client.collections.exists('example_collection'): # Creates only if the collection does not exist
    collection = client.collections.create(
            name='example_collection',
            vectorizer_config=vectorizer_config, # The config we defined before,
            reranker_config=Configure.Reranker.transformers(), # The reranker config

            properties=[  # Define properties
            Property(name="doc_id",vectorize_property_name=True,data_type= DataType.TEXT),
            Property(name="title",vectorize_property_name=True, data_type=DataType.TEXT),
            Property(name="text",vectorize_property_name=True, data_type=DataType.TEXT)
        ]
        )
else:
    collection = client.collections.get("example_collection")

print("Collection:" , collection)
"""
# Reuse the existing collection if it's already there (e.g. downloaded from
# Hugging Face into ./.collections), so we don't re-embed all documents on every run.
# Otherwise, create the collection and fill it from the NFCorpus dataset.
if client.collections.exists("example_collection"):
    collection = client.collections.get("example_collection")
    print("Collection already exists, skipping upload:", len(collection), "objects")
else:
    # Define the collection schema: each document has doc_id, title and text,
    # which are vectorized by the local Flask transformer API (see vectorizer_config)
    # and can be reranked with the transformer reranker.
    collection = client.collections.create(
        name="example_collection",
        vectorizer_config=vectorizer_config,
        reranker_config=Configure.Reranker.transformers(),
        properties=[
            Property(name="doc_id", vectorize_property_name=True, data_type=DataType.TEXT),
            Property(name="title", vectorize_property_name=True, data_type=DataType.TEXT),
            Property(name="text", vectorize_property_name=True, data_type=DataType.TEXT),
        ],
    )
    # Upload all documents in batches of 50. Weaviate calls the Flask API to embed each one.
    # A deterministic UUID based on doc_id prevents duplicates if the upload is re-run.
    with collection.batch.fixed_size(batch_size=50, concurrent_requests=1) as batch:
        for document in tqdm(corpus):
            batch.add_object(properties=document, uuid=generate_uuid5(document["doc_id"]))
    print("Uploaded:", len(collection))

""" loop for removing duplicates in collection
seen = set()
extra = []
for obj in collection.iterator():
    doc_id = obj.properties["doc_id"]
    if doc_id in seen:
        extra.append(obj.uuid)
    else:
        seen.add(doc_id)

for uuid in extra:
    collection.data.delete_by_id(uuid)

print("Removed:", len(extra), "Left:", len(collection))"""
# Set up an optimized batch process with larger batch size and concurrency for faster execution
"""with collection.batch.fixed_size(batch_size=50, concurrent_requests=1) as batch:
    # Iterate over the dataset
    for document in tqdm(corpus):
            # Generate a UUID based on the text for unique identification
            #uuid = generate_uuid5(document)

            # Add the object to the batch with properties
            batch.add_object(
                properties=document,
                #uuid=uuid,
            )

print(len(collection))


client.close()"""