from datetime import date, datetime
from zoneinfo import ZoneInfo

FUSO_FAZENDA = ZoneInfo("America/Sao_Paulo")


def hoje(agora: datetime | None = None) -> date:
    return agora.astimezone(FUSO_FAZENDA).date() if agora else datetime.now(FUSO_FAZENDA).date()
