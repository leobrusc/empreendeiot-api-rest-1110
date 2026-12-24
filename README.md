# EmpreendeIOT — API REST e Pipeline de Mensageria

**Identificação do aluno:** 1110

## 1. Visão geral

Projeto de solução tecnológica IoT com API REST, mensageria assíncrona e processamento resiliente de eventos. Utiliza Flask, RabbitMQ, SQLite e Docker Compose.

A implementação foi preparada e validada localmente, contemplando validação de eventos, persistência idempotente, tratamento de falhas, retry e Dead Letter Queue (DLQ).

## 2. Arquitetura

A solução possui três serviços:

- **API REST (Flask):** disponibiliza endpoints de saúde, validação de dados de dispositivos e consulta de indicadores.
- **RabbitMQ:** realiza a intermediação e o roteamento de mensagens IoT.
- **IoT Worker:** consome eventos, valida o contrato, persiste os dados e trata falhas.

O SQLite é compartilhado entre API e worker por meio de volume Docker persistente.

### Modos de processamento

- **Batch:** `simulador_iot.py` gera um conjunto de eventos e `consumidor.py` processa o lote localmente, permitindo validar persistência, duplicidade e eventos inválidos.
- **Streaming:** o RabbitMQ recebe eventos publicados e o `worker_main.py` realiza o consumo assíncrono, com ACK manual, retry, DLQ e reconexão automática.

Os dois modos demonstram estratégias distintas de processamento. O modo Batch é executado localmente e não representa publicação de lote no broker.

## 3. Tecnologias

- Python 3.12
- Flask 3.1
- RabbitMQ 4 com Management
- SQLite
- Pika
- Docker e Docker Compose
- GitHub Actions

## 4. Endpoints REST

| Método | Endpoint | Descrição |
|---|---|---|
| GET | `/health` | Verifica a saúde da API |
| PUT | `/api/v1/devices/<device_id>` | Valida os dados de identificação do dispositivo |
| GET | `/api/v1/pipeline/summary` | Consulta resumo e agregações do pipeline |

O endpoint PUT valida o campo `nome` e retorna os dados validados. Atualmente, não persiste o cadastro de dispositivos.

## 5. Contrato de evento IoT

Os eventos devem conter os seguintes campos:

| Campo | Tipo | Regra |
|---|---|---|
| `event_id` | String | Obrigatório e não vazio |
| `device_id` | String | Obrigatório e não vazio |
| `timestamp` | String | Data/hora em formato ISO 8601 |
| `temperatura_c` | Numérico | Intervalo de -50 a 100 °C |
| `umidade_pct` | Numérico | Intervalo de 0 a 100% |
| `schema_version` | String | Opcional; padrão `1.0` |

## 6. Processamento e confiabilidade

O pipeline implementa:

- Validação estrutural e semântica dos eventos.
- Persistência em SQLite.
- Idempotência baseada em `event_id`, chave primária da tabela de eventos.
- Confirmação manual de mensagens por ACK.
- Encaminhamento de falhas de persistência para retry.
- Encaminhamento de eventos inválidos e falhas com tentativas esgotadas para DLQ.
- Reconexão automática ao RabbitMQ com backoff exponencial e jitter.

A configuração local utiliza três tentativas máximas e intervalo de retry de 5 segundos.

## 7. Execução local

### Pré-requisitos

- Python 3.12
- Docker
- Docker Compose


### Configuração

Crie o arquivo `.env` na raiz do projeto com as variáveis:

    RABBITMQ_USER=iot_user
    RABBITMQ_PASSWORD=SUBSTITUA_POR_UMA_SENHA_FORTE

Não versione o arquivo `.env`.

### Inicialização

Execute:

    docker compose up -d --build

Verifique os serviços:

    docker compose ps

Verifique a API:

    curl -i http://localhost:8080/health

Consulte o pipeline:

    curl -i http://localhost:8080/api/v1/pipeline/summary

Consulte os logs do worker:

    docker compose logs -f worker

Para encerrar:

    docker compose down

Os volumes persistentes não são removidos pelo comando acima.

## 8. Testes

Para executar os testes automatizados no ambiente Python:

    python -m unittest discover -v

A versão principal do projeto apresentou 36 testes aprovados na validação local.

Também foram realizados testes de integração com RabbitMQ, incluindo processamento de eventos, idempotência, retry, DLQ e recuperação após indisponibilidade do broker.

## 9. Segurança

- Credenciais configuradas por variáveis de ambiente.
- Arquivo `.env` excluído do versionamento.
- Portas dos serviços publicadas somente em `127.0.0.1`.
- Container da aplicação executado com usuário não privilegiado.
- Persistência dos dados em volumes Docker.
- Validação de entradas recebidas pela API e pelo pipeline.
- API sem autenticação ou autorização; acesso restrito ao ambiente local por meio do binding em `127.0.0.1`.

## 10. Estado da entrega

A implementação e os testes foram executados no ambiente local com Docker Compose.

A publicação em registry externo, implantação em infraestrutura cloud e execução de pipeline remoto de CI/CD não fazem parte das validações locais registradas nesta versão.

O SQLite atende ao cenário demonstrativo local, mas não oferece, nesta arquitetura, alta disponibilidade ou escalabilidade distribuída. Uma implantação de produção exigiria reavaliação do mecanismo de persistência, segurança de acesso e observabilidade.

## 11. Documentação complementar

- `docs/ARCHITECTURE.md` — arquitetura e fluxo de processamento.
- `docs/VALIDATION.md` — testes e evidências de validação.
- `docs/SECURITY.md` — controles e observações de segurança.
