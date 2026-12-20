# Scripts de implantação do banco de dados

Scripts do Passo 5 e do Passo 8 do Capítulo 7. São executados com o `mongosh` da imagem oficial `mongo:8.0`, sem instalar nada na máquina.

| Script | Passo | O que faz | Altera dados |
|---|---|---|---|
| `01_criar_banco_sistema.js` | 5 | Cria o banco de sistema, as seis coleções e os índices | Sim, só cria |
| `02_inserir_catalogo.js` | 5 | Insere no `instrument_catalog` os documentos do POEMAS e do SST | Sim |
| `03_verificar_ambiente.js` | 5 e 7 | Confere shards, coleções, índices, catálogo e filas | Não |
| `04_criar_banco_portal.js` | 8 | Cria as 7 coleções e os índices do banco do portal | Sim, só cria |

Os scripts 01, 02 e 04 podem ser executados mais de uma vez.

O núcleo do pipeline cria sozinho as coleções dos bancos científicos, com `shardCollection`, chave `META.SHARD_BUCKET` hashed e os índices `ix_date` e `ix_utc_time`. Esses bancos não precisam de script.

## Execução

Na máquina de processamento, dentro desta pasta, com o cluster no ar. A rede e o nome do roteador abaixo são os do MackSun.

```sh
REDE=mack_sun_mongo-cluster-net
ROTEADOR=mongodb://msun_mongos:27017

docker run --rm --network $REDE -v "$PWD":/implantacao -w /implantacao mongo:8.0 \
  mongosh "$ROTEADOR" --quiet --file 01_criar_banco_sistema.js

docker run --rm --network $REDE -v "$PWD":/implantacao -w /implantacao mongo:8.0 \
  mongosh "$ROTEADOR" --quiet --file 02_inserir_catalogo.js

docker run --rm --network $REDE -v "$PWD":/implantacao -w /implantacao mongo:8.0 \
  mongosh "$ROTEADOR" --quiet --file 03_verificar_ambiente.js
```

O 04 é executado contra o banco do portal, com a URI do serviço de nuvem:

```sh
docker run --rm -it -v "$PWD":/implantacao -w /implantacao mongo:8.0 \
  mongosh "<URI do banco do portal>" --quiet --file 04_criar_banco_portal.js
```

## Antes do 02

Os documentos do catálogo estão dentro do próprio script. Em outra instituição, ajuste em cada um:

- `database.connection.host` e `port`: endereço do roteador visto de dentro do contêiner dos jobs. No MackSun, `msun_mongos` e `27017`.
- `partitioning`: os valores de L e H.
- `publication`: a raiz de publicação e a URL pública.
- `plugin.source_file`: o caminho do plugin dentro da imagem.

## Variáveis

`DB_MASTER_NAME` (padrão `craam_master`) e `DB_PORTAL_NAME` (padrão `macksundb`) são as mesmas lidas pelo pipeline. Passe com `-e` no `docker run` se usar outros nomes.
