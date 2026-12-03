from celery import Celery
import os
from dotenv import load_dotenv

load_dotenv()

celery_app = Celery(
    "worker",
    broker=os.getenv("REDIS_URL"),
    backend=os.getenv("REDIS_URL")
)

@celery_app.task
def send_notification(email: str, note_title: str):
    print(f"Отправлено уведомление на {email}: создана заметка '{note_title}'")
    return f"Уведомление для {email} отправлено"