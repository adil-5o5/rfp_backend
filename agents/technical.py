import json
from typing import List, Dict
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

load_dotenv()

# Suppress noisy transformers warnings
import logging
logging.getLogger("transformers.modeling_utils").setLevel(logging.ERROR)


class TechnicalAgent:
    """Maps requirements to services using RAG for contextual evidence and produces compliance scores."""

    def __init__(self, catalogue_path: str = "data/vortex_catalogue.json", chroma_dir: str = "chroma_db", model_name: str = "gpt-4o-mini", embeddings=None):
        self.llm = ChatGroq(temperature=0, model=model_name)
        self.embeddings = embeddings or HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
        self.persistent_dir = chroma_dir
        
        # Load dynamic catalogue
        try:
            with open(catalogue_path, "r") as f:
                self.full_catalogue = json.load(f)
        except Exception:
            self.full_catalogue = []
            
        self.catalog = [item['item_name'] for item in self.full_catalogue]

    def _get_retriever(self):
        if not self.persistent_dir:
            raise ValueError("Chroma directory not configured")
        vectordb = Chroma(persist_directory=self.persistent_dir, embedding_function=self.embeddings)
        return vectordb.as_retriever(search_type="similarity", search_kwargs={"k": 5})

    def map_requirements(self, requirements: List[Dict]) -> List[Dict]:
        retriever = self._get_retriever()
        mappings = []

        for req in requirements:
            req_text = req.get('text', '')
            retrieved = retriever.invoke(req_text)
            evidence = "\n\n".join(d.page_content for d in retrieved)

            prompt = (
                "You are a senior solutions architect representing Vortex Solutions. Use the provided product catalogue to map the requirement. "
                "Ensure you choose the most relevant items from the catalogue categories (Hardware, Software, Network, etc.). "
                "For each mapping return JSON with keys: requirement_id, services (array of item names from catalog), approach (2-3 sentences), compliance_score (0-100), evidence (short excerpt).\n\n"
                f"Catalog Items: {', '.join(self.catalog[:100])}\n"
                f"Requirement: '{req_text[:800]}'\nEvidence:\n{evidence}\n\nJSON:\n"
            )

            try:
                resp = self.llm.invoke(prompt)
                text_resp = resp.content if hasattr(resp, 'content') else str(resp)
                jstart = text_resp.find('{')
                j = json.loads(text_resp[jstart:])
                # Ensure requirement_id is preserved
                if "requirement_id" not in j:
                    j["requirement_id"] = req.get('id', '')
                mappings.append(j)
            except Exception:
                mappings.append({
                    "requirement_id": req.get('id', ''),
                    "services": [self.catalog[0]] if self.catalog else ["Standard Support"],
                    "approach": "We propose a standard approach using the selected service.",
                    "compliance_score": 50,
                    "evidence": evidence[:500],
                })
        return mappings
