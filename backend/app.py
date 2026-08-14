import os
import json
from flask import Flask, request, jsonify
from flask_cors import CORS
from minio_client import generate_upload_url
from rabbit_publisher import publish_binder_task

app = Flask(__name__)
CORS(app)


@app.route('/api/v1/upload-url', methods=['POST'])
def get_upload_url():
    data = request.get_json()
    if not data or 'filename' not in data:
        return jsonify({"error": "Filename is required"}), 400

    filename = data['filename']
    presigned_url = generate_upload_url(filename)

    if presigned_url:
        return jsonify({
            "upload_url": presigned_url,
            "filename": filename
        }), 200
    else:
        return jsonify({"error": "Failed to generate storage authentication"}), 500


@app.route('/api/v1/trigger-processing', methods=['POST'])
def trigger_processing():
    data = request.get_json()
    filename = data.get('filename')

    if not filename:
        return jsonify({"error": "Filename is required"}), 400

    # Clear out any old audit results before starting a new one
    db_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'missing_docs.json')
    if os.path.exists(db_file):
        os.remove(db_file)

    success = publish_binder_task(filename)

    if success:
        return jsonify({"message": "Task queued for processing successfully"}), 200
    else:
        return jsonify({"error": "Failed to queue task"}), 500


@app.route('/api/v1/audit-results', methods=['GET'])
def get_audit_results():
    db_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'missing_docs.json')

    if os.path.exists(db_file):
        with open(db_file, 'r') as f:
            data = json.load(f)
        return jsonify(data), 200
    else:
        # File isn't created yet, meaning the AI is still processing
        return jsonify({"status": "processing"}), 202


@app.route('/api/v1/schema', methods=['GET'])
def get_schema():
    """Serves the golden schema of required documents so the UI can render
    the full checklist (e.g. while an audit is still processing)."""
    schema_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'workers', 'document_schema.json')

    if os.path.exists(schema_file):
        with open(schema_file, 'r') as f:
            return jsonify(json.load(f)), 200
    else:
        return jsonify({"error": "Schema file not found"}), 404


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)