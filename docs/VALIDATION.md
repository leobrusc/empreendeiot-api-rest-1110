# Validação e Evidências — EmpreendeIOT

## 1. Ambiente de validação

A validação foi realizada localmente utilizando:

- Python 3.12.
- Docker e Docker Compose.
- Flask e SQLite.
- RabbitMQ 4 com Management.
- Testes automatizados com unittest.

## 2. Testes automatizados

Comando utilizado:

    python -m unittest discover -v

Resultado observado após a correção da topologia:

- 36 testes executados.
- 0 falhas.
- 0 erros.
- Resultado: OK.

Os testes automatizados abrangem contratos de mensagens, validação, worker, broker em memória, retry e componentes do pipeline. Os testes de integração reais com RabbitMQ foram executados separadamente e estão descritos na seção 5.

## 3. Validação da API

### 3.1. Verificação de saúde

Endpoint:

    GET /health

Resultado observado:

- Código HTTP: 200.
- Status: ok.
- Identificação do aluno: 1110.
- Serviço: api-rest-aluno-1110.

### 3.2. Validação de entrada

Endpoint:

    PUT /api/v1/devices/sensor-1110

Foi enviada uma requisição com o campo `nome` vazio:

    {"nome":""}

Resultado observado:

- Código HTTP: 400 BAD REQUEST.
- Mensagem: campo obrigatório ausente ou inválido: nome.

O teste comprova a rejeição de entrada inválida pela API em execução no container.

### 3.3. Resumo e integração com o processamento Batch

Endpoint:

    GET /api/v1/pipeline/summary

Após executar `docker compose exec api python consumidor.py`, a API retornou:

- Código HTTP: 200.
- Status: success.
- Eventos persistidos: 5.
- Registros na DLQ SQLite: 1.
- Dispositivos monitorados: 1.
- Temperatura média: 28,42 °C.
- Temperatura máxima: 39,2 °C.
- Temperatura mínima: 24,5 °C.
- Umidade média: 53,0%.
- Alertas de temperatura: 1.

O resultado confirmou que o consumidor Batch e a API utilizaram o mesmo banco SQLite, disponibilizado pelo volume Docker compartilhado.

A métrica `eventos_dlq` representa os registros da tabela `dlq` no SQLite, não a quantidade de mensagens presentes na fila RabbitMQ.

## 4. Validação da infraestrutura

O ambiente Docker Compose foi iniciado com os serviços:

- API REST.
- RabbitMQ.
- IoT Worker.

Foi verificado o estado operacional dos três containers. O RabbitMQ apresentou estado healthy, e o worker estabeleceu conexão com o broker.

As portas da API e do RabbitMQ foram vinculadas ao endereço local 127.0.0.1. O worker não possui porta publicada no host.

## 5. Testes de integração com RabbitMQ

Foram realizados testes locais para verificar:

- Publicação e consumo de eventos.
- Persistência dos eventos no SQLite.
- Idempotência por `event_id`.
- Encaminhamento de mensagens inválidas para DLQ.
- Retry após falhas simuladas.
- Encaminhamento para DLQ após esgotamento das tentativas.

### 5.1. Validação do Dead Letter Exchange

A fila principal `iot.events` foi configurada com:

- `x-dead-letter-exchange`: `iot.dlx`.
- `x-dead-letter-routing-key`: `iot.dead`.

A fila `iot.dlq` está vinculada ao exchange `iot.dlx` pela routing key `iot.dead`.

Foi executado um teste real com RabbitMQ:

1. Publicação de uma mensagem de teste em `iot.events`.
2. Consumo manual da mensagem sem ACK automático.
3. Rejeição utilizando NACK com `requeue=False`.
4. Verificação do encaminhamento automático para `iot.dlq`.

Resultado observado:

- `iot.events`: 0 mensagens.
- `iot.retry`: 0 mensagens.
- `iot.dlq`: 3 mensagens.

As duas mensagens históricas da DLQ foram preservadas durante a migração da topologia.

## 6. Teste de recuperação de conectividade

Foi simulada a indisponibilidade do RabbitMQ.

O worker apresentou tentativas automáticas de reconexão com backoff exponencial e jitter.

Após o restabelecimento do broker, a conexão foi recuperada sem reinicialização manual do worker.

Um novo evento foi publicado, processado e localizado no banco SQLite compartilhado.

## 7. Limitações e escopo

As validações descritas foram realizadas no ambiente local.

Não foram consideradas evidências de publicação em registry externo, implantação em cloud ou execução remota do workflow GitHub Actions. O arquivo de workflow está versionado no repositório, mas sua execução remota depende do envio dos commits ao GitHub.

A topologia principal possui encaminhamento automático de mensagens rejeitadas sem requeue para a DLQ. O teste de encaminhamento automático foi validado com RabbitMQ em execução local.
