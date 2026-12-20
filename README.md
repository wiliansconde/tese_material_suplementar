# Material suplementar da tese MackSun

Este repositório reúne os artefatos da avaliação experimental, o pacote de referência para integração de instrumentos, o pacote de implantação em outra instituição e a documentação técnica do MackSun.

| Seção da tese | Material | Localização |
|---|---|---|
| Artefatos de Reprodução Experimental (Apêndice A.1) | Execução das consultas Q1 a Q11, diagnóstico do MongoDB e resultados consolidados | [experimento/](experimento/) |
| Artefatos de Integração de Instrumentos (Capítulo 6 e Apêndice A.2) | Testador local com plugin do POEMAS, catálogo executável, contratos, dependências e amostra TRK | [integracao/Tester_Plugins_MackSun/](integracao/Tester_Plugins_MackSun/) |
| Instrument Catalog (Apêndice A.2.1) | Configurações de referência do POEMAS e do SST, reunidas em um array JSON com os caminhos locais removidos e o host substituído por `localhost` | [configuracao/instrument_catalog.json](configuracao/instrument_catalog.json) |
| Especificação Funcional do Portal Científico (Apêndice A.3) | Funcionalidades, perfis de acesso e administração do portal MackSun | [portal/portal_especificacao.pdf](portal/portal_especificacao.pdf) |
| Pacote de Implantação (Capítulo 7 e Apêndice A.5) | Configuração e inicialização do cluster, scripts dos bancos e do catálogo e modelos de configuração e agendamento | [Scripts_Bancos_Nova_Instituicao/](Scripts_Bancos_Nova_Instituicao/) |

## Execução do exemplo de integração

Obtenha uma cópia local do repositório e abra um terminal em `integracao/Tester_Plugins_MackSun/`. A amostra TRK e o catálogo executável do POEMAS estão nessa pasta. Instale as dependências com `python -m pip install -r requirements.txt` e execute `python testar_plugin.py`.

O arquivo `configuracao/instrument_catalog.json` reúne dois instrumentos para consulta. Para o testador, use o documento individual do POEMAS disponível na pasta do testador. Para cadastrar os instrumentos na implantação, use [02_inserir_catalogo.js](Scripts_Bancos_Nova_Instituicao/02_inserir_catalogo.js) do pacote do Capítulo 7.

## Reprodução experimental

O script `query_benchmark_runner.js` pressupõe que a coleção do cenário escolhido já esteja carregada no MongoDB. Selecione a topologia e o volume nas variáveis `BENCHMARK_ARCHITECTURE` e `BENCHMARK_VOLUME`. Os cenários e o protocolo estão descritos no Capítulo 3. A planilha contém os resultados consolidados.

## Repositórios da implementação (Apêndice A.4)

O código da implementação está com acesso restrito nesta etapa da pesquisa e será aberto em etapa posterior. Os endereços abaixo são os indicados na tese.

- [Pipeline científico](https://github.com/wiliansconde/macksunservices)
- [Backend](https://github.com/wiliansconde/MackSunBack)
- [Frontend](https://github.com/wiliansconde/MackSunFront)
- [Plugin do POEMAS](https://github.com/wiliansconde/macksun-plugin-poemas)
- [Plugin do SST](https://github.com/wiliansconde/macksun-plugin-sst)
