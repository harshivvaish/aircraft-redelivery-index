import os
import sys
import json
import zipfile
import boto3
import pika
from botocore.client import Config
from celery import group

if __package__ is None:
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from workers.vision_worker import process_pdf

MINIO_ENDPOINT = 'http://localhost:9000'
ACCESS_KEY = 'admin'
SECRET_KEY = 'SuperSecretPassword123'
BUCKET_NAME = 'tail-binders'

s3_client = boto3.client(
    's3',
    endpoint_url=MINIO_ENDPOINT,
    aws_access_key_id=ACCESS_KEY,
    aws_secret_access_key=SECRET_KEY,
    config=Config(signature_version='s3v4'),
    region_name='us-east-1'
)

SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'document_schema.json')


def load_schema():
    with open(SCHEMA_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)['sections']


def build_section_report(schema_sections, found_docs, pdf_results):
    result_sections = []
    match_map = {r['document_type']: r for r in pdf_results if r['document_type'] != 'UNKNOWN'}

    for section in schema_sections:
        items = []
        for item in section['items']:
            code = item['code']
            matched = match_map.get(code)
            items.append({
                'code': code,
                'description': item['description'],
                'status': 'FOUND' if code in found_docs else 'MISSING',
                'matched_file': matched['file_name'] if matched else None,
                'confidence': matched['confidence'] if matched else None,
            })

        result_sections.append({
            'section_code': section['section_code'],
            'section_title': section['section_title'],
            'items': items,
        })

    return result_sections


def write_report(report_data):
    db_folder = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database')
    os.makedirs(db_folder, exist_ok=True)
    report_path = os.path.join(db_folder, 'missing_docs.json')

    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report_data, f, indent=2)


def format_report(filename, schema_sections, pdf_results, error_message=None):
    total_required = sum(len(section['items']) for section in schema_sections)
    found_docs = {result['document_type'] for result in pdf_results if result['document_type'] != 'UNKNOWN'}
    missing = sorted(
        {
            item['code']
            for section in schema_sections
            for item in section['items']
        }
        - found_docs
    )
    sections = build_section_report(schema_sections, found_docs, pdf_results)

    summary = {
        'found': len(found_docs),
        'total_required': total_required,
        'missing': len(missing),
        'readiness_score': int((len(found_docs) / total_required) * 100) if total_required else 0,
    }

    report_data = {
        'filename': filename,
        'status': 'error' if error_message else 'complete',
        'summary': summary,
        'sections': sections,
        'missing': missing,
    }

    if error_message:
        report_data['error'] = error_message

    return report_data


def download_and_extract(filename: str):
    print(f"\n[->] Master Worker initiating download for: {filename}")

    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'extracted_binders'))
    os.makedirs(base_dir, exist_ok=True)

    local_zip_path = os.path.join(base_dir, filename)
    extract_dir = os.path.join(base_dir, filename.replace('.zip', '_unpacked'))

    schema_sections = load_schema()

    try:
        s3_client.download_file(BUCKET_NAME, filename, local_zip_path)
        print(f"[->] Download complete. Extracting to {extract_dir}...")

        os.makedirs(extract_dir, exist_ok=True)
        try:
            with zipfile.ZipFile(local_zip_path, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
        except zipfile.BadZipFile as exc:
            print(f"[X] Invalid zip archive for {filename}: {exc}")
            report_data = format_report(filename, schema_sections, [], error_message='Invalid zip archive')
            write_report(report_data)
            return

        pdf_paths = []
        for root, _, files in os.walk(extract_dir):
            for file in files:
                if file.lower().endswith('.pdf'):
                    pdf_paths.append(os.path.join(root, file))

        if not pdf_paths:
            print(f"[X] No PDF documents found inside {filename}.")
            report_data = format_report(filename, schema_sections, [], error_message='No PDF documents found')
            write_report(report_data)
            return

        print(f"[✓] Dispatched {len(pdf_paths)} PDFs to the Celery grid.")

        job = group(process_pdf.s(path) for path in pdf_paths)
        result = job.apply_async()
        completed_tasks = result.join()

        report_data = format_report(filename, schema_sections, completed_tasks)
        write_report(report_data)

        print("\n==========================================")
        print(" 🚨 FINAL AUDIT REPORT: MISSING DOCUMENTS")
        print("==========================================")
        print(f"Filename: {filename}")
        print(f"Found: {report_data['summary']['found']} / {report_data['summary']['total_required']}")
        for m in report_data['missing']:
            print(f" - {m}")

        print(f"[✓] Final report saved to database. Frontend can now read it.")

    except Exception as e:
        print(f"[X] Master Worker Error: {e}")
        report_data = format_report(filename, schema_sections, [], error_message=str(e))
        write_report(report_data)

    finally:
        if os.path.exists(local_zip_path):
            os.remove(local_zip_path)


def start_listening():
    connection = pika.BlockingConnection(pika.ConnectionParameters(host='localhost'))
    channel = connection.channel()
    channel.queue_declare(queue='tail_binder_tasks', durable=True)

    def callback(ch, method, properties, body):
        payload = json.loads(body)
        filename = payload.get('filename')
        if filename:
            download_and_extract(filename)
        ch.basic_ack(delivery_tag=method.delivery_tag)

    print(" [*] Master Worker waiting for Tail Binder triggers. To exit press CTRL+C")
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue='tail_binder_tasks', on_message_callback=callback)
    channel.start_consuming()


if __name__ == '__main__':
    start_listening()
