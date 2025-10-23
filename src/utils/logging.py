"""Logging utilities with a job-aware filter."""

from __future__ import annotations

import logging
from typing import Iterable, Optional


class JobContextFilter(logging.Filter):
    def __init__(self, job_id: Optional[str] = None):
        super().__init__()
        self.job_id = job_id or "-"

    def filter(self, record: logging.LogRecord) -> bool:  # pragma: no cover - signature enforced by logging
        current = getattr(record, "job_id", None) or self.job_id
        record.job_id = current
        message = str(record.getMessage())
        if f"job={current}" not in message:
            record.msg = f"[job={current}] {message}"
            record.args = ()
        return True


def configure_logging(force: bool = False, level: int = logging.INFO) -> None:
    root_logger = logging.getLogger()
    if force:
        for handler in list(root_logger.handlers):
            root_logger.removeHandler(handler)

    if any(isinstance(handler, logging.StreamHandler) for handler in root_logger.handlers):
        root_logger.setLevel(level)
        return

    handler = logging.StreamHandler()
    formatter = logging.Formatter("[%(levelname)s] [job=%(job_id)s] %(message)s")
    handler.setFormatter(formatter)
    handler.addFilter(JobContextFilter())

    root_logger.setLevel(level)
    root_logger.addHandler(handler)


def get_logger(name: str, job_id: Optional[str] = None) -> logging.Logger:
    configure_logging()
    logger = logging.getLogger(name)

    # Remove existing JobContextFilter instances so the latest job_id is applied.
    logger.filters = [f for f in logger.filters if not isinstance(f, JobContextFilter)]
    logger.addFilter(JobContextFilter(job_id))

    if not any(isinstance(handler, logging.StreamHandler) for handler in logger.handlers):
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("[%(levelname)s] [job=%(job_id)s] %(message)s"))
        logger.addHandler(handler)

    return logger


def log_resume_summary(
    logger: logging.Logger,
    *,
    completed_pages: Iterable[int],
    remaining_pages: Iterable[int],
) -> None:
    completed_list = sorted(set(completed_pages))
    remaining_list = sorted(set(remaining_pages))
    logger.info(
        "Resume checkpoints: %d completed pages (%s), %d remaining pages (%s)",
        len(completed_list),
        ",".join(str(i) for i in completed_list) or "none",
        len(remaining_list),
        ",".join(str(i) for i in remaining_list) or "none",
    )


__all__ = ["configure_logging", "get_logger", "log_resume_summary"]
