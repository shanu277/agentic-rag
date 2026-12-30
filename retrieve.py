import sys

import chromadb
from sentence_transformers import CrossEncoder, SentenceTransformer

import config
from tracing import observe

model = SentenceTransformer(config.EMBEDDING_MODEL)
reranker = CrossEncoder(config.RERANKER_MODEL)


@observe()
def search_chroma(question, k):
    client = chromadb.PersistentClient(path=config.CHROMA_FOLDER)
    collection = client.get_collection(config.COLLECTION_NAME)

    question_embedding = model.encode(question, normalize_embeddings=True).tolist()

    results = collection.query(query_embeddings=[question_embedding], n_results=k)

    chunks = []
    for i in range(len(results["ids"][0])):
        label = results["metadatas"][0][i]
        if label is None:
            continue  # the file was deleted while we were searching
        chunks.append({
            "chunk_id": results["ids"][0][i],
            "source": label["source"],
            "page": label["page"],
            "text": results["documents"][0][i],
            "score": 1 - results["distances"][0][i],
        })
    return chunks


def get_rerank_score(chunk):
    return chunk["rerank_score"]


@observe()
def rerank(question, chunks):
    pairs = []
    for chunk in chunks:
        pairs.append([question, chunk["text"]])
    scores = reranker.predict(pairs)

    for i in range(len(chunks)):
        chunks[i]["rerank_score"] = float(scores[i])
    chunks.sort(key=get_rerank_score, reverse=True)
    return chunks


def query_topk(question, k=config.TOP_K):
    chunks = search_chroma(question, config.FETCH_K)

    chunks = rerank(question, chunks)
    return chunks[:k]


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print('Please add a question: python retrieve.py "your question"')
        sys.exit()

    question = sys.argv[1]
    print("Question:", question)

    print("\nBefore the reranker (top 5 from Chroma):")
    for chunk in search_chroma(question, config.TOP_K):
        print(round(chunk["score"], 2), chunk["chunk_id"])

    print("\nAfter the reranker (best 5 out of 20):")
    for chunk in query_topk(question):
        print(round(chunk["rerank_score"], 2), chunk["chunk_id"])
