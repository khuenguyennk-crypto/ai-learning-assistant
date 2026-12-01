from ..embeddings import get_embeddings
from ..vector_store import load_document_store


def semantic_search(doc_ids, query, k):
    vector = get_embeddings().embed_query(query)
    results = []
    for doc_id in doc_ids:
        store = load_document_store(doc_id)
        if store is not None:
            results.extend(store.similarity_search_with_score_by_vector(vector, k=k))
    results.sort(key=lambda item: item[1])
    return [doc for doc, _score in results[:k]]
