// 01_criar_banco_sistema.js
// Cria o banco de sistema do MackSun (craam_master), suas colecoes e indices.
// Estrutura extraida do ambiente MackSun em 2026-12-20.
// A colecao processed_file_trace_bkp, copia de seguranca, nao faz parte da implantacao.
// Os bancos cientificos nao sao criados aqui: cada instrumento tem o seu banco dedicado,
// e o JOB 02 cria as colecoes dentro dele.
// Idempotente: pode ser executado mais de uma vez.
// Antes de cada colecao ha a descricao do que ela guarda, quem grava e quem le, e um documento
// de exemplo. Nos exemplos, {"$numberInt"} e Int32, {"$date"} e data (milissegundos desde 1970 UTC)
// e {"$oid"} e ObjectId.
//
//   mongosh "mongodb://<host>:<porta>" --file 01_criar_banco_sistema.js

const m = db.getSiblingDB((process.env.DB_MASTER_NAME || "craam_master").trim());
const existentes = m.getCollectionNames();
const criar = (nome) => {
  if (existentes.includes(nome)) { print(`colecao existe  ${nome}`); return; }
  m.createCollection(nome, {});
  print(`colecao criada  ${nome}`);
};

// ---- global_data_statistics
// Guarda: Numero de registros por instrumento, resolucao e dia de observacao.
// Grava: JOB 02, ao fim da ingestao de cada arquivo. Le: JOB 03, para saber quais dias ja podem gerar produtos.
// Exemplo de documento, em EJSON canonico. Nao e inserido.
// {
//   "_id": {
//     "$oid": "69ec5a81473ea2dfe7eb512d"
//   },
//   "DATE": {
//     "$date": {
//       "$numberLong": "1728086400000"
//     }
//   },
//   "INSTRUMENT": "POEMAS",
//   "RESOLUTION": "10ms",
//   "COLLECTION_NAME": "data_POEMAS_raw_10ms_20241004_20241104",
//   "DOCUMENTS_COUNT": {
//     "$numberInt": "3823800"
//   },
//   "LAST_CALCULATED": {
//     "$date": {
//       "$numberLong": "1777100525504"
//     }
//   }
// }
criar("global_data_statistics");
m.getCollection("global_data_statistics").createIndex({"instrument":1,"resolution":1,"date":1}, {"name":"instrument_1_resolution_1_date_1"});

// ---- instrument_catalog
// Guarda: Configuracao de cada instrumento: banco dedicado, L e H, regras de descoberta de arquivos, produtos e plugin.
// Grava: script 02_inserir_catalogo.js. Le: JOBs 01 a 04. O documento completo esta no script 02.
criar("instrument_catalog");
m.getCollection("instrument_catalog").createIndex({"instrument":1}, {"name":"instrument_1"});

// ---- partition_map
// Guarda: Unidades logicas de armazenamento: para cada instrumento, modo, resolucao e nivel, a janela de datas e a colecao do banco cientifico que a guarda.
// Grava: JOB 02, ao criar uma unidade nova. Le: JOB 02, para achar a unidade de uma data, e JOB 04, para ler os registros de um dia.
// Exemplo de documento, em EJSON canonico. Nao e inserido.
// {
//   "_id": {
//     "$oid": "69ec62ee473ea2dfe7eb889e"
//   },
//   "LEVEL": "raw",
//   "INSTRUMENT": "POEMAS",
//   "MODE": "DEFAULT",
//   "RESOLUTION": "10ms",
//   "START_DATE": {
//     "$date": {
//       "$numberLong": "1725235200000"
//     }
//   },
//   "END_DATE": {
//     "$date": {
//       "$numberLong": "1727999999000"
//     }
//   },
//   "COLLECTION_NAME": "data_POEMAS_raw_10ms_20240902_20241003",
//   "CREATED_AT": {
//     "$date": {
//       "$numberLong": "1777099502385"
//     }
//   },
//   "UPDATED_AT": {
//     "$date": {
//       "$numberLong": "1777099502385"
//     }
//   }
// }
criar("partition_map");
m.getCollection("partition_map").createIndex({"INSTRUMENT":1,"MODE":1,"RESOLUTION":1,"LEVEL":1,"START_DATE":1,"END_DATE":1}, {"name":"INSTRUMENT_1_MODE_1_RESOLUTION_1_LEVEL_1_START_DATE_1_END_DATE_1","unique":true});

// ---- processed_file_trace
// Guarda: Historico de cada arquivo bruto: todas as acoes, em ordem, desde a descoberta ate a conclusao ou falha.
// Grava: JOBs 01 e 02. Le: JOB 06, que copia o historico para o banco do portal e marca cloud_synchronized.
// Exemplo de documento, em EJSON canonico. Nao e inserido.
// {
//   "_id": {
//     "$oid": "69ec5c18473ea2dfe7eb5146"
//   },
//   "FILEPATH": "2024\\M10\\D01\\00_processed\\SunTrack_241001_130001.TRK",
//   "ACTIONS": [
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777097752256"
//         }
//       },
//       "ACTION": "Created by: system_initial_load"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777097752261"
//         }
//       },
//       "ACTION": "ChangeStatus: PENDING"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777098872269"
//         }
//       },
//       "ACTION": "ChangeStatus: IN_PROCESSING"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777098872271"
//         }
//       },
//       "ACTION": "Selected for processing"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777098872279"
//         }
//       },
//       "ACTION": "File size: 0 bytes"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777098872664"
//         }
//       },
//       "ACTION": "ChangeStatus: FAILED"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777098872666"
//         }
//       },
//       "ACTION": "Processing error: [Errno 2] No such file or directory: '/data/2024/M10/D01/00_processed/SunTrack_241001_130001.TRK'"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777098872669"
//         }
//       },
//       "ACTION": "Stack trace: Traceback (most recent call last):\n  File \"/app/pipeline/core/pipeline/time_series_ingestion/file_ingestion_from_queue_use_case.py\", line 104, in process_one\n    r = self._process_one_ingestion(\n        msg=msg,\n    ...<4 lines>...\n        update_availability_stats=update_availability_stats,\n    )\n  File \"/app/pipeline/core/pipeline/time_series_ingestion/file_ingestion_from_queue_use_case.py\", line 178, in _process_one_ingestion\n    load_result = adapter.load_data(\n        spec=spec,\n        file_full_path=msg.file_full_path,\n    )\n  File \"/app/plugins/poemas/instrument.py\", line 33, in load_data\n    return self._ingestion.load_data(spec, file_full_path)\n           ~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^\n  File \"/app/plugins/poemas/poemas_ingestion.py\", line 29, in load_data\n    header, data = read_and_decode_poemas_file(file_full_path)\n                   ~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^\n  File \"/app/plugins/poemas/poemas_binary_reader.py\", line 15, in read_and_decode_poemas_file\n    with open(path, \"rb\") as f:\n         ~~~~^^^^^^^^^^^^\nFileNotFoundError: [Errno 2] No such file or directory: '/data/2024/M10/D01/00_processed/SunTrack_241001_130001.TRK'"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777098943134"
//         }
//       },
//       "ACTION": "Created by: system_initial_load"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777098943138"
//         }
//       },
//       "ACTION": "ChangeStatus: PENDING"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777099497495"
//         }
//       },
//       "ACTION": "ChangeStatus: IN_PROCESSING"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777099497498"
//         }
//       },
//       "ACTION": "Selected for processing"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777099497507"
//         }
//       },
//       "ACTION": "File size: 5704896 bytes"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777099514640"
//         }
//       },
//       "ACTION": "Insert progress batch=5 inserted_total=250000 attempted_total=353900 dup_total=0 failed_total=0"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777099519005"
//         }
//       },
//       "ACTION": "Insert summary: attempted=353900 inserted=353900 dup=0 failed=0 batches=8"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777099519010"
//         }
//       },
//       "ACTION": "Lines successfully inserted in database: 353900"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777099519011"
//         }
//       },
//       "ACTION": "File lines parsed: 353900"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777099519016"
//         }
//       },
//       "ACTION": "Collection set: data_POEMAS_raw_10ms_20240902_20241003"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777099519020"
//         }
//       },
//       "ACTION": "ChangeStatus: COMPLETED"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1777099519022"
//         }
//       },
//       "ACTION": "Processing completed"
//     }
//   ],
//   "FILE_FULL_PATH": "/data/2024/M10/D01/00_processed/SunTrack_241001_130001.TRK",
//   "LAST_UPDATED_TIMESTAMP": {
//     "$date": {
//       "$numberLong": "1777099519022"
//     }
//   },
//   "STATUS": "COMPLETED",
//   "FILE_SIZE_BYTES": {
//     "$numberInt": "5704896"
//   },
//   "COLLECTION_NAME": "data_POEMAS_raw_10ms_20240902_20241003"
// }
criar("processed_file_trace");

// ---- queue_file_ingestion
// Guarda: Fila de ingestao: um item por arquivo bruto, com status, colecao de destino e estatisticas da gravacao.
// Grava: JOB 01 (item PENDING). Consome: JOB 02 (IN_PROCESSING, COMPLETED ou FAILED).
// Exemplo de documento, em EJSON canonico. Nao e inserido.
// {
//   "_id": {
//     "$oid": "69ec60bff75a9ddaca959c45"
//   },
//   "FILEPATH": "2024\\M10\\D01\\00_processed\\SunTrack_241001_130001.TRK",
//   "FILE_FULL_PATH": "/data/2024/M10/D01/00_processed/SunTrack_241001_130001.TRK",
//   "ZIP_FILE_TYPE": "",
//   "FILE_SIZE": {
//     "$numberInt": "5704896"
//   },
//   "FILE_LINES_QTY": {
//     "$numberInt": "353900"
//   },
//   "USER": "system_initial_load",
//   "STATUS": "COMPLETED",
//   "COLLECTION_NAME": "data_POEMAS_raw_10ms_20240902_20241003",
//   "START_TIMESTAMP": {
//     "$date": {
//       "$numberLong": "1777098943130"
//     }
//   },
//   "LAST_UPDATED_TIMESTAMP": {
//     "$date": {
//       "$numberLong": "1777099519008"
//     }
//   },
//   "FINISHED_TIMESTAMP": {
//     "$date": {
//       "$numberLong": "1777099519008"
//     }
//   },
//   "INSTRUMENT_NAME": "POEMAS",
//   "FILE_SIZE_BYTES": {
//     "$numberInt": "5704896"
//   },
//   "RETRY_COUNT": {
//     "$numberInt": "0"
//   },
//   "PROCESSING_START_TIMESTAMP": {
//     "$date": {
//       "$numberLong": "1777099497481"
//     }
//   },
//   "LINES_INSERTED": {
//     "$numberInt": "353900"
//   },
//   "PROCESSING_STATS": {
//     "STARTED_AT": {
//       "$date": {
//         "$numberLong": "1777099497481"
//       }
//     },
//     "LAST_UPDATE_AT": {
//       "$date": {
//         "$numberLong": "1777099519002"
//       }
//     },
//     "BATCHES_TOTAL": {
//       "$numberInt": "8"
//     },
//     "TOTAL_RECORDS_ATTEMPTED": {
//       "$numberInt": "353900"
//     },
//     "TOTAL_RECORDS_EXPECTED": {
//       "$numberInt": "353900"
//     },
//     "TOTAL_RECORDS_INSERTED": {
//       "$numberInt": "353900"
//     },
//     "TOTAL_DUPLICATES": {
//       "$numberInt": "0"
//     },
//     "TOTAL_FAILED": {
//       "$numberInt": "0"
//     },
//     "LAST_BATCH": {
//       "$numberInt": "8"
//     },
//     "LAST_BATCH_SIZE": {
//       "$numberInt": "3900"
//     },
//     "SUMMARY": {
//       "DB_NAME": "poemas_data",
//       "COLLECTION_NAME": "data_POEMAS_raw_10ms_20240902_20241003",
//       "ATTEMPTED_COUNT": {
//         "$numberInt": "353900"
//       },
//       "INSERTED_COUNT": {
//         "$numberInt": "353900"
//       },
//       "DUPLICATE_COUNT": {
//         "$numberInt": "0"
//       },
//       "FAILED_COUNT": {
//         "$numberInt": "0"
//       },
//       "BATCHES": {
//         "$numberInt": "8"
//       },
//       "UPDATED_AT": {
//         "$date": {
//           "$numberLong": "1777099519002"
//         }
//       }
//     },
//     "FINISHED_AT": {
//       "$date": {
//         "$numberLong": "1777099519008"
//       }
//     }
//   }
// }
criar("queue_file_ingestion");
m.getCollection("queue_file_ingestion").createIndex({"FILEPATH":1}, {"name":"FILEPATH_1","unique":true});
m.getCollection("queue_file_ingestion").createIndex({"STATUS":1,"START_TIMESTAMP":1}, {"name":"STATUS_1_START_TIMESTAMP_1"});
m.getCollection("queue_file_ingestion").createIndex({"STATUS":1,"LAST_UPDATED_TIMESTAMP":1}, {"name":"STATUS_1_LAST_UPDATED_TIMESTAMP_1"});

// ---- queue_generate_file_to_export_to_cloud
// Guarda: Fila de exportacao: um pedido por produto cientifico e dia, com as URLs publicadas e o status de sincronizacao com o portal.
// Grava: JOB 03 (pedido PENDING). Consome: JOB 04 (gera e publica os ZIPs). Atualiza: JOB 05 (SYNC_STATUS de cada publicacao).
// Exemplo de documento, em EJSON canonico. Nao e inserido.
// {
//   "_id": {
//     "$oid": "69dc06a26e8223434839fd9a"
//   },
//   "INSTRUMENT": "POEMAS",
//   "SCIENTIFIC_PRODUCT_KEY": "raw_10ms",
//   "PRODUCT_RESOLUTION": "10ms",
//   "DATE": {
//     "$date": {
//       "$numberLong": "1727740800000"
//     }
//   },
//   "STATUS": "COMPLETED",
//   "CREATED_AT": {
//     "$date": {
//       "$numberLong": "1776027298878"
//     }
//   },
//   "LAST_UPDATED": {
//     "$date": {
//       "$numberLong": "1776910765632"
//     }
//   },
//   "GENERATED_COUNT": {
//     "$numberInt": "2"
//   },
//   "GENERATED_PUBLIC_URLS": [
//     "https://datasets.linea.org.br/craam/products/poemas/2024/10/01/POEMAS_raw_10ms_FITS_98c9d31222d8.fits.zip",
//     "https://datasets.linea.org.br/craam/products/poemas/2024/10/01/POEMAS_raw_10ms_CSV_018d9be9da33.csv.zip"
//   ],
//   "PUBLICATIONS": [
//     {
//       "FORMAT": "FITS",
//       "PUBLIC_URL": "https://datasets.linea.org.br/craam/products/poemas/2024/10/01/POEMAS_raw_10ms_FITS_98c9d31222d8.fits.zip",
//       "BLOB_PATH": "poemas/2024/10/01/POEMAS_raw_10ms_FITS_98c9d31222d8.fits.zip",
//       "NFS_ZIP_FULL_PATH": "/mnt/cl/prj/craam/products/poemas/2024/10/01/POEMAS_raw_10ms_FITS_98c9d31222d8.fits.zip",
//       "SYNCHRONIZED_AT": {
//         "$date": {
//           "$numberLong": "1776910765363"
//         }
//       },
//       "SYNC_ERROR_MESSAGE": "",
//       "SYNC_STATUS": "COMPLETED"
//     },
//     {
//       "FORMAT": "CSV",
//       "PUBLIC_URL": "https://datasets.linea.org.br/craam/products/poemas/2024/10/01/POEMAS_raw_10ms_CSV_018d9be9da33.csv.zip",
//       "BLOB_PATH": "poemas/2024/10/01/POEMAS_raw_10ms_CSV_018d9be9da33.csv.zip",
//       "NFS_ZIP_FULL_PATH": "/mnt/cl/prj/craam/products/poemas/2024/10/01/POEMAS_raw_10ms_CSV_018d9be9da33.csv.zip",
//       "SYNCHRONIZED_AT": {
//         "$date": {
//           "$numberLong": "1776910765632"
//         }
//       },
//       "SYNC_ERROR_MESSAGE": "",
//       "SYNC_STATUS": "COMPLETED"
//     }
//   ]
// }
criar("queue_generate_file_to_export_to_cloud");
m.getCollection("queue_generate_file_to_export_to_cloud").createIndex({"instrument":1,"resolution":1,"date":1}, {"name":"instrument_1_resolution_1_date_1"});

print("== " + m.getName() + ": " + m.getCollectionNames().length + " colecoes.");
