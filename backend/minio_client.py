import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

# Configuration matching our Docker setup
MINIO_ENDPOINT = 'http://localhost:9000' # Note: Port 9000 is the API, 9001 is the UI
ACCESS_KEY = 'admin'
SECRET_KEY = 'SuperSecretPassword123'
BUCKET_NAME = 'tail-binders'

# Initialize the S3 client to point to our local MinIO server
s3_client = boto3.client(
    's3',
    endpoint_url=MINIO_ENDPOINT,
    aws_access_key_id=ACCESS_KEY,
    aws_secret_access_key=SECRET_KEY,
    config=Config(signature_version='s3v4'),
    region_name='us-east-1' # Required by boto3, even for local MinIO
)

def generate_upload_url(filename: str, expiration=3600) -> str:
    """
    Generates a secure, temporary URL that allows the frontend to upload 
    a file directly into the MinIO bucket, completely bypassing Flask.
    """
    try:
        response = s3_client.generate_presigned_url(
            'put_object',
            Params={
                'Bucket': BUCKET_NAME,
                'Key': filename
            },
            ExpiresIn=expiration # The link expires in 1 hour
        )
        return response
    except ClientError as e:
        print(f"Error generating presigned URL: {e}")
        return None