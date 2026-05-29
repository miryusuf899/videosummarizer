import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "server.settings")

app = Celery("videosummarizer")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
