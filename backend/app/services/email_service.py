from email.message import EmailMessage
from email.utils import formataddr
import logging
import smtplib
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Admin, EmailLog
from app.services.pdf_service import generate_consolidated_pdf
from app.services.report_service import ConsolidatedReportData, build_consolidated_data

logger = logging.getLogger(__name__)


def _build_html_body(data: ConsolidatedReportData) -> str:
    rows_html = []
    for sec in data.sections:
        horas_col = sec.total_horas if sec.include_hours else "—"
        rows_html.append(
            f"<tr>"
            f"<td style='padding:8px;border:1px solid #cbd5e1;'>{sec.titulo}</td>"
            f"<td style='padding:8px;border:1px solid #cbd5e1;text-align:center;'>{sec.total_usuarios}</td>"
            f"<td style='padding:8px;border:1px solid #cbd5e1;text-align:center;'>{sec.total_saiu_no_campo}</td>"
            f"<td style='padding:8px;border:1px solid #cbd5e1;text-align:center;'>{horas_col}</td>"
            f"<td style='padding:8px;border:1px solid #cbd5e1;text-align:center;'>{sec.total_estudos}</td>"
            f"</tr>"
        )

    return f"""
    <html>
      <body style="font-family: Arial, sans-serif; color: #1e293b; line-height: 1.5;">
        <h2 style="color: #1b3b5f;">Relatório Consolidado de Serviço de Campo — {data.mes}/{data.ano}</h2>
        <p>Olá! Segue em anexo o relatório consolidado em PDF referente ao mês de <strong>{data.mes} de {data.ano}</strong>.</p>
        <table style="border-collapse: collapse; width: 100%; max-width: 640px; margin: 16px 0;">
          <thead>
            <tr style="background: #1b3b5f; color: #ffffff;">
              <th style="padding:8px;border:1px solid #cbd5e1;text-align:left;">Perfil</th>
              <th style="padding:8px;border:1px solid #cbd5e1;">Usuários</th>
              <th style="padding:8px;border:1px solid #cbd5e1;">Saíram no campo</th>
              <th style="padding:8px;border:1px solid #cbd5e1;">Horas</th>
              <th style="padding:8px;border:1px solid #cbd5e1;">Estudos</th>
            </tr>
          </thead>
          <tbody>
            {''.join(rows_html)}
          </tbody>
          <tfoot>
            <tr style="background: #e2e8f0; font-weight: bold;">
              <td style="padding:8px;border:1px solid #cbd5e1;">Total Geral</td>
              <td style="padding:8px;border:1px solid #cbd5e1;text-align:center;">{data.total_geral_usuarios}</td>
              <td style="padding:8px;border:1px solid #cbd5e1;text-align:center;">{data.total_geral_saiu_no_campo}</td>
              <td style="padding:8px;border:1px solid #cbd5e1;text-align:center;">{data.total_geral_horas}</td>
              <td style="padding:8px;border:1px solid #cbd5e1;text-align:center;">{data.total_geral_estudos}</td>
            </tr>
          </tfoot>
        </table>
        <p style="font-size: 13px; color: #64748b;">Mensagem enviada automaticamente pelo sistema JWHelper.</p>
      </body>
    </html>
    """


def _send_smtp_message(msg: EmailMessage) -> None:
    settings = get_settings()
    if settings.smtp_use_ssl:
        with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=30) as server:
            if settings.smtp_user and settings.smtp_password:
                server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)
        return

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as server:
        if settings.smtp_use_tls:
            server.starttls()
        if settings.smtp_user and settings.smtp_password:
            server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(msg)


def send_consolidated_report_email(
    db: Session,
    mes: str,
    ano: str,
    trigger_type: str = "manual",
) -> EmailLog:
    """Gera o PDF consolidado e envia por e-mail para os administradores habilitados."""
    settings = get_settings()
    admins = (
        db.query(Admin)
        .filter(Admin.is_active.is_(True), Admin.receive_reports.is_(True))
        .all()
    )
    recipient_emails = [a.email for a in admins if a.email]

    if not recipient_emails:
        log = EmailLog(
            mes=mes,
            ano=ano,
            recipients="",
            status="skipped",
            detail="Nenhum administrador ativo configurado para receber relatórios.",
            trigger_type=trigger_type,
        )
        db.add(log)
        db.commit()
        db.refresh(log)
        return log

    data = build_consolidated_data(db, mes=mes, ano=ano)
    pdf_bytes = generate_consolidated_pdf(data)
    filename = f"relatorio-consolidado-{mes.lower()}-{ano}.pdf"

    msg = EmailMessage()
    msg["Subject"] = f"Relatório Consolidado de Campo - {mes}/{ano}"
    msg["From"] = formataddr((settings.smtp_from_name, settings.smtp_from_email))
    msg["To"] = ", ".join(recipient_emails)

    plain_lines = [
        f"Relatório Consolidado de Serviço de Campo - {mes}/{ano}",
        "",
        f"Total geral de registros: {data.total_geral_usuarios}",
        f"Total que saiu no campo: {data.total_geral_saiu_no_campo}",
        f"Total de horas: {data.total_geral_horas}",
        f"Total de estudos: {data.total_geral_estudos}",
        "",
        "O relatório completo em PDF segue em anexo.",
    ]
    msg.set_content("\n".join(plain_lines))
    msg.add_alternative(_build_html_body(data), subtype="html")
    msg.add_attachment(
        pdf_bytes,
        maintype="application",
        subtype="pdf",
        filename=filename,
    )

    try:
        _send_smtp_message(msg)
        log = EmailLog(
            mes=mes,
            ano=ano,
            recipients=", ".join(recipient_emails),
            status="sent",
            detail=f"Enviado com sucesso ({data.total_geral_usuarios} registro(s) consolidado(s)).",
            trigger_type=trigger_type,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Falha ao enviar relatório consolidado por e-mail")
        log = EmailLog(
            mes=mes,
            ano=ano,
            recipients=", ".join(recipient_emails),
            status="error",
            detail=str(exc),
            trigger_type=trigger_type,
        )

    db.add(log)
    db.commit()
    db.refresh(log)
    return log
