import os
import sys
from celery.utils.log import get_task_logger

if __package__ is None:
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from workers.celery_app import app
from workers.classifier import TailBinderClassifier

logger = get_task_logger(__name__)
classifier_instance = None


def get_classifier():
    global classifier_instance
    if classifier_instance is None:
        logger.info("[\u2699] Loading TailBinderClassifier (semantic model) into worker memory...")
        classifier_instance = TailBinderClassifier()
    return classifier_instance


def extract_text_from_pdf(pdf_path: str) -> str:
    extracted_text = ""
    try:
        import pypdf
        reader = pypdf.PdfReader(pdf_path)
        for page in reader.pages:
            text = page.extract_text()
            if text:
                extracted_text += text + "\n"
    except Exception as e:
        logger.error(f"[X] Failed to extract text from {pdf_path}: {e}")
    return extracted_text


@app.task(name='vision_worker.process_pdf', bind=True)
def process_pdf(self, pdf_path: str) -> dict:
    file_name = os.path.basename(pdf_path)
    logger.info(f"[->] Processing document: {file_name}")

    if not os.path.exists(pdf_path):
        return {
            "file_name": file_name,
            "document_type": "UNKNOWN",
            "confidence": 0.0,
            "top_matches": [],
            "status": "ERROR",
            "error": "File not found",
        }

    pdf_text = extract_text_from_pdf(pdf_path)

    if not pdf_text.strip():
        classification = {"document_type": "UNKNOWN", "confidence": 0.0, "top_matches": []}
    else:
        engine = get_classifier()
        # Understands the meaning of the extracted text -- not a keyword scan.
        classification = engine.identify_document(pdf_text)

    result = {
        "file_name": file_name,
        "document_type": classification["document_type"],
        "confidence": classification["confidence"],
        "top_matches": classification.get("top_matches", []),
        "status": "SUCCESS",
    }

    logger.info(
        f"[\u2713] COMPLETED: {file_name} ---> {result['document_type']} "
        f"(confidence={result['confidence']})"
    )

    return result