"""
Semantic Tail Binder Document Classifier
-----------------------------------------
Stage 3 of the Redelivery Readiness pipeline.

Earlier version of this file matched documents by counting literal keyword
overlaps against a hardcoded schema, with a fallback that force-assigned a
document type even when nothing really matched -- which meant "missing
documents" was never trustworthy.

This version instead:
  1. Loads the required-document schema from document_schema.json (so you
     can add/edit required documents without touching any code).
  2. Uses a local sentence-embedding model to understand the *meaning* of
     a PDF's extracted text, and compares it against the meaning of every
     required document's description (cosine similarity) -- not keywords.
  3. Only accepts a match above a confidence threshold. Below that, the
     document is honestly reported as UNKNOWN rather than force-matched.

No external API calls are made -- the embedding model runs locally, in
keeping with the rest of the pipeline (PaddleOCR / LayoutLMv3 on internal
GPUs).
"""
import os
import json

import numpy as np

try:
    from sentence_transformers import SentenceTransformer
except ImportError as exc:  # pragma: no cover - environment guard
    raise ImportError(
        "sentence-transformers is required for semantic classification.\n"
        "Install with: pip install sentence-transformers"
    ) from exc

SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "document_schema.json")

# A small, fast, CPU-friendly general-purpose embedding model. Swap via env
# var if you want more accuracy at the cost of speed (e.g. 'all-mpnet-base-v2').
MODEL_NAME = os.environ.get("CLASSIFIER_MODEL", "all-MiniLM-L6-v2")

# Minimum cosine similarity (0-1) to accept a match. Tune this against a
# batch of real tail binders -- raise it to cut false positives, lower it
# to cut false negatives (missed documents). Below this, a document is
# reported UNKNOWN instead of being force-matched to the nearest schema item.
CONFIDENCE_THRESHOLD = float(os.environ.get("CLASSIFIER_THRESHOLD", "0.42"))

# Only the leading slice of a PDF's extracted text is embedded. Title/cover
# pages carry most of the "what kind of document is this" signal, and
# capping this keeps embedding fast and memory-bounded even for very long
# certified task-card bundles.
MAX_CHARS_FOR_EMBEDDING = 4000


class TailBinderClassifier:
    """Loads the schema + embedding model once per worker process, then
    classifies extracted PDF text against every required document type
    by meaning rather than by keyword overlap."""

    def __init__(self, schema_path: str = SCHEMA_PATH, model_name: str = MODEL_NAME):
        self.schema_path = schema_path
        self.sections = self._load_schema(schema_path)

        # Flatten to a single list, keeping section context on each item --
        # this helps the model tell apart e.g. "Engine AD status" (F) from
        # "Airframe AD status" (B) or "Propeller AD status" (K), which use
        # very similar wording but describe different equipment.
        self.items = []
        for section in self.sections:
            for item in section["items"]:
                self.items.append({
                    "code": item["code"],
                    "description": item["description"],
                    "section_code": section["section_code"],
                    "section_title": section["section_title"],
                })
        self.schema_keys = [item["code"] for item in self.items]

        self.model = SentenceTransformer(model_name)
        corpus = [self._embedding_text(item) for item in self.items]
        self.item_embeddings = self.model.encode(
            corpus, normalize_embeddings=True, convert_to_numpy=True
        )

    @staticmethod
    def _load_schema(schema_path: str):
        with open(schema_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data["sections"]

    @staticmethod
    def _embedding_text(item: dict) -> str:
        return f"{item['section_title']} \u2014 {item['code']}: {item['description']}"

    def identify_document(self, text: str) -> dict:
        """Semantically match extracted PDF text against the schema.

        Returns:
            {
              "document_type": "<schema code>" or "UNKNOWN",
              "confidence": float 0-1,
              "top_matches": [{"code": ..., "confidence": ...}, ...]  # top 3
            }
        """
        cleaned = (text or "").strip()
        if not cleaned:
            return {"document_type": "UNKNOWN", "confidence": 0.0, "top_matches": []}

        snippet = cleaned[:MAX_CHARS_FOR_EMBEDDING]
        query_embedding = self.model.encode(
            [snippet], normalize_embeddings=True, convert_to_numpy=True
        )[0]

        # Both sides are L2-normalized, so dot product == cosine similarity.
        similarities = self.item_embeddings @ query_embedding
        ranked_idx = np.argsort(-similarities)[:3]
        top_matches = [
            {"code": self.items[i]["code"], "confidence": round(float(similarities[i]), 4)}
            for i in ranked_idx
        ]

        best_idx = int(ranked_idx[0])
        best_score = float(similarities[best_idx])

        if best_score < CONFIDENCE_THRESHOLD:
            return {
                "document_type": "UNKNOWN",
                "confidence": round(best_score, 4),
                "top_matches": top_matches,
            }

        return {
            "document_type": self.items[best_idx]["code"],
            "confidence": round(best_score, 4),
            "top_matches": top_matches,
        }

    def get_item(self, code: str) -> dict:
        for item in self.items:
            if item["code"] == code:
                return item
        return None


if __name__ == "__main__":
    # Quick manual smoke test: `python classifier.py`
    sample_text = (
        "AIRWORTHINESS DIRECTIVE COMPLIANCE STATUS REPORT\n"
        "Aircraft Registration: VT-ANA\n"
        "This report certifies the status of all applicable Airframe and "
        "Appliance Airworthiness Directives including AD revision, "
        "applicability, and method of compliance as of the redelivery date."
    )
    clf = TailBinderClassifier()
    result = clf.identify_document(sample_text)
    print(json.dumps(result, indent=2))