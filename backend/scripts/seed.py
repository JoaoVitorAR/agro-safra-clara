from talhao_core.auditoria import Contexto
from talhao_core.db import SessionLocal
from talhao_core.servicos.exemplos import criar_exemplos


if __name__ == "__main__":
    with SessionLocal() as db:
        criar_exemplos(db, Contexto(None, "manual"))
    print("Dados de demonstração e referências de bula disponíveis.")
