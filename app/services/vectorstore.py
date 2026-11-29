# app/services/vectorstore.py
import os
from typing import List, Dict
import chromadb
from dotenv import load_dotenv

load_dotenv()

PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", os.getenv("CHROMA_DB_DIR", "./chroma_db"))
EMBED_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
COLLECTION_NAME = "company_docs"

class VectorStore:
    def __init__(self, persist_directory: str = PERSIST_DIR, collection_name: str = COLLECTION_NAME):
        os.makedirs(persist_directory, exist_ok=True)
        self.client = chromadb.PersistentClient(path=persist_directory)
        
        from sentence_transformers import SentenceTransformer
        self.embedder = SentenceTransformer(EMBED_MODEL)
        self.collection = self.client.get_or_create_collection(name=collection_name)

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        embeddings = self.embedder.encode(texts, convert_to_numpy=True)
        return embeddings.tolist()

    def add_documents(self, docs: List[Dict]):
        """
        docs: list of {"id": str, "content": str, "metadata": {...}}
        """
        if not docs:
            return
        contents = [d["content"] for d in docs]
        metadatas = [d.get("metadata", {}) for d in docs]
        ids = [d["id"] for d in docs]
        embeddings = self.embed_texts(contents)
        self.collection.upsert(documents=contents, metadatas=metadatas, ids=ids, embeddings=embeddings)

    def query(self, query_text: str, n_results: int = 5, where: Dict = None):
        """
        Query using embeddings and optional metadata filter (where)
        """
        q_emb = self.embed_texts([query_text])[0]
        query_kwargs = {"query_embeddings": [q_emb], "n_results": n_results}
        if where:
            query_kwargs["where"] = where
        results = self.collection.query(**query_kwargs)
        output = []
        if results and results.get("ids") and len(results["ids"]) > 0:
            ids = results.get("ids")[0]
            docs = results.get("documents")[0]
            metadatas = results.get("metadatas")[0]
            distances = results.get("distances", [[None]])[0]
            for _id, doc, meta, dist in zip(ids, docs, metadatas, distances):
                output.append({
                    "id": _id,
                    "document": doc,
                    "metadata": meta,
                    "distance": dist
                })
        return output

