# Material suplementar da tese MackSun

Este repositório reúne os artefatos da avaliação experimental, o pacote de referência para integração de instrumentos e a documentação técnica do MackSun.

| Seção da tese | Material | Localização |
|---|---|---|
| Apêndice A.1 — Artefatos de Reprodução Experimental | Execução das consultas Q1 a Q11, diagnóstico do MongoDB e resultados consolidados | [experimento/](experimento/) |
| Capítulo 6 e Apêndice A.2 — Artefatos de Integração de Instrumentos | Testador local com plugin do POEMAS, catálogo executável, contratos, dependências e amostra TRK | [integracao/Tester_Plugins_MackSun/](integracao/Tester_Plugins_MackSun/) |
| Apêndice A.2.1 — Instrument Catalog | Configurações de referência do POEMAS e do SST, reunidas em um array JSON com os caminhos locais removidos e o host substituído por `localhost` | [configuracao/instrument_catalog.json](configuracao/instrument_catalog.json) |
| Apêndice A.3 — Especificação Funcional do Portal Científico | Especificação e protótipos do portal MackSun | [portal/portal_escopo.pdf](portal/portal_escopo.pdf) |

## Execução do exemplo de integração

Obtenha uma cópia local do repositório e abra um terminal em `integracao/Tester_Plugins_MackSun/`. A amostra TRK e o catálogo executável do POEMAS estão nessa pasta. Instale as dependências com `python -m pip install -r requirements.txt` e execute `python testar_plugin.py`.

O arquivo `configuracao/instrument_catalog.json` reúne dois instrumentos para consulta. Para o testador, use o documento individual do POEMAS disponível na pasta do testador.

## Reprodução experimental

O script `query_benchmark_runner.js` pressupõe que a coleção do cenário escolhido já esteja carregada no MongoDB. Selecione a topologia e o volume nas variáveis `BENCHMARK_ARCHITECTURE` e `BENCHMARK_VOLUME`. Os cenários e o protocolo estão descritos no Capítulo 3. A planilha contém os resultados consolidados.

## Repositórios da implementação (Apêndice A.4)

- Pipeline científico — https://github.com/wiliansconde/macksunservices
- Backend — https://github.com/wiliansconde/MackSunBack
- Frontend — https://github.com/wiliansconde/MackSunFront
- Plugin do POEMAS — https://github.com/wiliansconde/macksun-plugin-poemas
- Plugin do SST — https://github.com/wiliansconde/macksun-plugin-sst
