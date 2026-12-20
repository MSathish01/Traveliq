import asyncio
from opsdesk.backend.app.core.database import SessionLocal
from opsdesk.backend.app.core.logging import logger
from opsdesk.backend.app.sla.service import recalculate_all_open_slas


def run_sla_scheduler_once() -> int:
    """Recalculates SLA state for all open tickets in a single database session."""
    db = SessionLocal()
    try:
        results = recalculate_all_open_slas(db)
        return len(results)
    finally:
        db.close()


async def sla_scheduler_loop(interval_seconds: int = 60) -> None:
    """Background loop that recalculates open ticket SLAs every minute."""
    logger.info("Starting 1-minute SLA background scheduler.")
    while True:
        try:
            await asyncio.sleep(interval_seconds)
            count = run_sla_scheduler_once()
            logger.debug(f"SLA scheduler recalculated {count} open tickets.")
        except asyncio.CancelledError:
            logger.info("Stopping 1-minute SLA background scheduler.")
            raise
        except Exception as exc:
            logger.warning(f"SLA scheduler tick failed: {exc}")
