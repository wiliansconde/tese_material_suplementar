# Tester de plugins do MackSun

Executa a integração local com o plugin do POEMAS, um arquivo TRK real e o documento de referência do Instrument Catalog. Uma rodada testa uma fonte nativa e gera um ZIP individual para cada tarefa de exportação associada a ela.

## Preparar e executar

1. Em uma cópia local do repositório, abra um terminal em
   `integracao/Tester_Plugins_MackSun/`. Use Python 3.12 ou 3.13.
2. O TRK real `SunTrack_241001_110508.TRK` está incluído em
   `data/poemas/inbox/2024/M10/D01/`. Para usar outro TRK do POEMAS,
   ajuste `ARQUIVO_BRUTO` em `parametros.py`. Mantenha um diretório
   chamado `data` no caminho absoluto e preserve o nome original do TRK.
   O plugin usa o diretório para preencher `FILEPATH` e o nome do
   arquivo para identificar a data da observação.
3. Na pasta `Tester_Plugins_MackSun/`, execute:

   ```sh
   python -m pip install -r requirements.txt
   python testar_plugin.py
   ```

A configuração inicial usa a fonte `RAW_10ms`. Os resultados ficam em `saida/rodada_<id>/poemas/ano/mês/dia/`. Ao aprovar todas as tarefas, o tester devolve código de saída `0`. Uma falha devolve `1`.

## Estrutura

```text
Tester_Plugins_MackSun/
├── README.md
├── requirements.txt
├── parametros.py
├── testar_plugin.py
├── catalogo/
│   └── instrument_catalog.json
├── data/
│   └── poemas/inbox/2024/M10/D01/
├── pipeline/
│   ├── core/
│   └── infrastructure/filesystem/
└── plugins/
    └── poemas/
        ├── external_contracts/
        ├── instrument.py
        ├── poemas_binary_reader.py
        ├── poemas_export.py
        ├── poemas_ingestion.py
        └── poemas_utils.py
```

O diretório `pipeline/` contém os módulos originais necessários ao teste. O exportador do POEMAS usa a versão de referência com média aritmética nos derivados. No produto de 1 s, o exportador inclui o grupo final com menos de 100 amostras e calcula a média com as amostras disponíveis. O instante do produto é o da amostra na posição `len(grupo) // 2`, com índice a partir de zero. Para 100 ms, são exportados grupos completos de dez amostras. O catálogo vem do documento do POEMAS usado no material suplementar, com 12 horas em `sun_hours_per_day`. A edição distribuída representa os inteiros do MongoDB em JSON e substitui a configuração de conexão por valores locais. O tester apenas lê essa configuração. A conexão com MongoDB, a sincronização com o NFS e a publicação no portal ficam fora da execução.

## Resultado esperado para o POEMAS

| Resolução | Tarefas | Artefatos |
| --- | --- | --- |
| 10 ms | FITS e CSV | 2 ZIPs |
| 100 ms | FITS e CSV | 2 ZIPs |
| 1 s | FITS e CSV | 2 ZIPs |

O terminal mostra o catálogo aceito, o plugin e os métodos carregados, o resultado da ingestão, o primeiro registro completo e a conferência de cada arquivo. O pacote usa o mesmo componente do pipeline para nomear o produto, compactá-lo e conferir se o ZIP preserva o arquivo temporário. Quando outro plugin grava fora da área temporária da rodada, o tester passa uma cópia de trabalho ao componente de compactação e preserva o arquivo original.

Para testar outro plugin de séries temporais, altere em `parametros.py` o caminho do plugin, seu catálogo, o arquivo bruto e a fonte nativa. Os produtos e formatos são determinados pelo catálogo.
