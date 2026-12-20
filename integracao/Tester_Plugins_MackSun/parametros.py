from pathlib import Path


class ParametrosTeste:
    RAIZ = Path(__file__).resolve().parent
    PASTA_PLUGIN = RAIZ / "plugins" / "poemas"
    PASTA_PIPELINE = RAIZ / "pipeline"
    ARQUIVO_CATALOGO = RAIZ / "catalogo" / "instrument_catalog.json"
    ARQUIVO_BRUTO = (
        RAIZ / "data" / "poemas" / "inbox" / "2024" / "M10" / "D01"
        / "SunTrack_241001_110508.TRK"
    )
    FONTE_RAW = "RAW_10ms"
    PASTA_SAIDA = RAIZ / "saida"
