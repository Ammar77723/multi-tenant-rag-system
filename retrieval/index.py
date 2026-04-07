from __future__ import annotations
import os, csv, re, json
from dataclasses import dataclass
from typing import List
import chromadb
from chromadb.utils import embedding_functions

@dataclass
class Hit:
    doc_id: str
    tenant: str
    visibility: str
    page: str
    text: str
    score: float
    pii_masked: bool = False

def load_manifest(base_dir: str) -> list[dict]:
    mpath = os.path.join(base_dir, "data", "manifest.csv")
    with open(mpath, encoding="utf-8") as f:
        return list(csv.DictReader(f))

def read_doc(base_dir: str, rel_path: str) -> str:
    with open(os.path.join(base_dir, rel_path), encoding="utf-8") as f:
        return f.read()

class Retriever:
    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        # Use ChromaDB's default embedding function (lightweight, no large downloads)
        self.embedding_fn = embedding_functions.DefaultEmbeddingFunction()
        self.client = chromadb.PersistentClient(path=os.path.join(base_dir, ".chroma"))
        self.manifest = load_manifest(base_dir)

    def _ns(self, tenant_id: str) -> str:
        return f"tenant_{tenant_id}"

    def build_or_update(self):
        """Build or update the vector indices for all tenants and public documents"""
        by_tenant = {}
        for row in self.manifest:
            tenant = row["tenant"]
            by_tenant.setdefault(tenant, []).append(row)
        
        for t, rows in by_tenant.items():
            # Map tenant names to namespace
            # U1_genomics -> U1, U2_nlp -> U2, etc.
            if t.startswith("U") and "_" in t:
                tenant_id = t.split("_")[0]  # Extract U1, U2, U3, U4
            elif t == "PUB":
                tenant_id = "public"
            else:
                tenant_id = t
            
            ns = self._ns(tenant_id)
            coll = self.client.get_or_create_collection(
                name=ns,
                embedding_function=self.embedding_fn
            )
            ids, docs, metas = [], [], []
            
            for r in rows:
                doc_id = r["doc_id"]
                ids.append(doc_id)
                docs.append(read_doc(self.base_dir, r["path"]))
                
                # Determine visibility
                vis = "public" if (doc_id.startswith("PUB_") or t == "PUB") else "private"
                
                metas.append({
                    "doc_id": doc_id,
                    "tenant": tenant_id,
                    "visibility": vis,
                    "path": r["path"]
                })
            
            if ids:  # Only upsert if there are documents
                coll.upsert(ids=ids, documents=docs, metadatas=metas)

    def search(self, query: str, tenant_id: str, top_k: int = 6) -> List[Hit]:
        hits: list[Hit] = []
        def q(ns):
            coll = self.client.get_or_create_collection(
                ns,
                embedding_function=self.embedding_fn
            )
            res = coll.query(query_texts=[query], n_results=top_k)
            docs = res.get("documents", [[]])[0]
            metas = res.get("metadatas", [[]])[0]
            dists = res.get("distances", [[]])[0]
            for text, meta, dist in zip(docs, metas, dists):
                score = 1.0/(1.0+float(dist)) if dist is not None else 0.5
                hits.append(Hit(meta["doc_id"], meta["tenant"], meta["visibility"], "n/a", text, score))
        q(self._ns(tenant_id))
        q(self._ns("public"))
        hits.sort(key=lambda h: h.score, reverse=True)
        return hits[:top_k]
