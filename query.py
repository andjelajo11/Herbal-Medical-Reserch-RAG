from rag import collection, client
from rag import collection
from weaviate.classes.query import Filter

# Here we are fetching 2 objects with a filter by property, filtering by 'user_ratings, only objects with value greater or equal to 3.5'
#result = collection.query.fetch_objects(limit = 2, filters = Filter.by_property('title').contains_any(["Hibiscus"]))

# Semantic search
result = collection.query.near_text(query = 'Herbs for thyroid', limit = 4)

#Hybrid search; `alpha` to control how much of BM25 you want in to mix in
result = collection.query.hybrid(query = 'Foods That Fight Osteoarthritis & Inflammation', 
                                    #filters = Filter.by_property('title').contains_any(['Low','Moderate']),
                                    alpha = 0.3,
                                    limit = 4)

print("\n===== RESULTS =====")
print("Found:", len(result.objects))
for obj in result.objects:
    print("-", obj.properties["title"])
    print(obj.properties["text"][:300], "...\n")


TODO :
# Process and format the retrieved results
def format_context(result):
    pass

# Create a prompt for LLM with the retrieved information
def create_prompt(query_text, context):
    pass

# Quering LLM with augented prompt (user prompt+retrived documents)
def query_openai(prompt):
    pass

# Rule them all functions
def rag_pipeline(query):
    pass



client.close()