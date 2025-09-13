from celery import Celery
from backend.worker import celeryconfig


celery_app = Celery("sponsortrack", broker="pyamqp://guest@localhost//")
celery_app.config_from_object(celeryconfig.__name__)
