from datetime import datetime
import logging
from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import get_settings
from app.constants import MESES_PT
from app.database import SessionLocal
from app.services.email_service import send_consolidated_report_email

logger = logging.getLogger(__name__)
_scheduler: BackgroundScheduler | None = None


def run_monthly_report_job() -> None:
    """Executa o envio mensal consolidado referente ao mês corrente."""
    settings = get_settings()
    now = datetime.now(ZoneInfo(settings.scheduler_timezone))
    mes = MESES_PT[now.month - 1]
    ano = str(now.year)

    logger.info("Executando envio agendado do relatório consolidado para %s/%s", mes, ano)
    with SessionLocal() as db:
        send_consolidated_report_email(db, mes=mes, ano=ano, trigger_type="scheduled")


def start_scheduler() -> None:
    global _scheduler
    settings = get_settings()
    if not settings.scheduler_enabled:
        logger.info("Agendador desabilitado por configuração.")
        return

    if _scheduler and _scheduler.running:
        return

    _scheduler = BackgroundScheduler(timezone=settings.scheduler_timezone)
    trigger = CronTrigger(
        day=settings.scheduler_days,
        hour=settings.scheduler_hour,
        minute=settings.scheduler_minute,
        timezone=settings.scheduler_timezone,
    )
    _scheduler.add_job(
        run_monthly_report_job,
        trigger=trigger,
        id="monthly_consolidated_report",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info(
        "Agendador iniciado: dias %s às %02d:%02d (%s)",
        settings.scheduler_days,
        settings.scheduler_hour,
        settings.scheduler_minute,
        settings.scheduler_timezone,
    )


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        _scheduler = None
