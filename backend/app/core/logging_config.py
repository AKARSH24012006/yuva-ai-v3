"""
Structured (JSON) logging setup via structlog. Configured once at import
time from app.main; every `logging.getLogger(...)` call elsewhere in the
codebase (app.tools, uvicorn, sqlalchemy) is routed through structlog's
processors so log output is consistently structured JSON in production,
not a mix of plain strings — needed for any real log aggregation
(CloudWatch/Datadog/ELK) to parse fields instead of regexing them.
"""
import logging
import sys

import structlog

from app.core.config import settings


def configure_logging() -> None:
    log_level = logging.DEBUG if settings.DEBUG else logging.INFO

    logging.basicConfig(format="%(message)s", stream=sys.stdout, level=log_level)

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            # Human-readable console output in local/debug, JSON in
            # staging/production — same logger calls either way.
            structlog.dev.ConsoleRenderer() if settings.DEBUG else structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


logger = structlog.get_logger("yuva")
