MESES_PT: tuple[str, ...] = (
    "Janeiro",
    "Fevereiro",
    "Março",
    "Abril",
    "Maio",
    "Junho",
    "Julho",
    "Agosto",
    "Setembro",
    "Outubro",
    "Novembro",
    "Dezembro",
)

MESES_MAP: dict[str, str] = {
    "janeiro": "Janeiro",
    "fevereiro": "Fevereiro",
    "marco": "Março",
    "março": "Março",
    "abril": "Abril",
    "maio": "Maio",
    "junho": "Junho",
    "julho": "Julho",
    "agosto": "Agosto",
    "setembro": "Setembro",
    "outubro": "Outubro",
    "novembro": "Novembro",
    "dezembro": "Dezembro",
}

MODALIDADES: tuple[str, ...] = (
    "Publicador",
    "Pioneiro Auxiliar",
    "Pioneiro Regular",
    "Pioneiro Especial",
    "Missionário em Campo",
)

MODALIDADES_MAP: dict[str, str] = {
    "publicador": "Publicador",
    "pioneiro auxiliar": "Pioneiro Auxiliar",
    "pioneiro regular": "Pioneiro Regular",
    "pioneiro especial": "Pioneiro Especial",
    "missionario em campo": "Missionário em Campo",
    "missionário em campo": "Missionário em Campo",
}

MODALIDADES_COM_HORAS: frozenset[str] = frozenset(
    {
        "Pioneiro Auxiliar",
        "Pioneiro Regular",
        "Pioneiro Especial",
        "Missionário em Campo",
    }
)


def parse_horas_to_minutes(horas: str | None) -> int:
    """Converte string 'HH:MM' em total de minutos."""
    if not horas:
        return 0
    parts = horas.strip().split(":")
    if len(parts) != 2:
        return 0
    try:
        h = int(parts[0])
        m = int(parts[1])
        return max(0, h * 60 + m)
    except ValueError:
        return 0


def format_minutes_to_horas(total_minutes: int) -> str:
    """Formata total de minutos como 'HH:MM'."""
    total_minutes = max(0, total_minutes)
    hours, minutes = divmod(total_minutes, 60)
    return f"{hours:02d}:{minutes:02d}"
