# Scripts para implantar o MackSun em uma nova instituição

Arquivos de apoio aos Passos 1 a 5 e 7 a 9 do Capítulo 7 da tese. Os scripts de banco são executados com o `mongosh` da imagem oficial `mongo:8.0`, sem instalar nada na máquina.

| Arquivo | Passo | O que faz | Altera dados |
|---|---|---|---|
| `docker-compose.cluster.yml` | 1 | Cluster MongoDB 8.0 com 3 servidores de configuração, 4 shards e 1 roteador, com os limites de memória da Tabela 7.3 | Sobe os contêineres |
| `00_inicializar_cluster.js` | 1 | Inicializa os replica sets e registra os shards no roteador | Sim, só na primeira vez |
| `01_criar_banco_sistema.js` | 1 | Cria o banco de sistema, as seis coleções e os índices | Sim, só cria |
| `02_inserir_catalogo.js` | 4 e 7 | Insere no `instrument_catalog` os documentos do POEMAS e do SST | Sim |
| `03_verificar_ambiente.js` | 4 e 7 | Confere shards, coleções, índices, catálogo e filas | Não |
| `04_criar_banco_portal.js` | 8 | Cria as coleções e os índices do banco do portal | Sim, só cria |
| `pipeline.env.exemplo` | 2 e 8 | Modelo das variáveis de ambiente do pipeline | Não |
| `crontab.exemplo` | 9 | Modelo do agendamento da operação contínua | Não |

Todos os scripts `.js` podem ser executados mais de uma vez. Antes de cada coleção, os scripts 01 e 04 descrevem o que ela guarda, quem grava e quem lê, e trazem um documento de exemplo.

O núcleo do pipeline cria sozinho as coleções dos bancos científicos, com `shardCollection`, chave `META.SHARD_BUCKET` hashed e os índices `ix_date` e `ix_utc_time`. Esses bancos não precisam de script.

## Valores de referência

Todos os arquivos do pacote usam os mesmos valores, que são os da implantação de referência (MackSun). Se a instituição mudar um deles, precisa mudar em todos os lugares indicados.

| Valor | Referência | Onde aparece |
|---|---|---|
| Rede do cluster | `macksun-cluster` | compose, crontab, comandos deste README |
| Roteador | `mongos`, porta `27017` | compose, `pipeline.env` (`DB_HOST`, `DB_PORT`), catálogo (`database.connection`), comandos deste README |
| Banco de sistema | `craam_master` | `pipeline.env` (`DB_MASTER_NAME`), scripts 01 a 03 |
| Banco científico do POEMAS | `poemas_data` | catálogo (`database.db_name`) |
| Banco do portal | `macksundb` | `pipeline.env` (`DB_PORTAL_NAME`), script 04 |
| L e H | 150.000.000 e 12 | catálogo (`partitioning`) |
| Plugin do POEMAS na imagem | `/app/plugins/poemas/instrument.py` | catálogo (`plugin.source_file`) |
| Entrada do POEMAS | `/mnt/cl/prj/craam/instrument_native_raw/poemas/inbox`, montada em `/data` | crontab, comandos deste README |
| Raiz de publicação | `/mnt/cl/prj/craam/products`, montada no mesmo caminho | catálogo (`publication.nfs_root_path`), crontab |
| URL pública | `https://datasets.linea.org.br/craam/products` | catálogo (`publication.public_root_url`) |
| Imagem do pipeline | `macksun-pipeline:1.0` | crontab, comandos deste README |
| Memória dos jobs | 8 GiB | crontab, comandos deste README |
| Memória do MongoDB | 3 x 1 GiB, 4 x 2,75 GiB e 2 GiB, total 16 GiB | compose |

Os comandos abaixo usam estas variáveis de shell:

```sh
REDE=macksun-cluster
IMAGEM=macksun-pipeline:1.0
ENV=/etc/macksun/pipeline.env
ENTRADA_POEMAS=/mnt/cl/prj/craam/instrument_native_raw/poemas/inbox
PRODUTOS=/mnt/cl/prj/craam/products
```

## Passo 1: cluster e banco de sistema

```sh
DADOS_MONGO=/caminho/no/disco/local docker compose -f docker-compose.cluster.yml up -d

docker run --rm --network $REDE -v "$PWD":/scripts -w /scripts mongo:8.0 \
  mongosh --nodb --quiet --file 00_inicializar_cluster.js
```

A saída termina com `Cluster com 4 shard(s)`. Depois, crie o banco de sistema:

```sh
docker run --rm --network $REDE -v "$PWD":/scripts -w /scripts mongo:8.0 \
  mongosh "mongodb://mongos:27017" --quiet --file 01_criar_banco_sistema.js
```

## Passo 2: imagem do pipeline e variáveis

Copie `pipeline.env.exemplo` para `$ENV`, preencha `DB_PORTAL_URI` e guarde o arquivo fora do repositório. Os demais valores já são os de referência.

Na pasta que contém `mack_sun_pipeline/` (com o `Dockerfile`) e `mack_sun_plugins/poemas/`, que é o contexto do build:

```sh
docker build -f mack_sun_pipeline/Dockerfile -t $IMAGEM .
docker run --rm -v $ENTRADA_POEMAS:/data $IMAGEM python jobs/job_health_check.py
```

O verificador lista `poemas` e informa `Pipeline import ok: True`.

## Passo 3: entrada e publicação

Crie `$ENTRADA_POEMAS` e `$PRODUTOS` com permissão de leitura e gravação para o usuário que executa os jobs. O JOB 01 move os arquivos de entrada para as subpastas `00_processed`, `00_ignored` e `99_formato_invalid`, e o JOB 04 grava os ZIPs em `$PRODUTOS/poemas/<ano>/<mês>/<dia>/`. O servidor web deve publicar `$PRODUTOS` na URL pública do catálogo.

## Passos 4 e 7: catálogo e verificação

```sh
for f in 02_inserir_catalogo.js 03_verificar_ambiente.js; do
  docker run --rm --network $REDE -v "$PWD":/scripts -w /scripts mongo:8.0 \
    mongosh "mongodb://mongos:27017" --quiet --file $f
done
```

O 02 insere o POEMAS e o SST. Na bancada, se a imagem tiver só o plugin do POEMAS, retire o SST da lista `CATALOGO` ou mude o `status` dele para `inactive`.

Antes do 02, ajuste em cada documento do catálogo, dentro do próprio script:

- `database.db_name`, `database.connection.host` e `port`: o banco dedicado do instrumento e o roteador visto de dentro do contêiner dos jobs. No cluster de referência, `mongos` e `27017`.
- `partitioning`: os valores de L e H.
- `publication`: a raiz de publicação e a URL pública.
- `plugin.source_file`: o caminho do plugin dentro da imagem.

O 03 termina com `Ambiente conforme`.

No Passo 7, se a instituição não for operar o POEMAS, depois da validação com a amostra remova os registros, pedidos, histórico e produtos dela e mude o `status` do POEMAS para `inactive` antes de sincronizar com o portal. O 03 mostra instrumentos inativos só como informação.

## Passo 5: amostra

Copie `SunTrack_241001_110508.TRK`, do testador, para `$ENTRADA_POEMAS/2024/M10/D01/` e execute os JOBs 01 a 04, um de cada vez:

```sh
RODAR="docker run --rm --network $REDE --env-file $ENV --memory 8g --user $(id -u):$(id -g) -v $ENTRADA_POEMAS:/data -v $PRODUTOS:$PRODUTOS $IMAGEM python jobs/time_series_ingestion"
$RODAR/job_01_discovery_ingestion.py /data/2024/M10/D01 POEMAS
$RODAR/job_02_file_ingestion_queue_processor.py
$RODAR/job_03_populate_generate_file_to_export_queue.py
$RODAR/job_04_generate_and_publish_use_case.py
```

Esperado: 324.200 registros na ingestão, três pedidos na fila de exportação (10 ms, 100 ms e 1 s) e seis ZIPs em `$PRODUTOS/poemas/2024/10/01/`.

## Passo 8: banco do portal e sincronização

```sh
docker run --rm -it -v "$PWD":/scripts -w /scripts mongo:8.0 \
  mongosh "<URI do banco do portal>" --quiet --file 04_criar_banco_portal.js

docker run --rm --network $REDE --env-file $ENV --memory 8g $IMAGEM \
  python jobs/time_series_ingestion/job_05_sync_exported_files_to_cloud.py
docker run --rm --network $REDE --env-file $ENV --memory 8g $IMAGEM \
  python jobs/time_series_ingestion/job_06_sync_processed_file_trace_to_cloud.py
```

## Passo 9: agendamento

Use `crontab.exemplo`. Ele usa os mesmos valores de referência e traz o POEMAS como modelo. Troque o identificador e a pasta de entrada pelos do instrumento da instituição e crie uma linha do orquestrador para cada instrumento, com a pasta de entrada dele montada em `/data`.

## Nomes diferentes

`DB_MASTER_NAME` (padrão `craam_master`) e `DB_PORTAL_NAME` (padrão `macksundb`) são lidas pelos scripts 01 a 04, como no pipeline. O `00_inicializar_cluster.js` aceita `CONFIG_RS`, `CONFIG_MEMBROS`, `SHARDS` e `ROTEADOR` para um cluster com outros nomes. Passe as variáveis com `-e` no `docker run`.

