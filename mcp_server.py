"""
MCP Server Corporativo (FastMCP + Official Python MCP SDK).

Encapsula uma API interna corporativa com:
- Contratos tipados (Pydantic / type hints)
- Annotations explícitas de segurança (readOnlyHint=True, destructiveHint=False)
- Logs estruturados exclusivamente em stderr (obrigatório para transporte stdio)
- Suporte aos dois transportes oficiais: `stdio` (local) e `streamable-http` (remoto)
- As três primitivas centrais do MCP: Tools, Resources e Prompts.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from typing import Literal

import httpx
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

# REGRA DE OURO DO MCP (stdio): nunca use print() em stdout!
# stdout é reservado exclusivamente para mensagens JSON-RPC 2.0 do protocolo.
logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [mcp-corp-ops] %(message)s",
)
logger = logging.getLogger("mcp-corp-ops")

API_BASE_URL = os.getenv("INTERNAL_API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
API_TOKEN = os.getenv("INTERNAL_API_TOKEN", "corp-readonly-token-demo-2026")
HTTP_TIMEOUT_SECONDS = 5.0

mcp = FastMCP(
    name="corp-platform-ops-mcp",
    instructions=(
        "Servidor MCP oficial de leitura para telemetria, incidentes e runbooks "
        "da plataforma corporativa. Nunca invente métricas; sempre consulte as tools."
    ),
)


async def _call_internal_api(path: str, params: dict | None = None) -> dict:
    """Camada única de chamada HTTP à API interna com timeout, auth e auditoria."""
    url = f"{API_BASE_URL}{path}"
    headers = {
        "Authorization": f"Bearer {API_TOKEN}",
        "Accept": "application/json",
        "X-Source-System": "mcp-corp-ops-server",
    }
    logger.info("AUDIT api_call method=GET path=%s params=%s", path, params)

    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as client:
        response = await client.get(url, headers=headers, params=params)
        if response.status_code == 404:
            return {"error": "not_found", "detail": response.json().get("detail")}
        response.raise_for_status()
        return response.json()


# =============================================================================
# 1. TOOLS (Ações executáveis controladas pelo Modelo)
# =============================================================================

@mcp.tool(
    annotations=ToolAnnotations(
        title="Consultar Saúde de Serviço",
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    )
)
async def consultar_saude_servico(
    service_name: Literal["checkout-api", "auth-gateway", "inventory-worker"],
) -> dict:
    """
    Consulta métricas em tempo real de saúde (status, latência P95, taxa de erro,
    CPU e pods ativos) de um microsserviço corporativo na API interna.

    Use esta ferramenta sempre que o usuário perguntar sobre degradação,
    latência ou saúde atual de um serviço em produção.
    """
    return await _call_internal_api(f"/api/v1/services/{service_name}/health")


@mcp.tool(
    annotations=ToolAnnotations(
        title="Listar Incidentes Ativos",
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    )
)
async def listar_incidentes_ativos(
    severity: Literal["P1", "P2", "P3", "ALL"] = "ALL",
) -> dict:
    """
    Lista incidentes ativos na plataforma corporativa filtrados por severidade
    (P1, P2, P3 ou ALL). Retorna ID do incidente, serviço afetado e squad responsável.
    """
    return await _call_internal_api("/api/v1/incidents", params={"severity": severity})


# =============================================================================
# 2. RESOURCES (Dados/Contexto somente leitura controlados pela Aplicação)
# =============================================================================

@mcp.resource("runbook://servicos/{service_name}")
async def ler_runbook_servico(service_name: str) -> str:
    """Retorna o Runbook operacional oficial em Markdown de um serviço."""
    data = await _call_internal_api(f"/api/v1/runbooks/{service_name}")
    if "error" in data:
        return f"Runbook indisponível: {data['detail']}"
    return data["markdown"]


# =============================================================================
# 3. PROMPTS (Templates reutilizáveis controlados pelo Usuário)
# =============================================================================

@mcp.prompt()
def triagem_incidente_sre(service_name: str) -> str:
    """Gera um roteiro padronizado de triagem SRE para um serviço em produção."""
    return (
        f"Você é um engenheiro SRE sênior analisando o serviço '{service_name}'.\n"
        f"1. Chame a tool `consultar_saude_servico` para '{service_name}'.\n"
        f"2. Chame `listar_incidentes_ativos` com severity='ALL'.\n"
        f"3. Consulte o resource `runbook://servicos/{service_name}`.\n"
        f"4. Se o MCP Server do GitHub estiver conectado, verifique os PRs mais recentes do serviço.\n"
        f"5. Entregue um diagnóstico objetivo com: Causa Provável, Impacto no SLA e "
        f"Próximos Passos recomendados (sem executar ações destrutivas)."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Executa o MCP Server Corporativo.")
    parser.add_argument(
        "--transport",
        choices=["stdio", "streamable-http"],
        default=os.getenv("MCP_TRANSPORT", "stdio"),
        help="Transporte MCP: 'stdio' (local) ou 'streamable-http' (remoto).",
    )
    args = parser.parse_args()

    logger.info("Iniciando corp-platform-ops-mcp com transporte=%s", args.transport)
    mcp.run(transport=args.transport)


if __name__ == "__main__":
    main()
