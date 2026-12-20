// 04_criar_banco_portal.js
// Cria o banco do portal (macksundb), suas colecoes e indices (Passo 8 do Capitulo 7).
// Estrutura extraida do macksundb do MackSun (Azure Cosmos DB for MongoDB, servidor 8.0)
// em 2026-12-20. A colecao flares-bkp, copia de seguranca, nao faz parte da implantacao.
// Execute conectado ao servidor do portal, NAO ao cluster do pipeline.
// Idempotente: pode ser executado mais de uma vez.
// Antes de cada colecao ha a descricao do que ela guarda, quem grava e quem le, e um documento
// de exemplo, com dados pessoais substituidos por marcadores.
//
//   mongosh "<URI do banco do portal>" --file 04_criar_banco_portal.js
//
// Colecoes gravadas pelo pipeline: exported_files_to_cloud (JOB 05) e processed_file_trace (JOB 06).
// As demais sao gravadas pela API do portal.

const p = db.getSiblingDB((process.env.DB_PORTAL_NAME || "macksundb").trim());
const existentes = p.getCollectionNames();
const criar = (nome) => {
  if (existentes.includes(nome)) { print(`colecao existe  ${nome}`); return; }
  p.createCollection(nome, {});
  print(`colecao criada  ${nome}`);
};

// ---- access_requests
// Guarda: Pedidos de acesso feitos na tela de cadastro do portal, com o perfil solicitado e a decisao.
// Grava e le: API do portal.
// Observacao: createdAt e updatedAt estao gravados como texto nesta colecao, e nao como data.
// Exemplo de documento, em EJSON canonico. Nao e inserido.
// {
//   "_id": {
//     "$oid": "699dec4ae4db2772bf073024"
//   },
//   "name": "<nome>",
//   "email": "<email>",
//   "password": "<hash bcrypt>",
//   "requestedProfile": "ADMINISTRATOR",
//   "justification": "ascd",
//   "status": "REJECTED",
//   "createdAt": "2025-08-24T19:09:05.990Z",
//   "updatedAt": "2025-08-24T19:09:55.535Z",
//   "_class": "com.macksun.core_api.entity.AccessRequest"
// }
criar("access_requests");

// ---- exported_files_to_cloud
// Guarda: Catalogo de produtos publicados: um documento por produto, dia e formato, com a URL publica. E o que a busca do portal consulta.
// Grava: JOB 05. Le: API do portal.
// Exemplo de documento, em EJSON canonico. Nao e inserido.
// {
//   "_id": {
//     "$oid": "69e981ad6386b766c30ef2a0"
//   },
//   "INSTRUMENT": "POEMAS",
//   "RESOLUTION": "10ms",
//   "DATE": {
//     "$date": {
//       "$numberLong": "1727740800000"
//     }
//   },
//   "FORMAT": "FITS",
//   "CONTAINER_NAME": "POEMAS",
//   "BLOB_PATH": "poemas/2024/10/01/POEMAS_raw_10ms_FITS_98c9d31222d8.fits.zip",
//   "PUBLIC_URL": "https://datasets.linea.org.br/craam/products/poemas/2024/10/01/POEMAS_raw_10ms_FITS_98c9d31222d8.fits.zip",
//   "CREATED_AT": {
//     "$date": {
//       "$numberLong": "1776910754689"
//     }
//   },
//   "SYNCHRONIZED_AT": {
//     "$date": {
//       "$numberLong": "1776910754689"
//     }
//   }
// }
criar("exported_files_to_cloud");
p.getCollection("exported_files_to_cloud").createIndex({"instrument":1,"resolution":1,"date":1,"format":1,"_id":1}, {"name":"instrument_1_resolution_1_date_1_format_1__id_1"});
p.getCollection("exported_files_to_cloud").createIndex({"DATE":-1}, {"name":"DATE_-1"});

// ---- flares
// Guarda: Registro de eventos solares (flares) exibidos no portal.
// Grava e le: API do portal.
// Observacao: dateTime, createdAt e updatedAt estao gravados como texto nesta colecao.
// Exemplo de documento, em EJSON canonico. Nao e inserido.
// {
//   "_id": {
//     "$oid": "69f240919dca538b9f072f8a"
//   },
//   "dateTime": "2011-12-25T18:14:00.000Z",
//   "classType": "M4.0",
//   "description": "Solar flare in region 11387 recorded at 2011-12-25 18:14 (UTC) by the POEMAS instrument. Part of the MackSun solar dataset for solar flare records, solar time series, solar radio data and space weather analysis.",
//   "deleted": false,
//   "createdAt": "2026-04-14T22:30:26.029Z",
//   "updatedAt": "2026-04-14T22:30:26.029Z",
//   "updatedBy": "initial_load",
//   "telescopes": "POEMAS",
//   "_class": "com.macksun.core_api.entity.Flare"
// }
criar("flares");

// ---- processed_file_trace
// Guarda: Copia do historico de processamento de cada arquivo bruto, exibida na area administrativa.
// Grava: JOB 06. Le: API do portal.
// Exemplo de documento, em EJSON canonico. Nao e inserido.
// {
//   "_id": {
//     "$oid": "69eae84bb981f23cb3066640"
//   },
//   "FILEPATH": "2024\\M10\\D01\\00_processed\\SunTrack_241001_170001.TRK",
//   "ACTIONS": [
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1775851176191"
//         }
//       },
//       "ACTION": "Created by: system_initial_load"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1775851176196"
//         }
//       },
//       "ACTION": "ChangeStatus: PENDING"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1775851357951"
//         }
//       },
//       "ACTION": "ChangeStatus: IN_PROCESSING"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1775851357953"
//         }
//       },
//       "ACTION": "Selected for processing"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1775851357963"
//         }
//       },
//       "ACTION": "File size: 5706508 bytes"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1775851371448"
//         }
//       },
//       "ACTION": "Insert progress batch=5 inserted_total=250000 attempted_total=354000 dup_total=0 failed_total=0"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1775851375231"
//         }
//       },
//       "ACTION": "Insert summary: attempted=354000 inserted=354000 dup=0 failed=0 batches=8"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1775851375236"
//         }
//       },
//       "ACTION": "Lines successfully inserted in database: 354000"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1775851375239"
//         }
//       },
//       "ACTION": "File lines parsed: 354000"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1775851375242"
//         }
//       },
//       "ACTION": "Collection set: data_POEMAS_raw_10ms_20240902_20241003"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1775851375246"
//         }
//       },
//       "ACTION": "ChangeStatus: COMPLETED"
//     },
//     {
//       "CREATED_ON": {
//         "$date": {
//           "$numberLong": "1775851375249"
//         }
//       },
//       "ACTION": "Processing completed"
//     }
//   ],
//   "FILE_FULL_PATH": "/data/2024/M10/D01/00_processed/SunTrack_241001_170001.TRK",
//   "LAST_UPDATED_TIMESTAMP": {
//     "$date": {
//       "$numberLong": "1775851375249"
//     }
//   },
//   "STATUS": "COMPLETED",
//   "FILE_SIZE_BYTES": {
//     "$numberInt": "5706508"
//   },
//   "COLLECTION_NAME": "data_POEMAS_raw_10ms_20240902_20241003",
//   "CREATED_TIMESTAMP": {
//     "$date": {
//       "$numberLong": "1775851176191"
//     }
//   },
//   "USER": "System",
//   "SYNCHRONIZED_AT": {
//     "$date": {
//       "$numberLong": "1777002568282"
//     }
//   }
// }
criar("processed_file_trace");

// ---- profile_upgrade_requests
// Guarda: Pedidos de mudanca de perfil feitos por usuarios ja cadastrados.
// Grava e le: API do portal.
// Nome e e-mail foram substituidos por marcadores.
// Exemplo de documento, em EJSON canonico. Nao e inserido.
// {
//   "_id": {
//     "$oid": "69af48f1c60aed667116d69e"
//   },
//   "userId": "699deb7cf7400704cd072f8f",
//   "username": "<email>",
//   "email": "<email>",
//   "fullName": "<nome completo>",
//   "currentProfile": "SOLAR_PHYSICIST",
//   "requestedProfile": "CRAAM_RESEARCHER",
//   "justification": "test",
//   "status": "APPROVED",
//   "createdAt": {
//     "$date": {
//       "$numberLong": "1773095153293"
//     }
//   },
//   "updatedAt": {
//     "$date": {
//       "$numberLong": "1773095789271"
//     }
//   },
//   "_class": "com.macksun.core_api.entity.ProfileUpgradeRequest"
// }
criar("profile_upgrade_requests");

// ---- users
// Guarda: Usuarios do portal, com perfil, instrumentos e resolucoes liberados, paginas acessiveis e limite de dias por exportacao.
// Grava e le: API do portal. A senha e guardada como hash bcrypt.
// Observacao: createdAt e updatedAt estao gravados como texto nesta colecao. Nome, e-mail e hash foram substituidos por marcadores.
// Exemplo de documento, em EJSON canonico. Nao e inserido.
// {
//   "_id": {
//     "$oid": "699deb7bf7400704cd072f8b"
//   },
//   "username": "<email>",
//   "password": "<hash bcrypt>",
//   "firstName": "<nome>",
//   "fullName": "<nome completo>",
//   "email": "<email>",
//   "active": true,
//   "deleted": false,
//   "createdAt": "2025-10-13T22:44:01.573Z",
//   "updatedAt": "2025-10-30T02:16:10.083Z",
//   "updatedBy": "system",
//   "profile": {
//     "type": "CRAAM_RESEARCHER",
//     "permissions": "Full Access",
//     "instruments": {
//       "SST": [
//         "sst_5ms",
//         "sst_40ms",
//         "sst_100ms",
//         "sst_1s"
//       ],
//       "POEMAS": [
//         "poemas_10ms",
//         "poemas_100ms"
//       ]
//     },
//     "accessiblePages": [
//       {
//         "name": "Request Profile Upgrade",
//         "url": "/request-upgrade",
//         "order": {
//           "$numberInt": "10"
//         }
//       },
//       {
//         "name": "Change Password",
//         "url": "/change-password",
//         "order": {
//           "$numberInt": "15"
//         }
//       },
//       {
//         "name": "About Me",
//         "url": "/about-me",
//         "order": {
//           "$numberInt": "25"
//         }
//       }
//     ],
//     "maxExportDays": {
//       "$numberInt": "3"
//     }
//   },
//   "_class": "com.macksun.core_api.entity.User"
// }
criar("users");
p.getCollection("users").createIndex({"email":1}, {"name":"email_1","unique":true});

// ---- wiki
// Guarda: Trechos de codigo exibidos no portal para ler os produtos de cada instrumento e formato.
// Grava e le: API do portal.
// Exemplo de documento, em EJSON canonico. Nao e inserido.
// {
//   "_id": {
//     "$oid": "699deb6215ada55dba072f8a"
//   },
//   "instrument": "POEMAS",
//   "format": "FITS",
//   "description": "How to Read and Display POEMAS FITS Data in Google Colab",
//   "code": "# === POEMAS FITS File Viewer for Cloud Notebooks (e.g., Google Colab) ===\n\n# Step 1: Install the necessary library\n# The '!' command runs a shell command in Colab/Jupyter.\n# We install astropy, as pandas and numpy are usually pre-installed.\nprint(\"Installing astropy library...\")\n!pip install astropy -q # '-q' makes the output quieter\n\n# Step 2: Import all required libraries\nimport zipfile\nimport io\nimport requests\nfrom astropy.io import fits\nimport pandas as pd\nimport numpy as np\nprint(\"Libraries installed and imported successfully.\")\n\n\n# --- CONFIGURATION ---\n# You can change the URL or the number of rows to display here.\n\n# 1. The URL of the ZIP file to be analyzed.\n#\n# To find and use other data files, follow these steps:\n#   1. Access the 'Download Data' page on the MackSun Portal.\n#   2. Perform your search by instrument type and date range, then click 'Search'.\n#   3. From the results list, find the file you are interested in.\n#   4. Click the \"Copy URL\" button next to that file.\n#   5. Paste the copied link below to replace the example URL.\n#\nFILE_URL = 'https://datasets.linea.org.br/craam/products/poemas/2013/01/05/POEMAS_derived_1s_FITS_d548d1088262.fits.zip'\n\n# 2. The local name to save the downloaded file in the notebook's environment.\nLOCAL_FILENAME = 'poemas_download.zip'\n\n# 3. How many lines of data you want to display.\nNUM_ROWS_TO_DISPLAY = 5\n\n# --- END OF CONFIGURATION ---\n\n\ndef download_file_from_url(url: str, local_path: str) -> bool:\n    \"\"\"\n    Downloads a file from a URL and saves it locally.\n    Returns True on success, False on failure.\n    \"\"\"\n    print(f\"\\nDownloading file from: {url}\")\n    try:\n        # Send a GET request to the URL\n        response = requests.get(url)\n        # Raise an exception if the download failed (e.g., 404 Not Found)\n        response.raise_for_status()\n        \n        # Write the content of the response to a local file\n        with open(local_path, 'wb') as f:\n            f.write(response.content)\n            \n        print(f\"Successfully downloaded and saved to '{local_path}'\")\n        return True\n    except requests.exceptions.RequestException as e:\n        print(f\"ERROR: Failed to download the file. {e}\")\n        return False\n\n\ndef display_poemas_fits_data(file_path: str, num_rows: int):\n    \"\"\"\n    Reads, processes, and displays the content of a local POEMAS FITS file.\n    \"\"\"\n    print(f\"\\nReading data from: {file_path}\\n\")\n    try:\n        # This part of the code is the same as the local version\n        with zipfile.ZipFile(file_path, 'r') as zf:\n            fits_filename = next((name for name in zf.namelist() if name.lower().endswith('.fits')), None)\n            if not fits_filename:\n                print(f\"ERROR: No .fits file found inside the ZIP archive.\")\n                return\n\n            with zf.open(fits_filename) as fits_file_in_zip:\n                fits_content = fits_file_in_zip.read()\n            fits_buffer = io.BytesIO(fits_content)\n\n            with fits.open(fits_buffer) as hdul:\n                header = hdul[0].header\n                data_table = hdul[1].data\n\n                native_dtype = data_table.dtype.newbyteorder()\n                native_endian_data = data_table.astype(native_dtype)\n\n                df = pd.DataFrame(native_endian_data)\n                df['ISO_DATETIME'] = pd.to_datetime(df['ISO_DATETIME'].str.strip())\n\n                print(\"==== HEADER ====\")\n                for card in header.cards:\n                    if card.keyword and card.keyword not in ['COMMENT', 'HISTORY', '']:\n                        print(f\"{card.keyword}: {card.value}\")\n\n                print(\"\\n***************\")\n                print(\"*** Observations Data Fields ***\")\n                print(\"***************\")\n\n                for index, row in df.head(num_rows).iterrows():\n                    print(f\"===== LINE {index + 1} =====\")\n                    for col_name, value in row.items():\n                        if col_name == 'ISO_DATETIME':\n                            display_time = value.strftime('%Y-%m-%d %H:%M:%S')\n                            print(f\"{col_name}: {display_time}\")\n                        else:\n                            print(f\"{col_name}: {value}\")\n                    print()\n\n    except FileNotFoundError:\n        print(f\"ERROR: The file was not found. Please check the ZIP_FILE_PATH.\")\n    except Exception as e:\n        print(f\"An unexpected error occurred: {e}\")\n\n\n# --- SCRIPT EXECUTION ---\n# The script starts running here.\nif __name__ == \"__main__\":\n    # First, download the file from the URL.\n    if download_file_from_url(FILE_URL, LOCAL_FILENAME):\n        # If the download was successful, process and display the file's content.\n        display_poemas_fits_data(LOCAL_FILENAME, NUM_ROWS_TO_DISPLAY)",
//   "author": "Wilians Conde",
//   "lastUpdated": {
//     "$date": {
//       "$numberLong": "1777187126760"
//     }
//   },
//   "_class": "com.macksun.core_api.entity.WikiSnippetEntity"
// }
criar("wiki");

print("== " + p.getName() + ": " + p.getCollectionNames().length + " colecoes.");
