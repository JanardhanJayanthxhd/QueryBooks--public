from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import text

from src.core.database import engine
from src.core.log import get_logger
from src.workers.queue import procrastinate_app

logger = get_logger(__name__)


def init_schema() -> None:
    """Apply Alembic migrations when appropriate and ensure the Procrastinate schema exists."""
    with engine.connect() as conn:
        alembic_tbl, user_tbl, proc_tbl = conn.execute(
            text(
                "SELECT to_regclass('public.alembic_version'), "
                "to_regclass('public.\"user\"'), "
                "to_regclass('public.procrastinate_jobs')"
            )
        ).one()

    if alembic_tbl is not None or user_tbl is None:
        alembic_ini = Path(__file__).resolve().parents[2] / "alembic.ini"
        logger.info("Applying Alembic migrations from %s", alembic_ini)
        command.upgrade(Config(str(alembic_ini)), "head")
    else:
        logger.info(
            "Skipping Alembic upgrade: existing schema detected without alembic_version"
        )

    if proc_tbl is None:
        logger.info("Applying Procrastinate schema")
        with procrastinate_app.open():
            procrastinate_app.schema_manager.apply_schema()
    else:
        logger.info("Procrastinate schema already present")


if __name__ == "__main__":
    init_schema()
