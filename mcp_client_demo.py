"""
Cliente MCP de demonstração (Official Python MCP SDK).

Conecta ao `mcp_server.py` via transporte `stdio`, realiza o handshake JSON-RPC 2.0,
descobre dinamicamente Tools, Resources e Prompts e executa chamadas reais.
"""

import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run_demo() -> None:
    server_script = str(Path(__file__).parent / "mcp_server.py")

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[server_script, "--transport", "stdio"],
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            # 1. Handshake oficial (initialize + notifications/initialized)
            init_result = await session.initialize()
            print(f"[1] Conectado ao MCP Server: {init_result.serverInfo.name}")

            # 2. Descoberta dinâmica de Tools (tools/list)
            tools_response = await session.list_tools()
            print(f"\n[2] Tools descobertas ({len(tools_response.tools)}):")
            for tool in tools_response.tools:
                print(f"    - {tool.name}: {tool.description.splitlines()[0]}")

            # 3. Chamada de Tool real (tools/call)
            print("\n[3] Executando tool `consultar_saude_servico(service_name='checkout-api')`...")
            health_result = await session.call_tool(
                "consultar_saude_servico",
                arguments={"service_name": "checkout-api"},
            )
            print("    Resposta:", health_result.content[0].text)

            # 4. Leitura de Resource (resources/read)
            print("\n[4] Lendo resource `runbook://servicos/checkout-api`...")
            runbook_result = await session.read_resource("runbook://servicos/checkout-api")
            print("    Conteúdo:\n" + runbook_result.contents[0].text)

            # 5. Listagem de incidentes P1
            print("[5] Executando tool `listar_incidentes_ativos(severity='P1')`...")
            inc_result = await session.call_tool(
                "listar_incidentes_ativos",
                arguments={"severity": "P1"},
            )
            parsed = json.loads(inc_result.content[0].text)
            print(f"    Total P1 abertos: {parsed['total']} -> {parsed['incidents'][0]['incident_id']}")


if __name__ == "__main__":
    asyncio.run(run_demo())
