from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime, timezone
from hashlib import sha256
from importlib import import_module
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path, PureWindowsPath
from pprint import pprint
import shutil
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4
from zipfile import ZipFile

from parametros import ParametrosTeste


class FalhaDeVerificacao(Exception):
    pass


def conferir(rotulo, condicao, esperado, encontrado):
    estado = "OK" if condicao else "FALHA"
    mensagem = f"{estado}  {rotulo} | esperado={esperado!s} | encontrado={encontrado!s}"
    if not condicao:
        raise FalhaDeVerificacao(mensagem)
    print(mensagem)


def conferir_texto(rotulo, encontrado, esperado):
    conferir(
        rotulo,
        isinstance(encontrado, str) and encontrado.strip().casefold() == esperado.strip().casefold(),
        esperado,
        encontrado,
    )


def informar(rotulo, valor):
    print(f"     {rotulo} = {valor}")


def dia_utc(valor):
    if valor.utcoffset() is not None:
        valor = valor.astimezone(timezone.utc)
    return valor.date()


@contextmanager
def pasta_temporaria_do_plugin(pasta):
    chave = "CRAAM_SPECIALIST_TMP_ROOT"
    anterior = os.environ.get(chave)
    os.environ[chave] = str(pasta)
    try:
        yield
    finally:
        if anterior is None:
            os.environ.pop(chave, None)
        else:
            os.environ[chave] = anterior


def ler_catalogo(parametros):
    from core.catalog.catalog_adapter import CatalogAdapter

    arquivo = Path(parametros.ARQUIVO_CATALOGO).expanduser().resolve()
    informar("Catálogo", arquivo)
    with arquivo.open(encoding="utf-8-sig") as entrada:
        configuracao = CatalogAdapter().normalize(json.load(entrada))
    informar("Catálogo aceito pelo núcleo", configuracao.instrument_name)

    resolucoes = configuracao.ingestion.native_resolutions_by_mode
    fontes = {fonte.source_key: fonte for fonte in configuracao.export.raw_sources}
    for fonte in fontes.values():
        conferir(
            f"Resolução da fonte {fonte.source_key} em ingestion ({fonte.mode})",
            resolucoes.get(fonte.mode) == fonte.resolution,
            fonte.resolution,
            resolucoes.get(fonte.mode),
        )
    for produto in configuracao.export.products:
        if produto.level == "raw":
            conferir_texto(
                f"Resolução nativa de {produto.scientific_product_key}",
                produto.product_resolution,
                fontes[produto.source_key].resolution,
            )
    fonte = fontes.get(parametros.FONTE_RAW)
    conferir("Fonte selecionada", fonte is not None, ", ".join(fontes), parametros.FONTE_RAW)
    tarefas = [
        (produto, tarefa)
        for produto in configuracao.export.products
        if produto.source_key == fonte.source_key
        for tarefa in produto.tasks
    ]
    conferir("Tarefas da fonte selecionada", bool(tarefas), "ao menos uma", len(tarefas))
    conferir("Configuração do plugin", configuracao.plugin is not None, "bloco plugin", configuracao.plugin is not None)
    return configuracao, fonte, tarefas


def carregar_plugin(configuracao, pasta_plugin, tarefas):
    origem = configuracao.plugin.source_file
    # PureWindowsPath também reconhece caminhos POSIX e separa o nome do arquivo.
    entrada = pasta_plugin / PureWindowsPath(origem).name
    contratos = pasta_plugin / "external_contracts"
    informar("plugin.source_file", origem)
    conferir("Módulo local do plugin", entrada.is_file(), "arquivo Python", entrada)
    conferir("Contratos distribuídos com o plugin", contratos.is_dir(), "diretório", contratos)

    sys.path.insert(0, str(pasta_plugin))
    nome = f"macksun_tester_plugin_{uuid4().hex}"
    especificacao = spec_from_file_location(nome, entrada)
    if especificacao is None or especificacao.loader is None:
        raise FalhaDeVerificacao(f"FALHA  Módulo Python não pôde ser carregado de {entrada}")
    modulo = module_from_spec(especificacao)
    sys.modules[nome] = modulo
    especificacao.loader.exec_module(modulo)
    nome_factory = configuracao.plugin.entrypoint
    factory = getattr(modulo, nome_factory, None)
    conferir("plugin.entrypoint", callable(factory), f"{nome_factory}()", nome_factory)
    plugin = factory()

    metodos = dict.fromkeys(["load_data", *(tarefa.call for _, tarefa in tarefas)])
    for nome_metodo in metodos:
        metodo = getattr(plugin, nome_metodo, None)
        conferir(f"Método {nome_metodo}", callable(metodo), "chamável", type(metodo).__name__)
    return plugin


def tipos_de_retorno(pasta_plugin, modulo, nome):
    # O POEMAS importa a cópia distribuída em external_contracts. Outros plugins
    # podem usar diretamente a classe equivalente da árvore core.
    caminho_core = f"core.external_contracts.time_series_ingestion.{modulo}"
    tipos = [getattr(import_module(caminho_core), nome)]
    if (pasta_plugin / "external_contracts" / f"{modulo}.py").is_file():
        tipos.append(getattr(import_module(f"external_contracts.{modulo}"), nome))
    return tuple(tipos)


def ingerir(plugin, configuracao, fonte, arquivo, tipos_ingestao, avisos):
    from core.contracts.discovery_processing_decision import DiscoveryProcessingDecision
    from core.external_contracts.time_series_ingestion.instrument_ingestion_runtime_spec import (
        InstrumentIngestionRuntimeSpec,
    )
    from core.validation.file_discovery_validator import FileDiscoveryValidator

    descoberta = configuracao.ingestion.file_discovery
    conferir("Arquivo bruto", arquivo.is_file(), "arquivo real existente", arquivo)
    decisao = FileDiscoveryValidator().decide(arquivo, descoberta)
    conferir("Filtro do Instrument Catalog", decisao == DiscoveryProcessingDecision.PROCESSED, "PROCESSED", decisao.name)

    spec = InstrumentIngestionRuntimeSpec(
        instrument_name=configuracao.instrument_name,
        time_field=configuracao.ingestion.time_field,
        native_resolutions_by_mode=dict(configuracao.ingestion.native_resolutions_by_mode),
        scan_ignore_dirs=list(descoberta.scan_ignore_dirs),
        include_prefixes=list(descoberta.include_prefixes),
        include_suffixes=list(descoberta.include_suffixes),
        include_extensions=list(descoberta.include_extensions),
        exclude_extensions=list(descoberta.exclude_extensions),
        exclude_suffixes=list(descoberta.exclude_suffixes),
        processed_dir_name=descoberta.processed_dir_name,
        ignored_dir_name=descoberta.ignored_dir_name,
        invalid_format_dir_name=descoberta.invalid_format_dir_name,
    )
    informar("Chamada", "load_data(spec, ARQUIVO_BRUTO)")
    resultado = plugin.load_data(spec, str(arquivo))
    conferir("Contrato de ingestão", isinstance(resultado, tipos_ingestao), "TimeSeriesLoadDataResult", type(resultado).__name__)
    conferir_texto("data_level", resultado.data_level, "raw")
    conferir_texto("data_time_resolution", resultado.data_time_resolution, fonte.resolution)
    conferir(
        "observation_day",
        isinstance(resultado.observation_day, datetime),
        "datetime",
        resultado.observation_day,
    )
    if resultado.instrument_name:
        conferir_texto("instrument_name", resultado.instrument_name, configuracao.instrument_name)
    else:
        informar("instrument_name", "não informado")

    if resultado.acquisition_mode:
        conferir_texto("acquisition_mode", resultado.acquisition_mode, fonte.mode)
    elif len(configuracao.export.raw_sources) == 1:
        avisos.append(f"acquisition_mode não informado. Fonte única, resolução confirmada ({fonte.resolution}).")
    else:
        conferir("acquisition_mode", False, fonte.mode, "não informado")

    if resultado.source_file_path:
        origem = Path(resultado.source_file_path).expanduser().resolve()
        conferir("source_file_path", origem == arquivo, arquivo, origem)
    else:
        informar("source_file_path", "não informado")
    avisos.extend(f"Plugin: {aviso}" for aviso in resultado.processing_warnings)
    for aviso in avisos:
        print(f"AVISO  {aviso}")

    registros = resultado.data_records
    conferir(
        "data_records",
        isinstance(registros, list) and bool(registros),
        "lista com registros",
        len(registros) if isinstance(registros, list) else type(registros).__name__,
    )
    campo = configuracao.ingestion.time_field
    primeira_falha = next(
        (
            indice
            for indice, registro in enumerate(registros, start=1)
            if not isinstance(registro, dict) or not isinstance(registro.get(campo), datetime)
        ),
        None,
    )
    conferir(
        f"Campo {campo}",
        primeira_falha is None,
        "datetime em todos os registros",
        f"{len(registros)} registros conferidos" if primeira_falha is None else f"registro {primeira_falha} inválido",
    )
    informar("Primeiro registro completo", "")
    pprint(registros[0], sort_dicts=False)
    return resultado


def exportar(plugin, configuracao, produto, tarefa, ingestao, tipos_exportacao):
    resultado = getattr(plugin, tarefa.call)(ingestao.data_records)
    conferir(
        "Contrato de exportação",
        isinstance(resultado, tipos_exportacao),
        "TimeSeriesSpecialistGeneratedFile",
        type(resultado).__name__,
    )
    conferir_texto("instrument_name", resultado.instrument_name, configuracao.instrument_name)
    data_esperada = dia_utc(ingestao.observation_day)
    data_gerada = dia_utc(resultado.target_date) if isinstance(resultado.target_date, datetime) else None
    conferir("target_date", data_gerada == data_esperada, data_esperada, data_gerada)
    conferir(
        "scientific_product_key",
        resultado.scientific_product_key == produto.scientific_product_key,
        produto.scientific_product_key,
        resultado.scientific_product_key,
    )
    conferir_texto("product_resolution", resultado.product_resolution, produto.product_resolution)
    conferir_texto("level", resultado.level, produto.level)
    conferir_texto("generated_file_format", resultado.generated_file_format, tarefa.format)
    arquivo = Path(resultado.generated_file_full_path)
    conferir(
        "generated_file_full_path",
        arquivo.is_absolute() and arquivo.is_file(),
        "caminho absoluto de um arquivo",
        arquivo,
    )
    tamanho = arquivo.stat().st_size
    conferir("Tamanho do arquivo temporário", tamanho > 0, "maior que zero", f"{tamanho} bytes")
    return arquivo


def assinatura(stream):
    resumo = sha256()
    for bloco in iter(lambda: stream.read(1024 * 1024), b""):
        resumo.update(bloco)
    return resumo.hexdigest()


def compactar(arquivo, configuracao, produto, tarefa, ingestao, saida, temporaria):
    from core.pipeline.time_series_ingestion.export_publication_path_service import ExportPublicationPathService
    from infrastructure.filesystem.scientific_product_file_publisher import ScientificProductFilePublisher

    publicacao_local = replace(configuracao.publication, nfs_root_path=str(saida), public_root_url="")
    alvo = ExportPublicationPathService.build(
        publication=publicacao_local,
        instrument_name=configuracao.instrument_name,
        target_date=datetime.combine(dia_utc(ingestao.observation_day), datetime.min.time()),
        scientific_product_key=produto.scientific_product_key,
        product_resolution=produto.product_resolution,
        file_format=tarefa.format,
        token=uuid4().hex[:12],
    )
    diretorio = Path(alvo.nfs_target_dir).resolve()
    destino = (diretorio / alvo.nfs_filename).resolve()
    zip_esperado = destino.with_name(f"{destino.name}.zip")
    conferir(
        "Destino da compactação",
        destino.is_relative_to(saida) and zip_esperado.resolve().is_relative_to(saida),
        f"dentro de {saida}",
        zip_esperado,
    )

    origem = arquivo.resolve()
    if not origem.is_relative_to(temporaria):
        # O publicador move a entrada. Preserve arquivos em pastas externas
        # copiando-os para a área de trabalho desta execução.
        copia = temporaria / f"{uuid4().hex}{arquivo.suffix}"
        shutil.copyfile(origem, copia)
        origem = copia
        informar("Cópia de trabalho para compactação", origem)

    tamanho = origem.stat().st_size
    with origem.open("rb") as entrada:
        assinatura_original = assinatura(entrada)
    publicado = ScientificProductFilePublisher().publish_and_zip(
        source_tmp_file_full_path=str(origem),
        nfs_target_dir=str(diretorio),
        nfs_filename=alvo.nfs_filename,
    )
    zip_path = Path(publicado.nfs_zip_full_path).resolve()
    conferir(
        "ZIP gerado no destino esperado",
        zip_path == zip_esperado and zip_path.is_file() and zip_path.stat().st_size > 0,
        zip_esperado,
        zip_path,
    )
    with ZipFile(zip_path) as pacote:
        conferir("Conteúdo do ZIP", pacote.namelist() == [alvo.nfs_filename], [alvo.nfs_filename], pacote.namelist())
        tamanho_zip = pacote.getinfo(alvo.nfs_filename).file_size
        conferir("Tamanho descompactado", tamanho_zip == tamanho, tamanho, tamanho_zip)
        with pacote.open(alvo.nfs_filename) as entrada:
            conteudo_preservado = assinatura(entrada) == assinatura_original
        conferir("Integridade do arquivo descompactado", conteudo_preservado, "conteúdo idêntico", "idêntico" if conteudo_preservado else "diferente")
    informar("ZIP final", f"{zip_path} ({zip_path.stat().st_size} bytes)")
    return zip_path


def executar(parametros):
    pasta_pipeline = Path(parametros.PASTA_PIPELINE).expanduser().resolve()
    conferir("Código do núcleo", (pasta_pipeline / "core").is_dir(), "diretório core", pasta_pipeline)
    sys.path.insert(0, str(pasta_pipeline))

    print("\n[1] Instrument Catalog")
    configuracao, fonte, tarefas = ler_catalogo(parametros)
    arquivo = Path(parametros.ARQUIVO_BRUTO).expanduser().resolve()
    pasta_plugin = Path(parametros.PASTA_PLUGIN).expanduser().resolve()
    raiz_saida = Path(parametros.PASTA_SAIDA).expanduser().resolve()
    informar("Instrumento", configuracao.instrument_name)
    informar("Arquivo bruto", arquivo)
    informar("Fonte / modo / resolução", f"{fonte.source_key} / {fonte.mode} / {fonte.resolution}")
    informar("Campo de tempo", configuracao.ingestion.time_field)
    for produto, tarefa in tarefas:
        informar("Tarefa prevista", f"{produto.scientific_product_key} | {produto.product_resolution} | {tarefa.format} | {tarefa.call}")

    print("\n[2] Carregamento do plugin")
    plugin = carregar_plugin(configuracao, pasta_plugin, tarefas)
    tipos_ingestao = tipos_de_retorno(pasta_plugin, "time_series_load_data_result", "TimeSeriesLoadDataResult")
    tipos_exportacao = tipos_de_retorno(pasta_plugin, "time_series_specialist_generated_file", "TimeSeriesSpecialistGeneratedFile")

    print("\n[3] Ingestão")
    avisos = []
    with TemporaryDirectory(prefix="macksun-plugin-") as pasta:
        temporaria = Path(pasta).resolve()
        with pasta_temporaria_do_plugin(temporaria):
            ingestao = ingerir(plugin, configuracao, fonte, arquivo, tipos_ingestao, avisos)
            print("\n[4] Exportação e compactação")
            saida = raiz_saida / f"rodada_{uuid4().hex[:12]}"
            saida.mkdir(parents=True, exist_ok=False)
            aprovadas = 0
            falhas = []
            for indice, (produto, tarefa) in enumerate(tarefas, start=1):
                rotulo = f"{produto.scientific_product_key} | {produto.product_resolution} | {tarefa.format} | {tarefa.call}"
                print(f"\n[{indice}/{len(tarefas)}] {rotulo}")
                try:
                    gerado = exportar(plugin, configuracao, produto, tarefa, ingestao, tipos_exportacao)
                    compactar(gerado, configuracao, produto, tarefa, ingestao, saida, temporaria)
                    aprovadas += 1
                except Exception as erro:
                    detalhe = str(erro) if isinstance(erro, FalhaDeVerificacao) else f"FALHA  {type(erro).__name__}: {erro}"
                    print(detalhe)
                    falhas.append((rotulo, detalhe))

    print("\n[5] Resultado")
    informar("Pasta desta execução", saida)
    informar("Tarefas previstas", len(tarefas))
    informar("Tarefas executadas", aprovadas + len(falhas))
    informar("Tarefas aprovadas e ZIPs verificados", aprovadas)
    informar("Tarefas com falha", len(falhas))
    informar("Avisos", len(avisos))
    for aviso in avisos:
        print(f"  - {aviso}")
    for rotulo, detalhe in falhas:
        print(f"  - {rotulo}\n    {detalhe}")
    return int(bool(falhas))


def main():
    try:
        return executar(ParametrosTeste)
    except FalhaDeVerificacao as erro:
        print(f"\n{erro}\nExecução encerrada antes da exportação.")
        return 1
    except Exception as erro:
        print(f"\nFALHA  {type(erro).__name__}: {erro}\nExecução interrompida.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
