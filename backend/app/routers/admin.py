from datetime import datetime
import math
import unicodedata
from urllib.parse import quote
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.auth import get_current_admin, hash_password
from app.constants import MESES_MAP, MODALIDADES_COM_HORAS
from app.database import get_db
from app.models import Admin, EmailLog, Relatorio
from app.schemas import (
    AdminCreate,
    AdminOut,
    AdminUpdate,
    EmailLogOut,
    RelatorioCreate,
    RelatorioOut,
    RelatorioPaginatedOut,
    RelatorioUpdate,
    ReportRequest,
)
from app.services.email_service import send_consolidated_report_email
from app.services.pdf_service import generate_consolidated_pdf
from app.services.report_service import build_consolidated_data

router = APIRouter(prefix="/api/admin", tags=["Backoffice"])


def _canonical_mes(mes: str) -> str:
    canonical = MESES_MAP.get(mes.strip().lower())
    if not canonical:
        raise HTTPException(status_code=422, detail="Mês inválido.")
    return canonical


@router.get("/relatorios", response_model=RelatorioPaginatedOut)
def list_relatorios(
    mes: str | None = Query(default=None),
    ano: str | None = Query(default=None),
    nome: str | None = Query(default=None),
    modalidade: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=100),
    db: Session = Depends(get_db),
    _: Admin = Depends(get_current_admin),
) -> RelatorioPaginatedOut:
    query = db.query(Relatorio)

    if mes and mes.strip():
        query = query.filter(Relatorio.mes == _canonical_mes(mes))
    if ano and ano.strip():
        query = query.filter(Relatorio.ano == ano.strip())
    if nome and nome.strip():
        query = query.filter(Relatorio.nome.ilike(f"%{nome.strip()}%"))
    if modalidade and modalidade.strip():
        query = query.filter(Relatorio.modalidade == modalidade.strip())

    total = query.count()
    total_pages = max(1, math.ceil(total / page_size))
    offset = (page - 1) * page_size
    items = (
        query.order_by(Relatorio.created_at.desc(), Relatorio.id.desc())
        .offset(offset)
        .limit(page_size)
        .all()
    )

    return RelatorioPaginatedOut(
        items=[RelatorioOut.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.patch("/relatorios/{relatorio_id}", response_model=RelatorioOut)
def update_relatorio(
    relatorio_id: int,
    payload: RelatorioUpdate,
    db: Session = Depends(get_db),
    _: Admin = Depends(get_current_admin),
) -> Relatorio:
    registro = db.query(Relatorio).filter(Relatorio.id == relatorio_id).first()
    if not registro:
        raise HTTPException(status_code=404, detail="Registro não encontrado.")

    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(registro, field, value)

    if registro.modalidade not in MODALIDADES_COM_HORAS:
        registro.horas = "00:00"

    db.commit()
    db.refresh(registro)
    return registro


@router.delete("/relatorios/{relatorio_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_relatorio(
    relatorio_id: int,
    db: Session = Depends(get_db),
    _: Admin = Depends(get_current_admin),
) -> Response:
    registro = db.query(Relatorio).filter(Relatorio.id == relatorio_id).first()
    if not registro:
        raise HTTPException(status_code=404, detail="Registro não encontrado.")
    db.delete(registro)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/reports/summary")
def get_consolidated_summary(
    mes: str = Query(...),
    ano: str = Query(default_factory=lambda: str(datetime.now().year)),
    db: Session = Depends(get_db),
    _: Admin = Depends(get_current_admin),
) -> dict:
    canonical_mes = _canonical_mes(mes)
    canonical_ano = RelatorioCreate.validate_ano(ano)
    data = build_consolidated_data(db, mes=canonical_mes, ano=canonical_ano)
    return {
        "mes": data.mes,
        "ano": data.ano,
        "total_geral_usuarios": data.total_geral_usuarios,
        "total_geral_saiu_no_campo": data.total_geral_saiu_no_campo,
        "total_geral_horas": data.total_geral_horas,
        "total_geral_estudos": data.total_geral_estudos,
        "sections": [
            {
                "modalidade": s.modalidade,
                "titulo": s.titulo,
                "include_hours": s.include_hours,
                "total_usuarios": s.total_usuarios,
                "total_saiu_no_campo": s.total_saiu_no_campo,
                "total_horas": s.total_horas,
                "total_estudos": s.total_estudos,
            }
            for s in data.sections
        ],
    }


@router.get("/reports/pdf")
def download_consolidated_pdf(
    mes: str = Query(...),
    ano: str = Query(default_factory=lambda: str(datetime.now().year)),
    db: Session = Depends(get_db),
    _: Admin = Depends(get_current_admin),
) -> Response:
    canonical_mes = _canonical_mes(mes)
    canonical_ano = RelatorioCreate.validate_ano(ano)
    data = build_consolidated_data(db, mes=canonical_mes, ano=canonical_ano)
    pdf_bytes = generate_consolidated_pdf(data)
    ascii_mes = (
        unicodedata.normalize("NFKD", canonical_mes)
        .encode("ascii", "ignore")
        .decode("ascii")
        .lower()
    )
    ascii_filename = f"relatorio-consolidado-{ascii_mes}-{canonical_ano}.pdf"
    utf8_filename = quote(f"relatorio-consolidado-{canonical_mes.lower()}-{canonical_ano}.pdf")

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{ascii_filename}"; filename*=UTF-8\'\'{utf8_filename}'
            )
        },
    )


@router.post("/reports/send-email", response_model=EmailLogOut)
def trigger_report_email(
    payload: ReportRequest,
    db: Session = Depends(get_db),
    _: Admin = Depends(get_current_admin),
) -> EmailLog:
    return send_consolidated_report_email(
        db,
        mes=payload.mes,
        ano=payload.ano or str(datetime.now().year),
        trigger_type="manual",
    )


@router.get("/email-logs", response_model=list[EmailLogOut])
def list_email_logs(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: Admin = Depends(get_current_admin),
) -> list[EmailLog]:
    return db.query(EmailLog).order_by(EmailLog.sent_at.desc(), EmailLog.id.desc()).limit(limit).all()


@router.get("/admins", response_model=list[AdminOut])
def list_admins(
    db: Session = Depends(get_db),
    _: Admin = Depends(get_current_admin),
) -> list[Admin]:
    return db.query(Admin).order_by(Admin.id.asc()).all()


@router.post("/admins", response_model=AdminOut, status_code=status.HTTP_201_CREATED)
def create_admin(
    payload: AdminCreate,
    db: Session = Depends(get_db),
    _: Admin = Depends(get_current_admin),
) -> Admin:
    username = payload.username.strip()
    email = payload.email.strip().lower()

    if db.query(Admin).filter(Admin.username == username).first():
        raise HTTPException(status_code=409, detail="Nome de usuário já cadastrado.")
    if db.query(Admin).filter(Admin.email == email).first():
        raise HTTPException(status_code=409, detail="E-mail já cadastrado.")

    admin = Admin(
        nome=payload.nome.strip(),
        username=username,
        email=email,
        password_hash=hash_password(payload.password),
        is_active=True,
        receive_reports=payload.receive_reports,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


@router.patch("/admins/{admin_id}", response_model=AdminOut)
def update_admin(
    admin_id: int,
    payload: AdminUpdate,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin),
) -> Admin:
    admin = db.query(Admin).filter(Admin.id == admin_id).first()
    if not admin:
        raise HTTPException(status_code=404, detail="Administrador não encontrado.")

    if payload.is_active is False and admin.id == current_admin.id:
        raise HTTPException(status_code=400, detail="Você não pode desativar sua própria conta.")

    if payload.nome is not None:
        admin.nome = payload.nome.strip()
    if payload.email is not None:
        normalized_email = payload.email.strip().lower()
        conflict = db.query(Admin).filter(Admin.email == normalized_email, Admin.id != admin_id).first()
        if conflict:
            raise HTTPException(status_code=409, detail="E-mail já utilizado por outro administrador.")
        admin.email = normalized_email
    if payload.password is not None:
        admin.password_hash = hash_password(payload.password)
    if payload.is_active is not None:
        admin.is_active = payload.is_active
    if payload.receive_reports is not None:
        admin.receive_reports = payload.receive_reports

    db.commit()
    db.refresh(admin)
    return admin


@router.delete("/admins/{admin_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_admin(
    admin_id: int,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin),
) -> Response:
    if admin_id == current_admin.id:
        raise HTTPException(status_code=400, detail="Você não pode remover sua própria conta.")

    admin = db.query(Admin).filter(Admin.id == admin_id).first()
    if not admin:
        raise HTTPException(status_code=404, detail="Administrador não encontrado.")

    db.delete(admin)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
