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

Resultado registrado na versão principal:

- 36 testes executados.
- 0 falhas.
- 0 erros.
- Resultado: OK.

Os testes abrangem contratos de mensagens, validação, worker, broker em memória, retry e integração do pipeline.

## 3. Validação da API

Endpoint:

    GET /health

Resultado observado:

- Código HTTP: 200.
- Status: ok.
- Identificação do aluno: 1110.
- Serviço: api-rest-aluno-1110.

Também foi implementado o endpoint de consulta:

    GET /api/v1/pipeline/summary

## 4. Validação da infraestrutura

O ambiente Docker Compose foi iniciado com os serviços:

- API REST.
- RabbitMQ.
- IoT Worker.

Foi verificado o estado operacional dos containers, incluindo healthcheck do RabbitMQ.

## 5. Testes de integração com RabbitMQ

Foram realizados testes locais para verificar:

- Publicação e consumo de eventos.
- Persistência dos eventos no SQLite.
- Idempotência por `event_id`.
- Encaminhamento de mensagens inválidas para DLQ.
- Retry após falhas simuladas.
- Encaminhamento para DLQ após esgotamento das tentativas.

## 6. Teste de recuperação de conectividade

Foi simulada a indisponibilidade do RabbitMQ.

O worker apresentou tentativas automáticas de reconexão com backoff exponencial e jitter.

Após o restabelecimento do broker, a conexão foi recuperada sem reinicialização manual do worker.

Um novo evento foi publicado, processado e localizado no banco SQLite compartilhado.

## 7. Limitações e escopo

As validações descritas foram realizadas no ambiente local.

Não foram consideradas evidências de publicação em registry externo, implantação em cloud ou execução remota do workflow GitHub Actions.

O encaminhamento de mensagens com JSON malformado para DLQ permanece como ponto de melhoria na configuração da topologia RabbitMQ.
