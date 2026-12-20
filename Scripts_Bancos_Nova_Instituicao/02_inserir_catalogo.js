// 02_inserir_catalogo.js
// Insere no banco de sistema os documentos do instrument_catalog.
// Conteudo extraido do ambiente MackSun em 2026-12-20, com H = 12 conforme o Capitulo 7,
// em EJSON canonico, para preservar o tipo de cada campo ({"$numberInt": ...} grava Int32).
// Idempotente: cada documento e substituido pelo _id.
//
//   mongosh "mongodb://<host>:<porta>" --file 02_inserir_catalogo.js
//
// Em outra instituicao, ajuste em cada documento:
//   database.db_name e database.connection   banco dedicado do instrumento e endereco do roteador
//   partitioning                             target_docs_per_collection (L) e sun_hours_per_day (H)
//   publication                              raiz de publicacao e URL publica
//   plugin.source_file                       caminho do plugin dentro da imagem

const m = db.getSiblingDB((process.env.DB_MASTER_NAME || "craam_master").trim());

const CATALOGO = [
  // ---- POEMAS
  {
    "_id": "POEMAS",
    "instrument": "POEMAS",
    "status": "active",
    "updated_at": "2026-01-08T00:00:00.000Z",
    "docs": {
      "about": "Documento de configuracao do instrumento. Centraliza conectividade, politica de particionamento por instrumento, regras de validacao de arquivos de entrada e politica de produtos cientificos gerados.",
      "status": "Controle operacional do instrumento. active habilita execucao automatica. inactive desabilita execucao automatica.",
      "updated_at": "Timestamp de alteracao do documento. Usado para auditoria e rastreabilidade da configuracao vigente."
    },
    "database": {
      "db_name": "poemas_data",
      "connection": {
        "host": "msun_mongos",
        "port": {
          "$numberInt": "27017"
        },
        "params": {
          "authSource": "admin"
        },
        "options": "authSource=admin"
      },
      "docs": {
        "about": "Informacoes de conexao para o banco dedicado do instrumento. Um instrumento mapeia para exatamente um banco.",
        "db_name": "Nome do banco MongoDB onde residem as collections cientificas do instrumento.",
        "connection": "Parametros para compor a conexao do PyMongo no ambiente do container.",
        "connection.host": "Host do servico MongoDB acessado pelos jobs.",
        "connection.port": "Porta do servico MongoDB.",
        "connection.params": "Parametros estruturados opcionais, como authSource.",
        "connection.options": "String opcional de opcoes adicionais para compor a URI."
      }
    },
    "partitioning": {
      "target_docs_per_collection": {
        "$numberInt": "150000000"
      },
      "sun_hours_per_day": {
        "$numberInt": "12"
      },
      "docs": {
        "about": "Politica de particionamento do instrumento usada para construir o partition_map. Define o tamanho aproximado das collections fisicas.",
        "target_docs_per_collection": "Quantidade alvo de documentos por collection. O sistema sempre fecha particoes em dias inteiros.",
        "sun_hours_per_day": "Numero de horas por dia consideradas como janela efetiva de observacao. Afeta a estimativa de documentos por dia."
      }
    },
    "ingestion": {
      "time_field": "UTC_TIME",
      "native_resolution": "10ms",
      "file_discovery": {
        "scan_ignore_dirs": [
          "00_processed",
          "00_ignored",
          "99_formato_invalid"
        ],
        "include_prefixes": [],
        "include_suffixes": [
          ".trk"
        ],
        "include_extensions": [],
        "exclude_extensions": [
          ".txt"
        ],
        "exclude_suffixes": [],
        "processed_dir_name": "00_processed",
        "ignored_dir_name": "00_ignored",
        "invalid_format_dir_name": "99_formato_invalid"
      },
      "docs": {
        "about": "Politica de ingestao e validacao de arquivos do instrumento.",
        "time_field": "Campo temporal primario persistido nos documentos cientificos.",
        "native_resolution": "Resolucao temporal nativa do instrumento.",
        "file_discovery": "Regras de descoberta e classificacao de arquivos locais antes do enfileiramento.",
        "file_discovery.scan_ignore_dirs": "Pastas que nao devem ser varridas.",
        "file_discovery.include_prefixes": "Prefixos aceitos no nome do arquivo.",
        "file_discovery.include_suffixes": "Sufixos aceitos no nome do arquivo.",
        "file_discovery.include_extensions": "Extensoes aceitas.",
        "file_discovery.exclude_extensions": "Extensoes explicitamente bloqueadas.",
        "file_discovery.exclude_suffixes": "Sufixos explicitamente bloqueados.",
        "file_discovery.processed_dir_name": "Pasta para arquivos validos e enfileirados.",
        "file_discovery.ignored_dir_name": "Pasta para arquivos que nao atendem a regra do instrumento.",
        "file_discovery.invalid_format_dir_name": "Pasta para arquivos com formato invalido."
      }
    },
    "export": {
      "raw_sources": [
        {
          "source_key": "RAW_10ms",
          "mode": "DEFAULT",
          "resolution": "10ms"
        }
      ],
      "products": [
        {
          "scientific_product_key": "raw_10ms",
          "level": "raw",
          "product_resolution": "10ms",
          "source_key": "RAW_10ms",
          "tasks": [
            {
              "format": "FITS",
              "call": "GenerateFitsFileRawFormat"
            },
            {
              "format": "CSV",
              "call": "GenerateCSVFileRawFormat"
            }
          ]
        },
        {
          "scientific_product_key": "derived_100ms",
          "level": "derived",
          "product_resolution": "100ms",
          "source_key": "RAW_10ms",
          "tasks": [
            {
              "format": "FITS",
              "call": "GenerateFitsFileDerivedFormat100ms"
            },
            {
              "format": "CSV",
              "call": "GenerateCSVFileDerivedFormat100ms"
            }
          ]
        },
        {
          "scientific_product_key": "derived_1s",
          "level": "derived",
          "product_resolution": "1s",
          "source_key": "RAW_10ms",
          "tasks": [
            {
              "format": "FITS",
              "call": "GenerateFitsFileDerivedFormat1s"
            },
            {
              "format": "CSV",
              "call": "GenerateCSVFileDerivedFormat1s"
            }
          ]
        }
      ],
      "docs": {
        "about": "Plano executavel de exportacao. O pipeline executa as tasks declaradas chamando metodos do adapter do instrumento. O plugin recebe apenas dados RAW e deriva internamente quando necessario.",
        "raw_sources": "Lista de fontes RAW que o pipeline pode carregar do banco. Cada fonte define um source_key estavel, um mode e uma resolucao.",
        "raw_sources.source_key": "Chave estavel para referenciar a fonte RAW. Products apontam para a fonte via source_key.",
        "products": "Lista de produtos cientificos publicaveis. Cada produto define identidade cientifica, nivel, resolucao e tasks.",
        "products.scientific_product_key": "Identificador semantico e estavel do produto cientifico. Nao e um id tecnico nem de persistencia.",
        "products.source_key": "Referencia a fonte RAW usada como entrada para as tasks do produto.",
        "products.tasks.call": "Nome do metodo no adapter do instrumento que o pipeline deve invocar via getattr.",
        "products.tasks.format": "Formato esperado no retorno TimeSeriesSpecialistGeneratedFile.generated_file_format."
      }
    },
    "publication": {
      "nfs_root_path": "/mnt/cl/prj/craam/products",
      "public_root_url": "https://datasets.linea.org.br/craam/products",
      "path_pattern": "{instrument_lower}/{yyyy}/{mm}/{dd}",
      "docs": {
        "about": "Politica de publicacao em NFS e exposicao via HTTP.",
        "nfs_root_path": "Root fisico no NFS onde os arquivos finais sao persistidos.",
        "public_root_url": "Root HTTP publico correspondente aos dados no NFS.",
        "path_pattern": "Padrao relativo de diretorios por instrumento e data."
      }
    },
    "plugin": {
      "source_file": "/app/plugins/poemas/instrument.py",
      "entrypoint": "build_instrument",
      "adapter_class_name": "PoemasInstrument",
      "interface": "core.pipeline.instrument_adapter.InstrumentAdapter",
      "docs": {
        "about": "Plugin do instrumento. Aponta para o arquivo Python carregado dinamicamente e o simbolo entrypoint que devolve um InstrumentAdapter.",
        "source_file": "Caminho absoluto no SO para o arquivo do instrumento. O core nao utiliza sys.path para localizar instrumentos.",
        "entrypoint": "Nome do simbolo exportado pelo arquivo. Deve ser uma funcao callable sem parametros. Exemplo:\n\ndef build_instrument() -> InstrumentAdapter:\n    return PoemasInstrument()",
        "dependencies": "O instrumento executa no mesmo ambiente Python do core. Todas as dependencias importadas no arquivo do instrumento devem estar instaladas no ambiente do job."
      }
    }
  },

  // ---- SST
  {
    "_id": "SST",
    "instrument": "SST",
    "status": "active",
    "updated_at": "2026-01-25T20:07:13.180Z",
    "docs": {
      "about": "Documento de configuracao do instrumento. Centraliza conectividade, politica de particionamento por instrumento, regras de validacao de arquivos de entrada e politica de produtos cientificos gerados.",
      "status": "Controle operacional do instrumento. active habilita execucao automatica. inactive desabilita execucao automatica.",
      "updated_at": "Timestamp de alteracao do documento. Usado para auditoria e rastreabilidade da configuracao vigente."
    },
    "database": {
      "db_name": "sst_data",
      "connection": {
        "host": "msun_mongos",
        "port": {
          "$numberInt": "27017"
        },
        "params": {
          "authSource": "admin"
        },
        "options": "authSource=admin"
      },
      "docs": {
        "about": "Informacoes de conexao para o banco dedicado do instrumento. Um instrumento mapeia para exatamente um banco.",
        "db_name": "Nome do banco MongoDB onde residem as collections cientificas do instrumento.",
        "connection": "Parametros para compor a conexao do PyMongo no ambiente do container.",
        "connection.host": "Host do servico MongoDB acessado pelos jobs.",
        "connection.port": "Porta do servico MongoDB.",
        "connection.params": "Parametros estruturados opcionais, como authSource.",
        "connection.options": "String opcional de opcoes adicionais para compor a URI."
      }
    },
    "partitioning": {
      "target_docs_per_collection": {
        "$numberInt": "150000000"
      },
      "sun_hours_per_day": {
        "$numberInt": "12"
      },
      "docs": {
        "about": "Politica de particionamento do instrumento usada para construir o partition_map. Define o tamanho aproximado das collections fisicas.",
        "target_docs_per_collection": "Quantidade alvo de documentos por collection. O sistema sempre fecha particoes em dias inteiros.",
        "sun_hours_per_day": "Numero de horas por dia consideradas como janela efetiva de observacao. Afeta a estimativa de documentos por dia."
      }
    },
    "ingestion": {
      "time_field": "UTC_TIME",
      "native_resolution_modes": {
        "FAST": "5ms",
        "INTG": "40ms"
      },
      "file_discovery": {
        "scan_ignore_dirs": [
          "00_processed",
          "00_ignored",
          "99_formato_invalid"
        ],
        "include_prefixes": [
          "rs",
          "rf"
        ],
        "include_suffixes": [],
        "include_extensions": [],
        "exclude_extensions": [
          ".txt"
        ],
        "exclude_suffixes": [],
        "processed_dir_name": "00_processed",
        "ignored_dir_name": "00_ignored",
        "invalid_format_dir_name": "99_formato_invalid"
      },
      "docs": {
        "about": "Politica de ingestao e validacao de arquivos do instrumento.",
        "time_field": "Campo temporal primario persistido nos documentos cientificos.",
        "native_resolution_modes": "Mapa de modo observacional para resolucao nativa. FAST e alta cadencia. INTG e integracao.",
        "native_resolution_modes.FAST": "Resolucao nativa esperada para dados FAST.",
        "native_resolution_modes.INTG": "Resolucao nativa esperada para dados INTG.",
        "file_discovery": "Regras de descoberta e classificacao de arquivos locais antes do enfileiramento.",
        "file_discovery.scan_ignore_dirs": "Pastas que nao devem ser varridas.",
        "file_discovery.include_prefixes": "Prefixos aceitos no nome do arquivo. Para SST, bi rs rf.",
        "file_discovery.include_suffixes": "Sufixos aceitos no nome do arquivo.",
        "file_discovery.include_extensions": "Extensoes aceitas.",
        "file_discovery.exclude_extensions": "Extensoes explicitamente bloqueadas.",
        "file_discovery.exclude_suffixes": "Sufixos explicitamente bloqueados.",
        "file_discovery.processed_dir_name": "Pasta para arquivos validos e enfileirados.",
        "file_discovery.ignored_dir_name": "Pasta para arquivos que nao atendem a regra do instrumento.",
        "file_discovery.invalid_format_dir_name": "Pasta para arquivos com formato invalido."
      }
    },
    "export": {
      "raw_sources": [
        {
          "source_key": "FAST_5ms",
          "mode": "FAST",
          "resolution": "5ms"
        },
        {
          "source_key": "INTG_40ms",
          "mode": "INTG",
          "resolution": "40ms"
        }
      ],
      "products": [
        {
          "scientific_product_key": "raw_fast_5ms",
          "level": "raw",
          "product_resolution": "5ms",
          "source_key": "FAST_5ms",
          "tasks": [
            {
              "format": "FITS",
              "call": "GenerateFitsFileRawFormat"
            },
            {
              "format": "CSV",
              "call": "GenerateCSVFileRawFormat"
            }
          ]
        },
        {
          "scientific_product_key": "raw_intg_40ms",
          "level": "raw",
          "product_resolution": "40ms",
          "source_key": "INTG_40ms",
          "tasks": [
            {
              "format": "FITS",
              "call": "GenerateFitsFileRawFormat"
            },
            {
              "format": "CSV",
              "call": "GenerateCSVFileRawFormat"
            }
          ]
        },
        {
          "scientific_product_key": "derived_intg_100ms",
          "level": "derived",
          "product_resolution": "100ms",
          "source_key": "INTG_40ms",
          "tasks": [
            {
              "format": "FITS",
              "call": "GenerateFitsFileDerivedFormat100ms"
            },
            {
              "format": "CSV",
              "call": "GenerateCSVFileDerivedFormat100ms"
            }
          ]
        },
        {
          "scientific_product_key": "derived_intg_1s",
          "level": "derived",
          "product_resolution": "1s",
          "source_key": "INTG_40ms",
          "tasks": [
            {
              "format": "FITS",
              "call": "GenerateFitsFileDerivedFormat1s"
            },
            {
              "format": "CSV",
              "call": "GenerateCSVFileDerivedFormat1s"
            }
          ]
        }
      ],
      "docs": {
        "about": "Plano executavel de exportacao. O pipeline executa as tasks declaradas chamando metodos do adapter do instrumento. O plugin recebe apenas dados RAW e deriva internamente quando necessario.",
        "raw_sources": "Lista de fontes RAW que o pipeline pode carregar do banco. SST possui mais de uma fonte RAW, diferenciadas por mode e resolution.",
        "raw_sources.source_key": "Chave estavel para referenciar a fonte RAW. Products apontam para a fonte via source_key.",
        "products": "Lista de produtos cientificos publicaveis. Cada produto define identidade cientifica, nivel, resolucao e tasks.",
        "products.scientific_product_key": "Identificador semantico e estavel do produto cientifico. Nao e um id tecnico nem de persistencia.",
        "products.source_key": "Referencia a fonte RAW usada como entrada para as tasks do produto.",
        "products.tasks.call": "Nome do metodo no adapter do instrumento que o pipeline deve invocar via getattr.",
        "products.tasks.format": "Formato esperado no retorno TimeSeriesSpecialistGeneratedFile.generated_file_format."
      }
    },
    "publication": {
      "nfs_root_path": "/mnt/cl/prj/craam/products",
      "public_root_url": "https://datasets.linea.org.br/craam/products",
      "path_pattern": "{instrument_lower}/{yyyy}/{mm}/{dd}",
      "docs": {
        "about": "Politica de publicacao em NFS e exposicao via HTTP.",
        "nfs_root_path": "Root fisico no NFS onde os arquivos finais sao persistidos.",
        "public_root_url": "Root HTTP publico correspondente aos dados no NFS.",
        "path_pattern": "Padrao relativo de diretorios por instrumento e data."
      }
    },
    "plugin": {
      "source_file": "/app/plugins/sst/instrument.py",
      "entrypoint": "build_instrument",
      "adapter_class_name": "SstInstrument",
      "interface": "core.pipeline.instrument_adapter.InstrumentAdapter"
    }
  }
];

for (const raw of CATALOGO) {
  const d = EJSON.deserialize(raw, { relaxed: false });
  const r = m.instrument_catalog.replaceOne({ _id: d._id }, d, { upsert: true });
  print(`${d._id}: ${r.upsertedCount ? "inserido" : "substituido"}`);
}
print(`== instrument_catalog com ${m.instrument_catalog.countDocuments()} documento(s).`);
