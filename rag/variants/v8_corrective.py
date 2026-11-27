from rag.retriever import rank
def retrieve(query, items, k=5, requirements=None):
    return rank(query, items, "v8", k, requirements)
