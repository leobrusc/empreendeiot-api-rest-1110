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

## 8. Dead Letter Exchange e tratamento de mensagens rejeitadas

A topologia RabbitMQ utiliza o exchange durável `iot.dlx`, do tipo direct.

A fila principal `iot.events` declara:

- `x-dead-letter-exchange`: `iot.dlx`.
- `x-dead-letter-routing-key`: `iot.dead`.

A fila `iot.dlq` está vinculada ao exchange pela routing key `iot.dead`. Assim, mensagens rejeitadas com `requeue=False` são encaminhadas automaticamente para a DLQ.

A fila `iot.retry` utiliza TTL de 5000 ms e dead-letter routing para retorno à fila principal.

A configuração foi validada com RabbitMQ em execução local: uma mensagem publicada em `iot.events` foi consumida e rejeitada com `requeue=False`, sendo encaminhada automaticamente à DLQ.

## 9. Escopo e limitações

A implantação validada utiliza Docker Compose em ambiente local. Não há evidência de publicação em registry externo ou implantação em nuvem.

O SQLite atende ao cenário de demonstração e validação local, mas não oferece, por si só, as características de escalabilidade e alta disponibilidade de um banco gerenciado para produção.

A API não implementa autenticação ou autorização. Sua exposição atual está restrita ao endereço local do host.

## 10. Estratégia de processamento: Batch e Streaming

A solução demonstra dois modelos complementares de processamento:

### Batch

O módulo `simulador_iot.py` gera um conjunto de eventos e o módulo `consumidor.py` processa os registros em lote localmente. Esse fluxo permite validar contratos, dados inválidos, duplicidade e persistência sem depender do broker.

### Streaming

O RabbitMQ recebe eventos de forma assíncrona e o `worker_main.py` realiza o consumo contínuo. O processamento utiliza confirmação manual (ACK), idempotência, retry, DLX e recuperação de conectividade.

Os dois fluxos são independentes na implementação atual. O processamento Batch não publica automaticamente os eventos no RabbitMQ.

## 11. Justificativas das escolhas arquiteturais

- **Modelo de serviço:** a solução foi empacotada em containers Docker, com execução orquestrada localmente pelo Docker Compose. Esse modelo simplifica a reprodução do ambiente e separa API, broker e worker.
- **Deploy:** a estratégia validada utiliza containers locais. Uma implantação futura poderá utilizar serviços gerenciados de containers ou máquinas virtuais, conforme os requisitos de disponibilidade, operação e custo.
- **Mensageria:** RabbitMQ foi escolhido para desacoplar produtores e consumidores, permitir processamento assíncrono e implementar mecanismos de retry e DLQ.
- **Persistência:** SQLite foi adotado pela simplicidade operacional e adequação à demonstração local. O compartilhamento por volume Docker permite que API e worker consultem os mesmos dados. Para produção distribuída, deve ser avaliado um banco gerenciado com suporte a concorrência, backup e alta disponibilidade.
- **Processamento:** Batch atende à execução controlada de conjuntos de eventos; Streaming atende ao consumo assíncrono e contínuo, com tratamento de falhas.

## 12. Custos e dimensionamento

Não foi realizada implantação em provedor cloud nem contratação de serviços gerenciados. Portanto, não há custo cloud efetivamente medido nesta versão.

O custo de uma implantação futura dependerá do provedor, região, quantidade de eventos, retenção, recursos computacionais, armazenamento, tráfego de rede e nível de disponibilidade contratado.

Uma estimativa financeira confiável exige a definição desses parâmetros. A arquitetura local permite validar o comportamento funcional antes de assumir custos de infraestrutura.
