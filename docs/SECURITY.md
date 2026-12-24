# Segurança da Solução EmpreendeIOT

## 1. Objetivo

Documentar os controles de segurança aplicados à API REST, ao broker RabbitMQ, ao worker e ao ambiente de execução local.

## 2. Gerenciamento de credenciais

- Credenciais do RabbitMQ são configuradas por variáveis de ambiente.
- O arquivo `.env` é excluído do versionamento Git.
- Não são utilizados valores padrão de autenticação guest/guest na aplicação.
- As credenciais não devem ser incluídas em logs ou documentos versionados.

## 3. Exposição de rede

As portas dos serviços são publicadas exclusivamente no endereço local `127.0.0.1`.

- API REST: porta 8080.
- RabbitMQ AMQP: porta 5672.
- RabbitMQ Management: porta 15672.

Essa configuração restringe o acesso às interfaces publicadas ao próprio ambiente de execução.

## 4. Segurança dos containers

- A aplicação utiliza usuário não privilegiado no container.
- Os serviços possuem configuração de reinicialização automática.
- O RabbitMQ utiliza healthcheck para controle de disponibilidade.
- Dados persistentes são armazenados em volumes Docker.

## 5. Validação de entradas

A API REST verifica o tipo de conteúdo e a estrutura do JSON recebido.

O pipeline IoT valida:

- Presença dos campos obrigatórios.
- Identificadores dos eventos e dispositivos.
- Formato ISO 8601 do timestamp.
- Tipo numérico das medições.
- Intervalos permitidos para temperatura e umidade.

## 6. Integridade e confiabilidade

- `event_id` é utilizado como chave primária para garantir idempotência.
- O consumidor utiliza confirmação manual por ACK.
- Mensagens inválidas são encaminhadas para DLQ pelo worker.
- Falhas de persistência possuem fluxo de retry e encaminhamento para DLQ após o limite de tentativas.
- O worker implementa reconexão automática ao RabbitMQ.

## 7. Limitações identificadas

- A comunicação local com RabbitMQ não possui TLS configurado.
- A fila principal declara o exchange `iot.dlx` e a routing key `iot.dead` para encaminhamento automático de mensagens rejeitadas com `requeue=False`.
- O encaminhamento automático foi validado em teste local com RabbitMQ.
- A API não implementa autenticação ou autorização para seus endpoints.
- O ambiente local não representa uma implantação de produção exposta à Internet.

## 8. Recomendações para evolução

Para uma futura implantação em ambiente de produção, devem ser avaliados controles adicionais de autenticação, autorização, comunicação criptografada, gestão de segredos, monitoramento e auditoria.
