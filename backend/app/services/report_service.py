from dataclasses import dataclass
from sqlalchemy.orm import Session

from app.constants import (
    MODALIDADES,
    MODALIDADES_COM_HORAS,
    format_minutes_to_horas,
    parse_horas_to_minutes,
)
from app.models import Relatorio


SECTION_LABELS: dict[str, str] = {
    "Publicador": "Publicadores",
    "Pioneiro Auxiliar": "Pioneiros Auxiliares",
    "Pioneiro Regular": "Pioneiros Regulares",
    "Pioneiro Especial": "Pioneiros Especiais",
    "Missionário em Campo": "Missionários em Campo",
}


@dataclass
class SectionSummary:
    modalidade: str
    titulo: str
    include_hours: bool
    registros: list[Relatorio]
    total_usuarios: int
    total_saiu_no_campo: int
    total_estudos: int
    total_horas: str


@dataclass
class ConsolidatedReportData:
    mes: str
    ano: str
    sections: list[SectionSummary]
    total_geral_usuarios: int
    total_geral_saiu_no_campo: int
    total_geral_estudos: int
    total_geral_horas: str


def build_consolidated_data(db: Session, mes: str, ano: str) -> ConsolidatedReportData:
    """Agrupa e totaliza os registros de um mês/ano por modalidade de serviço."""
    rows = (
        db.query(Relatorio)
        .filter(Relatorio.mes == mes, Relatorio.ano == ano)
        .order_by(Relatorio.nome.asc(), Relatorio.created_at.asc())
        .all()
    )

    grouped: dict[str, list[Relatorio]] = {mod: [] for mod in MODALIDADES}
    for row in rows:
        key = row.modalidade if row.modalidade in grouped else "Publicador"
        grouped[key].append(row)

    sections: list[SectionSummary] = []
    grand_users = 0
    grand_field = 0
    grand_studies = 0
    grand_minutes = 0

    for mod in MODALIDADES:
        items = grouped[mod]
        include_hours = mod in MODALIDADES_COM_HORAS
        total_users = len(items)
        total_field = sum(1 for r in items if r.saiu_no_campo)
        total_studies = sum(r.estudos for r in items)
        total_minutes = sum(parse_horas_to_minutes(r.horas) for r in items) if include_hours else 0

        grand_users += total_users
        grand_field += total_field
        grand_studies += total_studies
        grand_minutes += total_minutes

        sections.append(
            SectionSummary(
                modalidade=mod,
                titulo=SECTION_LABELS.get(mod, mod),
                include_hours=include_hours,
                registros=items,
                total_usuarios=total_users,
                total_saiu_no_campo=total_field,
                total_estudos=total_studies,
                total_horas=format_minutes_to_horas(total_minutes),
            )
        )

    return ConsolidatedReportData(
        mes=mes,
        ano=ano,
        sections=sections,
        total_geral_usuarios=grand_users,
        total_geral_saiu_no_campo=grand_field,
        total_geral_estudos=grand_studies,
        total_geral_horas=format_minutes_to_horas(grand_minutes),
    )
