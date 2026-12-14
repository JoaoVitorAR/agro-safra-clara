import re
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID
from pydantic import BaseModel, Field, StringConstraints, field_validator

Texto = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Quantidade = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=3)]
Cultura = Literal["café", "milho", "soja", "cana-de-açúcar", "algodão", "feijão", "arroz irrigado", "trigo", "girassol"]

class LoginEntrada(BaseModel):
    email: Texto
    senha: str

class ProdutorEntrada(LoginEntrada):
    nome: Texto
    senha: Annotated[str, Field(min_length=8, max_length=256)]

class FazendaEntrada(BaseModel):
    nome: Texto
    municipio: Texto
    uf: Annotated[str, StringConstraints(pattern=r"^[A-Z]{2}$")]
    produtor_id: UUID

class TalhaoEntrada(BaseModel):
    nome: Texto
    area_ha: Annotated[Decimal, Field(gt=0, max_digits=8, decimal_places=2)]
    cultura: Cultura = "café"
    variedade: str | None = None
    ano_plantio: int | None = None

class EntradaEstoque(BaseModel):
    produto_id: UUID
    quantidade: Quantidade

class AjusteEstoque(BaseModel):
    quantidade: Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=3)]

class OcorrenciaEntrada(BaseModel):
    talhao_id: UUID
    praga: Texto
    severidade: Literal["baixa", "media", "alta"]
    observada_em: date
    observacao: str | None = None

class AplicacaoEntrada(BaseModel):
    talhao_id: UUID
    produto_id: UUID
    praga_alvo: str | None = None
    dose_ha: Quantidade
    data_aplicacao: date
    observacao: str | None = None

class Validacao(BaseModel):
    aprovada: bool
    motivos_pendencia: list[str]

class RecusaEntrada(BaseModel):
    motivo: Texto

class AprovacaoEntrada(BaseModel):
    conferiu_bula: bool = False

class ExecucaoEntrada(BaseModel):
    executada_em: date


def normalizar_whatsapp(valor: str) -> str:
    erro = "Informe um número brasileiro com DDD."
    if not re.fullmatch(r"\+?[0-9 ().-]+", valor):
        raise ValueError(erro)
    digitos = re.sub(r"[^0-9]", "", valor)
    if len(digitos) in (12, 13) and digitos.startswith("55"):
        digitos = digitos[2:]
    elif valor.startswith("+"):
        raise ValueError(erro)
    if not re.fullmatch(r"[1-9][0-9]{9,10}", digitos):
        raise ValueError(erro)
    return "55" + digitos


class InteresseEntrada(BaseModel):
    nome: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
    whatsapp: Annotated[str, StringConstraints(strip_whitespace=True, max_length=32)]
    municipio: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
    uf: Literal["AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
                "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"]

    @field_validator("whatsapp")
    @classmethod
    def validar_whatsapp(cls, valor: str) -> str:
        return normalizar_whatsapp(valor)
