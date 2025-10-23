"""
SQLite-backed checkpoint tracking for narration jobs.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional, Set


@dataclass
class JobState:
    job_id: str
    total_pages: int
    last_completed_stage: str
    last_processed_page: int
    resume_token: Optional[str]


class CheckpointManager:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialise_schema()

    # --------------------------------------------------------------------- #
    # schema helpers
    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _initialise_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS job_state (
                    job_id TEXT PRIMARY KEY,
                    total_pages INTEGER NOT NULL,
                    config_snapshot TEXT NOT NULL,
                    last_completed_stage TEXT NOT NULL,
                    last_processed_page INTEGER NOT NULL,
                    resume_token TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS page_progress (
                    job_id TEXT NOT NULL,
                    page_index INTEGER NOT NULL,
                    stage TEXT NOT NULL,
                    PRIMARY KEY (job_id, page_index, stage),
                    FOREIGN KEY (job_id) REFERENCES job_state(job_id)
                )
                """
            )

    # ------------------------------------------------------------------ API
    def initialize_job(
        self,
        job_id: str,
        total_pages: int,
        config_snapshot: Dict,
        resume_token: Optional[str] = None,
    ) -> None:
        payload = json.dumps(config_snapshot or {})
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO job_state (
                    job_id, total_pages, config_snapshot,
                    last_completed_stage, last_processed_page, resume_token
                )
                VALUES (?, ?, ?, 'init', -1, ?)
                """,
                (job_id, total_pages, payload, resume_token),
            )
            conn.execute(
                "DELETE FROM page_progress WHERE job_id = ?",
                (job_id,),
            )

    def get_state(self, job_id: str) -> JobState:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT job_id, total_pages, last_completed_stage,
                       last_processed_page, resume_token
                FROM job_state
                WHERE job_id = ?
                """,
                (job_id,),
            ).fetchone()

        if row is None:
            raise KeyError(f"Unknown job id {job_id}")

        return JobState(
            job_id=row[0],
            total_pages=row[1],
            last_completed_stage=row[2],
            last_processed_page=row[3],
            resume_token=row[4],
        )

    def mark_stage(self, job_id: str, stage: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE job_state SET last_completed_stage = ? WHERE job_id = ?",
                (stage, job_id),
            )

    def mark_page_complete(self, job_id: str, page_index: int, stage: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO page_progress (job_id, page_index, stage)
                VALUES (?, ?, ?)
                """,
                (job_id, page_index, stage),
            )
            conn.execute(
                """
                UPDATE job_state
                SET last_processed_page = MAX(last_processed_page, ?)
                WHERE job_id = ?
                """,
                (page_index, job_id),
            )

    def completed_pages(self, job_id: str) -> Set[int]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT DISTINCT page_index FROM page_progress WHERE job_id = ?",
                (job_id,),
            ).fetchall()
        return {row[0] for row in rows}

    def remaining_pages(self, job_id: str) -> Set[int]:
        state = self.get_state(job_id)
        completed = self.completed_pages(job_id)
        return set(range(state.total_pages)) - completed

    def completed_pages_for_stage(self, job_id: str, stage: str) -> Set[int]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT page_index FROM page_progress WHERE job_id = ? AND stage = ?",
                (job_id, stage),
            ).fetchall()
        return {row[0] for row in rows}

    def remaining_pages_for_stage(self, job_id: str, stage: str) -> Set[int]:
        state = self.get_state(job_id)
        completed = self.completed_pages_for_stage(job_id, stage)
        return set(range(state.total_pages)) - completed

    def load_config_snapshot(self, job_id: str) -> Dict:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT config_snapshot FROM job_state WHERE job_id = ?",
                (job_id,),
            ).fetchone()

        if row is None:
            raise KeyError(f"Unknown job id {job_id}")

        snapshot = row[0] or "{}"
        return json.loads(snapshot)
