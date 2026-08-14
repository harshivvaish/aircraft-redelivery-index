import pika
import json

def publish_binder_task(zip_filename: str) -> bool:
    try:
        print(f"[⚙] Connecting to RabbitMQ to queue: {zip_filename}...")
        connection = pika.BlockingConnection(pika.ConnectionParameters(host='localhost'))
        channel = connection.channel()

        queue_name = 'tail_binder_tasks'
        channel.queue_declare(queue=queue_name, durable=True)

        payload = {
            "filename": zip_filename,
            "task_type": "IATA_BINDER_AUDIT",
            "status": "PENDING_EXTRACTION"
        }
        
        channel.basic_publish(
            exchange='',
            routing_key=queue_name,
            body=json.dumps(payload),
            properties=pika.BasicProperties(delivery_mode=2)
        )
        print(f"[>] Successfully published task to '{queue_name}': {zip_filename}")
        connection.close()
        return True
    except Exception as e:
        print(f"[X] Publisher Error: Failed to send message to RabbitMQ -> {e}")
        return False

# ==========================================
# ADD THIS BLOCK TO TEST FROM TERMINAL
# ==========================================
if __name__ == "__main__":
    # Simulate a file being passed into the function
    test_file = "gmbp-al-4.1ed"
    publish_binder_task(test_file)