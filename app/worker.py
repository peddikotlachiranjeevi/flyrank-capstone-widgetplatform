import logging
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import or_, select

from app.db.session import SessionLocal
from app.models.background_job import BackgroundJob

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("widget-worker")

MAX_ATTEMPTS = 5


def process_one_job() -> bool:
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        job = db.scalar(
            select(BackgroundJob)
            .where(
                BackgroundJob.status == "pending",
                or_(
                    BackgroundJob.next_retry_at.is_(None),
                    BackgroundJob.next_retry_at <= now,
                ),
            )
            .order_by(BackgroundJob.created_at)
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        if job is None:
            return False

        try:
            if job.job_type != "submission_notification":
                raise ValueError(f"Unsupported job type: {job.job_type}")

            # Safe notification placeholder: no visitor PII is written to logs.
            # Email/webhook providers can be connected here later.
            logger.info("Notification processed for submission %s", job.submission_id)
            job.status = "succeeded"
            job.last_error = None
            job.next_retry_at = None
            db.commit()
        except Exception as exc:
            job.attempts += 1
            job.last_error = type(exc).__name__
            if job.attempts >= MAX_ATTEMPTS:
                job.status = "failed"
                job.next_retry_at = None
            else:
                job.status = "pending"
                job.next_retry_at = now + timedelta(seconds=min(30 * (2 ** (job.attempts - 1)), 1800))
            db.commit()
            logger.warning("Job %s failed; attempt %s", job.id, job.attempts)
        return True
    except Exception:
        db.rollback()
        logger.exception("Background worker database error")
        return False
    finally:
        db.close()


def main():
    logger.info("Widget background worker started")
    while True:
        if not process_one_job():
            time.sleep(2)


if __name__ == "__main__":
    main()
