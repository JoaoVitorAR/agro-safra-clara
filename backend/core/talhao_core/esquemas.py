from datetime import date
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID
from pydantic import BaseModel, Field, StringConstraints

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
