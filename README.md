# MCP na Prática: Integrando APIs Internas Corporativas e GitHub (Parte I)

Repositório prático que acompanha o artigo **Model Context Protocol (MCP) na Prática — Parte I** publicado no LinkedIn por Reinaldo Inacio.

## O que você encontra aqui

- `internal_api.py`: Simulação de uma API REST corporativa (FastAPI) protegida por Bearer Token com endpoints de saúde de serviços, incidentes e runbooks.
- `mcp_server.py`: Servidor MCP construído com o SDK oficial em Python (`FastMCP`) expondo **Tools**, **Resources** e **Prompts**, com `ToolAnnotations` de segurança (`readOnlyHint=True`), auditoria em `stderr` e suporte a `stdio` e `streamable-http`.
- `mcp_client_demo.py`: Cliente Python usando o SDK oficial do MCP que executa o ciclo completo (`initialize` -> `tools/list` -> `tools/call` -> `resources/read`).
- `mcp_config_examples/vscode_mcp.json`: Exemplo pronto conectando **dois servidores MCP simultaneamente** — o **GitHub Remote MCP Server oficial** em modo `/readonly` + o nosso **MCP Server corporativo**.

## Como executar localmente

### 1. Prepare o ambiente virtual e instale as dependências

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Suba a API Interna Corporativa (Terminal 1)

```bash
python internal_api.py
```

A API ficará disponível em `http://127.0.0.1:8000` (Swagger em `http://127.0.0.1:8000/docs`).

### 3. Execute o Cliente MCP de Demonstração (Terminal 2)

O cliente inicia automaticamente `mcp_server.py` via transporte `stdio`, faz o handshake JSON-RPC 2.0 e consulta a API interna:

```bash
python mcp_client_demo.py
```

### 4. (Opcional) Suba em modo remoto (`Streamable HTTP`)

```bash
python mcp_server.py --transport streamable-http
```

### 5. (Opcional) Inspecione visualmente com o MCP Inspector oficial

```bash
npx @modelcontextprotocol/inspector python mcp_server.py --transport stdio
```

## Conectando ao VS Code, Claude Desktop ou Antigravity

Copie o arquivo `mcp_config_examples/vscode_mcp.json` para `.vscode/mcp.json` no seu projeto e experimente perguntar ao seu agente:

> *"Verifique a saúde da `checkout-api` na nossa API interna, liste os incidentes P1 abertos e cruze com os últimos Pull Requests no repositório do GitHub."*

## Boas práticas de segurança aplicadas neste exemplo

- **Zero segredos no código:** tokens são injetados via variáveis de ambiente ou prompt seguro (`inputs`).
- **Read-Only por padrão:** `ToolAnnotations(readOnlyHint=True, destructiveHint=False)` + `/readonly` no GitHub MCP Server.
- **Enums estritos (Allowlist):** o parâmetro `service_name` aceita apenas serviços explícitos (`Literal[...]`), evitando SSRF / Path Traversal.
- **Logs em `stderr`:** mantém o canal `stdout` 100% limpo para JSON-RPC 2.0.
