from datetime import datetime
import re
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.constants import MESES_MAP, MODALIDADES_COM_HORAS, MODALIDADES_MAP


def _normalize_horas(value: str | int | None) -> str:
    if value is None or str(value).strip() == "":
        return "00:00"
    raw = str(value).strip()
    if re.fullmatch(r"\d{1,4}", raw):
        hours = int(raw)
        return f"{hours:02d}:00"
    match = re.fullmatch(r"(\d{1,4}):([0-5]\d)", raw)
    if match:
        hours = int(match.group(1))
        minutes = int(match.group(2))
        return f"{hours:02d}:{minutes:02d}"
    raise ValueError("Horas deve estar no formato HH:MM (ex.: 15:30 ou 00:00).")


class RelatorioCreate(BaseModel):
    nome: str = Field(..., min_length=3, max_length=255)
    mes: str = Field(..., min_length=4, max_length=30)
    ano: str | None = Field(default=None, max_length=4)
    saiu_no_campo: bool = False
    horas: str | int | None = "00:00"
    estudos: int = Field(default=0, ge=0, le=999)
    modalidade: str | None = "Publicador"
    observacoes: str | None = Field(default=None, max_length=1000)

    @field_validator("nome")
    @classmethod
    def validate_nome_completo(cls, v: str) -> str:
        cleaned = " ".join(v.strip().split())
        parts = [p for p in cleaned.split(" ") if p]
        if len(parts) < 2 or any(len(p) < 2 for p in (parts[0], parts[-1])):
            raise ValueError("Por favor, informe nome e pelo menos um sobrenome.")
        return cleaned

    @field_validator("mes")
    @classmethod
    def validate_mes(cls, v: str) -> str:
        key = v.strip().lower()
        canonical = MESES_MAP.get(key)
        if not canonical:
            raise ValueError("Mês inválido. Informe o nome completo do mês (ex.: Janeiro, Março).")
        return canonical

    @field_validator("ano")
    @classmethod
    def validate_ano(cls, v: str | None) -> str:
        if v is None or not str(v).strip():
            return str(datetime.now().year)
        cleaned = str(v).strip()
        if not re.fullmatch(r"20\d{2}", cleaned):
            raise ValueError("Ano inválido. Utilize 4 dígitos (ex.: 2026).")
        return cleaned

    @field_validator("modalidade")
    @classmethod
    def validate_modalidade(cls, v: str | None) -> str:
        if v is None or not v.strip():
            return "Publicador"
        canonical = MODALIDADES_MAP.get(v.strip().lower())
        if not canonical:
            raise ValueError(
                "Modalidade inválida. Use: Publicador, Pioneiro Auxiliar, Pioneiro Regular, "
                "Pioneiro Especial ou Missionário em Campo."
            )
        return canonical

    @field_validator("observacoes")
    @classmethod
    def validate_observacoes(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        return cleaned if cleaned else None

    @model_validator(mode="after")
    def normalize_fields(self) -> "RelatorioCreate":
        if self.ano is None:
            self.ano = str(datetime.now().year)
        normalized_horas = _normalize_horas(self.horas)
        if self.modalidade not in MODALIDADES_COM_HORAS:
            self.horas = "00:00"
        else:
            self.horas = normalized_horas
        return self


class RelatorioUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=3, max_length=255)
    mes: str | None = Field(default=None, min_length=4, max_length=30)
    ano: str | None = Field(default=None, max_length=4)
    saiu_no_campo: bool | None = None
    horas: str | int | None = None
    estudos: int | None = Field(default=None, ge=0, le=999)
    modalidade: str | None = None
    observacoes: str | None = Field(default=None, max_length=1000)

    @field_validator("nome")
    @classmethod
    def validate_nome(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return RelatorioCreate.validate_nome_completo(v)

    @field_validator("mes")
    @classmethod
    def validate_mes(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return RelatorioCreate.validate_mes(v)

    @field_validator("ano")
    @classmethod
    def validate_ano(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return RelatorioCreate.validate_ano(v)

    @field_validator("modalidade")
    @classmethod
    def validate_modalidade(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return RelatorioCreate.validate_modalidade(v)

    @field_validator("horas")
    @classmethod
    def validate_horas(cls, v: str | int | None) -> str | None:
        if v is None:
            return None
        return _normalize_horas(v)


class RelatorioOut(BaseModel):
    id: int
    nome: str
    mes: str
    ano: str
    saiu_no_campo: bool
    horas: str
    estudos: int
    modalidade: str
    observacoes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class RelatorioPaginatedOut(BaseModel):
    items: list[RelatorioOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class AdminOut(BaseModel):
    id: int
    nome: str
    username: str
    email: str
    is_active: bool
    receive_reports: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    admin: AdminOut


class AdminCreate(BaseModel):
    nome: str = Field(..., min_length=2, max_length=255)
    username: str = Field(..., min_length=3, max_length=100, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    receive_reports: bool = True


class AdminUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=2, max_length=255)
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=6, max_length=128)
    is_active: bool | None = None
    receive_reports: bool | None = None


class ReportRequest(BaseModel):
    mes: str
    ano: str | None = None

    @field_validator("mes")
    @classmethod
    def validate_mes(cls, v: str) -> str:
        return RelatorioCreate.validate_mes(v)

    @field_validator("ano")
    @classmethod
    def validate_ano(cls, v: str | None) -> str:
        return RelatorioCreate.validate_ano(v)


class EmailLogOut(BaseModel):
    id: int
    mes: str
    ano: str
    recipients: str
    status: str
    detail: str | None
    trigger_type: str
    sent_at: datetime

    model_config = {"from_attributes": True}
