# Arquitetura da Solução EmpreendeIOT

## 1. Visão geral

A solução implementa uma arquitetura baseada em API REST, mensageria assíncrona e processamento de eventos IoT.

Os componentes principais são:

- API REST desenvolvida em Flask.
- RabbitMQ como broker de mensagens.
- IoT Worker responsável pelo consumo e processamento.
- SQLite para persistência dos eventos e registros de DLQ.
- Docker Compose para execução dos serviços em ambiente local.

## 2. Componentes e responsabilidades

### API REST

Disponibiliza endpoints para verificação de saúde, validação de dados de dispositivos e consulta de indicadores do pipeline.

### RabbitMQ

Gerencia as filas de eventos, retry e mensagens encaminhadas para DLQ.

### IoT Worker

Valida os eventos, persiste as medições, confirma mensagens e trata falhas.

### SQLite

Armazena eventos processados e registros de mensagens encaminhadas para DLQ.

## 3. Fluxo de processamento

1. O produtor publica um evento na fila `iot.events`.
2. O worker consome a mensagem sem confirmação automática.
3. O evento passa pela validação estrutural e semântica.
4. Eventos válidos são persistidos no SQLite.
5. O worker envia ACK após o processamento.
6. Eventos duplicados não são inseridos novamente, devido à chave primária `event_id`.

## 4. Tratamento de falhas

A solução utiliza a fila `iot.retry`, configurada com TTL de 5000 ms e dead-letter routing para retorno à fila principal.

Falhas de persistência são encaminhadas para retry enquanto o limite de tentativas não for atingido.

Após o limite configurado, o evento é publicado na fila `iot.dlq`.

Eventos inválidos também são encaminhados para DLQ pelo worker.

## 5. Recuperação de conectividade

O worker implementa reconexão automática ao RabbitMQ utilizando backoff exponencial com jitter.

O intervalo começa em 2 segundos, possui limite de 30 segundos e inclui variação aleatória entre 80% e 120%.

O encerramento controlado utiliza os sinais SIGTERM e SIGINT.

## 6. Persistência e idempotência

A tabela `eventos` utiliza `event_id` como chave primária.

A operação `INSERT OR IGNORE` evita que o mesmo evento seja persistido mais de uma vez.

A tabela `dlq` registra o identificador do evento, o payload original e o motivo da rejeição ou falha.

## 7. Infraestrutura local

O Docker Compose executa três serviços:

- `api`: API REST na porta local 8080.
- `rabbitmq`: broker nas portas locais 5672 e 15672.
- `worker`: consumidor de mensagens sem porta publicada.

Os dados do RabbitMQ e SQLite são mantidos em volumes Docker persistentes.

## 8. Limitação identificada

A fila principal `iot.events` não declara um dead-letter exchange próprio.

Consequentemente, mensagens com JSON inválido rejeitadas com `requeue=False` não possuem encaminhamento para DLQ garantido pela topologia atual.

Essa configuração deve ser revisada para assegurar tratamento consistente de mensagens malformadas.
