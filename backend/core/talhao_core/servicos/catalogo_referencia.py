from dataclasses import dataclass


@dataclass(frozen=True)
class AlvoNaBula:
    cultura: str
    praga: str
    cientifico: str
    dose_bula: str
    maximo_litros: str
    carencia_dias: int
    limite_bula: str
    pagina: int


@dataclass(frozen=True)
class ProdutoNaBula:
    nome: str
    registro: str
    ativo: str
    fonte: str
    alvos: tuple[AlvoNaBula, ...]


CATALOGO = (
    ProdutoNaBula(
        "Priori Xtra", "04903", "Azoxistrobina + ciproconazol",
        "https://www.adapar.pr.gov.br/sites/adapar/files/documento/2026-06/priori_xtra.pdf",
        (
            AlvoNaBula("café", "Ferrugem", "Hemileia vastatrix",
                       "500 mL/ha com intervalo de 60 dias ou 750 mL/ha com intervalo de 90 dias",
                       "0.750", 30, "Até 3 por safra no esquema de 60 dias ou 2 no de 90 dias", 5),
            AlvoNaBula("milho", "Cercosporiose", "Cercospora zeae-maydis",
                       "300 mL/ha", "0.300", 42, "2 aplicações conforme a bula", 13),
            AlvoNaBula("soja", "Crestamento-foliar", "Cercospora kikuchii",
                       "300 mL/ha", "0.300", 30, "2 aplicações conforme a bula", 14),
            AlvoNaBula("cana-de-açúcar", "Ferrugem-alaranjada", "Puccinia kuehnii",
                       "500 mL/ha na modalidade foliar", "0.500", 30, "Limite da tabela foliar: 6 aplicações", 6),
            AlvoNaBula("algodão", "Ramulose", "Colletotrichum gossypii var. cephalosporioides",
                       "300 mL/ha", "0.300", 30, "3 aplicações conforme a bula", 4),
            AlvoNaBula("arroz irrigado", "Queima-das-bainhas", "Rhizoctonia solani",
                       "300 mL/ha", "0.300", 30, "3 aplicações conforme a bula", 4),
            AlvoNaBula("trigo", "Ferrugem-da-folha", "Puccinia triticina",
                       "300 mL/ha", "0.300", 30, "2 aplicações conforme a bula", 14),
            AlvoNaBula("girassol", "Mancha-de-alternaria", "Alternaria helianthi",
                       "250 mL/ha", "0.250", 21, "2 aplicações conforme a bula", 10),
        ),
    ),
    ProdutoNaBula(
        "Priori Top", "04313", "Azoxistrobina + difenoconazol",
        "https://www.adapar.pr.gov.br/sites/adapar/files/documento/2026-09/priori_top.pdf",
        (AlvoNaBula("feijão", "Antracnose", "Colletotrichum lindemuthianum",
                    "400 a 500 mL/ha na linha da cultura Feijão", "0.500", 14,
                    "4 aplicações conforme a bula", 12),),
    ),
    ProdutoNaBula(
        "Karate Zeon 50 CS", "01700", "Lambda-cialotrina",
        "https://www.syngenta.com.br/sites/g/files/kgtney466/files/media/document/2026/05/29/"
        "KARATE%20ZEON%2050%20CS_Bula%20Completa_HARMONIZA%C3%87%C3%83O_28.05.2025.pdf",
        (AlvoNaBula("milho", "Lagarta-do-cartucho", "Spodoptera frugiperda",
                    "150 mL/ha para o alvo identificado como lagarta-militar na bula",
                    "0.150", 15, "1 aplicação no conjunto dos alvos de milho", 5),),
    ),
)
