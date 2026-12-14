from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import BigInteger, Boolean, Date, DateTime, ForeignKey, Identity, Numeric, String, Text, false, func
from sqlalchemy.dialects.postgresql import ARRAY, ENUM, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


papel = ENUM("produtor", "agronomo", name="papel_usuario", create_type=False)
status = ENUM("aprovada", "pendente", "recusada", name="status_aplicacao", create_type=False)
origem = ENUM("manual", "agente", name="origem_registro", create_type=False)


class Usuario(Base):
    __tablename__ = "usuarios"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    nome: Mapped[str] = mapped_column(Text)
    email: Mapped[str] = mapped_column(Text, unique=True)
    senha_hash: Mapped[str] = mapped_column(Text)
    papel: Mapped[str] = mapped_column(papel)
    cadastrado_por: Mapped[UUID | None] = mapped_column(ForeignKey("usuarios.id"))
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Fazenda(Base):
    __tablename__ = "fazendas"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    nome: Mapped[str] = mapped_column(Text)
    municipio: Mapped[str] = mapped_column(Text)
    uf: Mapped[str] = mapped_column(String(2))
    produtor_id: Mapped[UUID] = mapped_column(ForeignKey("usuarios.id"))
    agronomo_id: Mapped[UUID | None] = mapped_column(ForeignKey("usuarios.id"))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Talhao(Base):
    __tablename__ = "talhoes"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    fazenda_id: Mapped[UUID] = mapped_column(ForeignKey("fazendas.id"))
    nome: Mapped[str] = mapped_column(Text)
    area_ha: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    cultura: Mapped[str] = mapped_column(Text, server_default="café")
    variedade: Mapped[str | None] = mapped_column(Text)
    ano_plantio: Mapped[int | None]


class Produto(Base):
    __tablename__ = "produtos"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    nome_comercial: Mapped[str] = mapped_column(Text)
    ingrediente_ativo: Mapped[str] = mapped_column(Text)
    registro_mapa: Mapped[str | None] = mapped_column(Text)
    fabricante: Mapped[str | None] = mapped_column(Text)
    unidade: Mapped[str] = mapped_column(Text)
    exemplo: Mapped[bool] = mapped_column(default=False)


class RegraBula(Base):
    __tablename__ = "regras_bula"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    produto_id: Mapped[UUID] = mapped_column(ForeignKey("produtos.id"))
    cultura: Mapped[str] = mapped_column(Text)
    praga: Mapped[str] = mapped_column(Text)
    dose_max_ha: Mapped[Decimal] = mapped_column(Numeric(10, 3))
    max_aplicacoes: Mapped[int | None]
    carencia_dias: Mapped[int]
    pagina_bula: Mapped[int | None]
    fonte_url: Mapped[str | None] = mapped_column(Text)
    alvo_cientifico: Mapped[str | None] = mapped_column(Text)
    dose_bula: Mapped[str | None] = mapped_column(Text)
    limite_bula: Mapped[str | None] = mapped_column(Text)
    revisada: Mapped[bool] = mapped_column(default=False)
    revisada_por: Mapped[UUID | None] = mapped_column(ForeignKey("usuarios.id"))


class Estoque(Base):
    __tablename__ = "estoque"
    fazenda_id: Mapped[UUID] = mapped_column(ForeignKey("fazendas.id"), primary_key=True)
    produto_id: Mapped[UUID] = mapped_column(ForeignKey("produtos.id"), primary_key=True)
    quantidade: Mapped[Decimal] = mapped_column(Numeric(12, 3))


class Aplicacao(Base):
    __tablename__ = "aplicacoes"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    talhao_id: Mapped[UUID] = mapped_column(ForeignKey("talhoes.id"))
    produto_id: Mapped[UUID] = mapped_column(ForeignKey("produtos.id"))
    praga_alvo: Mapped[str | None] = mapped_column(Text)
    dose_ha: Mapped[Decimal] = mapped_column(Numeric(10, 3))
    data_aplicacao: Mapped[date] = mapped_column(Date)
    planejada: Mapped[bool] = mapped_column(Boolean, server_default=false())
    executada_em: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(status)
    origem: Mapped[str] = mapped_column(origem)
    motivos_pendencia: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    motivo_recusa: Mapped[str | None] = mapped_column(Text)
    observacao: Mapped[str | None] = mapped_column(Text)
    criado_por: Mapped[UUID] = mapped_column(ForeignKey("usuarios.id"))
    revisado_por: Mapped[UUID | None] = mapped_column(ForeignKey("usuarios.id"))
    revisado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Ocorrencia(Base):
    __tablename__ = "ocorrencias"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    talhao_id: Mapped[UUID] = mapped_column(ForeignKey("talhoes.id"))
    praga: Mapped[str] = mapped_column(Text)
    severidade: Mapped[str] = mapped_column(Text)
    observada_em: Mapped[date]
    observacao: Mapped[str | None] = mapped_column(Text)
    origem: Mapped[str] = mapped_column(origem)
    criado_por: Mapped[UUID] = mapped_column(ForeignKey("usuarios.id"))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Auditoria(Base):
    __tablename__ = "auditoria"
    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    usuario_id: Mapped[UUID | None] = mapped_column(ForeignKey("usuarios.id"))
    origem: Mapped[str] = mapped_column(origem)
    ferramenta: Mapped[str | None] = mapped_column(Text)
    acao: Mapped[str] = mapped_column(Text)
    entidade: Mapped[str] = mapped_column(Text)
    entidade_id: Mapped[str | None] = mapped_column(Text)
    antes: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    depois: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Interesse(Base):
    __tablename__ = "interesses"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    nome: Mapped[str] = mapped_column(Text)
    whatsapp: Mapped[str] = mapped_column(Text)
    municipio: Mapped[str | None] = mapped_column(String(120))
    uf: Mapped[str | None] = mapped_column(String(2))
    agronomo_id: Mapped[UUID] = mapped_column(ForeignKey("usuarios.id"))
    status: Mapped[str] = mapped_column(Text, server_default="novo")
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    contatado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
