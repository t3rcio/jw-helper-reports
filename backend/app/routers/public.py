from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.constants import MESES_PT, MODALIDADES
from app.database import get_db
from app.models import Relatorio
from app.schemas import RelatorioCreate, RelatorioOut

router = APIRouter(prefix="/api", tags=["Público"])


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/meta")
def get_form_metadata() -> dict:
    return {
        "meses": list(MESES_PT),
        "modalidades": list(MODALIDADES),
    }


@router.post("/relatorios", response_model=RelatorioOut, status_code=status.HTTP_201_CREATED)
def submit_relatorio(payload: RelatorioCreate, db: Session = Depends(get_db)) -> Relatorio:
    registro = Relatorio(
        nome=payload.nome,
        mes=payload.mes,
        ano=payload.ano,
        saiu_no_campo=payload.saiu_no_campo,
        horas=payload.horas,
        estudos=payload.estudos,
        modalidade=payload.modalidade or "Publicador",
        observacoes=payload.observacoes,
    )
    db.add(registro)
    db.commit()
    db.refresh(registro)
    return registro
