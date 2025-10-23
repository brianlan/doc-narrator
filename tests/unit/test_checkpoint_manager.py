import sqlite3
from pathlib import Path

import pytest


@pytest.fixture
def manager_module():
    import importlib

    return importlib.import_module("checkpoints.manager")


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "checkpoints.db"


def read_raw_state(db_file: Path, job_id: str):
    with sqlite3.connect(db_file) as conn:
        row = conn.execute(
            "SELECT job_id, last_completed_stage, last_processed_page, resume_token "
            "FROM job_state WHERE job_id = ?",
            (job_id,),
        ).fetchone()
    return row


def test_initialize_creates_job_record(manager_module, db_path):
    manager = manager_module.CheckpointManager(db_path)
    manager.initialize_job(
        job_id="job-123",
        total_pages=5,
        config_snapshot={"input": "manual.pdf"},
    )

    state = manager.get_state("job-123")
    assert state.job_id == "job-123"
    assert state.last_completed_stage == "init"
    assert state.last_processed_page == -1
    assert state.resume_token is None
    assert state.total_pages == 5


def test_mark_stage_updates_state(manager_module, db_path):
    manager = manager_module.CheckpointManager(db_path)
    manager.initialize_job("job-123", total_pages=2, config_snapshot={})

    manager.mark_stage("job-123", "images")
    manager.mark_stage("job-123", "text")

    state = manager.get_state("job-123")
    assert state.last_completed_stage == "text"


def test_mark_page_complete_tracks_progress(manager_module, db_path):
    manager = manager_module.CheckpointManager(db_path)
    manager.initialize_job("job-123", total_pages=3, config_snapshot={})

    manager.mark_page_complete("job-123", 0, stage="images")
    manager.mark_page_complete("job-123", 1, stage="images")
    state = manager.get_state("job-123")

    assert state.last_processed_page == 1
    assert manager.completed_pages("job-123") == {0, 1}
    assert manager.remaining_pages("job-123") == {2}


def test_remaining_pages_for_stage_considers_completed_entries(manager_module, db_path):
    manager = manager_module.CheckpointManager(db_path)
    manager.initialize_job("job-456", total_pages=4, config_snapshot={})

    manager.mark_page_complete("job-456", 0, stage="audio")
    manager.mark_page_complete("job-456", 2, stage="text")

    assert manager.completed_pages_for_stage("job-456", "audio") == {0}
    assert manager.remaining_pages_for_stage("job-456", "audio") == {1, 2, 3}
