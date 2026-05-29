import json
import logging
from celery import shared_task
from asgiref.sync import async_to_sync

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_summary(self, summary_id):
    from apps.summarizer.models import Summary
    from services.ai.router import ai_router
    from services.ai.prompts import SUMMARIZE_SYSTEM, SUMMARIZE_PROMPT

    try:
        summary = Summary.objects.get(id=summary_id)
        summary.status = Summary.Status.PROCESSING
        summary.save()

        text = ""
        if summary.content_link:
            text = summary.content_link.extracted_text
        elif summary.uploaded_file:
            text = summary.uploaded_file.extracted_text

        if not text:
            summary.status = Summary.Status.FAILED
            summary.error_message = "No content to summarize"
            summary.save()
            return

        prompt = SUMMARIZE_PROMPT.format(
            content=text[:8000],
            output_language=summary.output_language,
        )

        response = async_to_sync(ai_router.complete)(prompt, SUMMARIZE_SYSTEM)

        if not response.success:
            raise Exception(response.error)

        try:
            clean = response.content.strip()
            if "```json" in clean:
                clean = clean.split("```json")[1].split("```")[0].strip()
            data = json.loads(clean)
        except Exception:
            data = {
                "short_summary": response.content[:500],
                "key_points": [],
                "insights": [],
                "detailed_summary": response.content,
            }

        summary.short_summary = data.get("short_summary", "")
        summary.detailed_summary = data.get("detailed_summary", "")
        summary.key_points = data.get("key_points", [])
        summary.insights = data.get("insights", [])
        summary.ai_provider_used = response.provider
        summary.status = Summary.Status.DONE
        summary.save()
        logger.info(f"Summary {summary_id} completed using {response.provider}")

    except Summary.DoesNotExist:
        logger.error(f"Summary {summary_id} not found")
    except Exception as exc:
        logger.error(f"Summary {summary_id} failed: {exc}")
        try:
            summary.status = Summary.Status.FAILED
            summary.error_message = str(exc)
            summary.save()
        except Exception:
            pass
        raise self.retry(exc=exc, countdown=60)


@shared_task(bind=True, max_retries=3)
def process_content_link(self, content_link_id):
    from apps.content.models import ContentLink
    import yt_dlp

    try:
        link = ContentLink.objects.get(id=content_link_id)
        link.status = ContentLink.Status.PROCESSING
        link.save()

        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(link.url, download=False)
            link.title = (info.get("title") or "")[:500]
            link.thumbnail = info.get("thumbnail") or ""
            link.duration = info.get("duration")
            description = info.get("description") or ""
            link.extracted_text = description[:10000]

        link.status = ContentLink.Status.DONE
        link.save()
        logger.info(f"ContentLink {content_link_id} processed")

    except ContentLink.DoesNotExist:
        logger.error(f"ContentLink {content_link_id} not found")
    except Exception as exc:
        logger.error(f"ContentLink {content_link_id} failed: {exc}")
        try:
            link.status = ContentLink.Status.FAILED
            link.error_message = str(exc)
            link.save()
        except Exception:
            pass
        raise self.retry(exc=exc, countdown=60)


@shared_task(bind=True, max_retries=3)
def process_uploaded_file(self, file_id):
    from apps.files.models import UploadedFile

    try:
        uploaded = UploadedFile.objects.get(id=file_id)
        uploaded.status = UploadedFile.Status.PROCESSING
        uploaded.save()

        file_path = uploaded.file.path
        text = ""

        if uploaded.file_type == "pdf":
            import pdfplumber
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    text += page.extract_text() or ""

        elif uploaded.file_type == "docx":
            from docx import Document
            doc = Document(file_path)
            text = "\n".join([p.text for p in doc.paragraphs])

        elif uploaded.file_type == "xlsx":
            import openpyxl
            wb = openpyxl.load_workbook(file_path)
            for sheet in wb.sheetnames:
                ws = wb[sheet]
                for row in ws.iter_rows(values_only=True):
                    text += " ".join([str(c) for c in row if c]) + "\n"

        elif uploaded.file_type == "txt":
            with open(file_path, "r", errors="ignore") as f:
                text = f.read()

        elif uploaded.file_type == "image":
            from PIL import Image
            import pytesseract
            img = Image.open(file_path)
            text = pytesseract.image_to_string(img)

        uploaded.extracted_text = text[:50000]
        uploaded.status = UploadedFile.Status.DONE
        uploaded.save()
        logger.info(f"File {file_id} processed, {len(text)} chars extracted")

    except UploadedFile.DoesNotExist:
        logger.error(f"File {file_id} not found")
    except Exception as exc:
        logger.error(f"File {file_id} failed: {exc}")
        try:
            uploaded.status = UploadedFile.Status.FAILED
            uploaded.error_message = str(exc)
            uploaded.save()
        except Exception:
            pass
        raise self.retry(exc=exc, countdown=60)
