import logging

import pytest


@pytest.fixture
def logging_module():
    import importlib

    module = importlib.import_module("utils.logging")
    module.configure_logging(force=True)
    return module


def test_logger_includes_job_context(logging_module, caplog):
    logger = logging_module.get_logger("runner", job_id="job-42")

    with caplog.at_level(logging.INFO):
        logger.info("started stage")

    assert any("job-42" in message for message in caplog.messages)


def test_configure_logging_idempotent(logging_module):
    logging_module.configure_logging(force=True)
    logging_module.configure_logging(force=True)

    logger = logging_module.get_logger("runner")
    handlers = [h for h in logger.handlers if isinstance(h, logging.StreamHandler)]
    assert len(handlers) == 1
