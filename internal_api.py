"""
API Interna Corporativa (Simulação Realista de Plataforma/SRE).

Representa uma API REST legada ou interna já existente na empresa,
protegida por Bearer Token, que o MCP Server vai encapsular com segurança.
"""

from datetime import datetime, timezone
from typing import Literal
from fastapi import Depends, FastAPI, Header, HTTPException, Query
import os

app = FastAPI(
    title="Corp Platform & SRE Internal API",
    version="1.4.0",
    description="API interna de telemetria, incidentes e runbooks corporativos.",
)

EXPECTED_TOKEN = os.getenv("INTERNAL_API_TOKEN", "corp-readonly-token-demo-2026")

# Base em memória simulando serviços em produção (mesmo domínio dos artigos anteriores)
SERVICES_DB = {
    "checkout-api": {
        "service": "checkout-api",
        "cluster": "aks-prod-brazil-south",
        "status": "degraded",
        "p95_latency_ms": 1420,
        "error_rate_pct": 4.8,
        "active_pods": 12,
        "cpu_utilization_pct": 87.5,
        "owner_squad": "squad-payments-core",
    },
    "auth-gateway": {
        "service": "auth-gateway",
        "cluster": "aks-prod-brazil-south",
        "status": "healthy",
        "p95_latency_ms": 68,
        "error_rate_pct": 0.04,
        "active_pods": 8,
        "cpu_utilization_pct": 31.2,
        "owner_squad": "squad-identity",
    },
    "inventory-worker": {
        "service": "inventory-worker",
        "cluster": "aks-prod-brazil-south",
        "status": "healthy",
        "p95_latency_ms": 215,
        "error_rate_pct": 0.12,
        "active_pods": 6,
        "cpu_utilization_pct": 44.0,
        "owner_squad": "squad-supply",
    },
}

INCIDENTS_DB = [
    {
        "incident_id": "INC-2026-0418",
        "service": "checkout-api",
        "severity": "P1",
        "status": "open",
        "title": "Aumento súbito de latência P95 e erros 504 após release v2.18.4",
        "opened_at": "2026-12-06T17:12:00Z",
        "assigned_group": "SRE-Platform-Tier2",
    },
    {
        "incident_id": "INC-2026-0415",
        "service": "inventory-worker",
        "severity": "P3",
        "status": "monitoring",
        "title": "Rebalanceamento de consumidores Kafka acima de 45s",
        "opened_at": "2026-12-06T14:40:00Z",
        "assigned_group": "Data-Streaming-Ops",
    },
]

RUNBOOKS_DB = {
    "checkout-api": """# Runbook: checkout-api (AKS Produção)

## Sintoma: Latência P95 > 1000ms ou Taxa de Erro > 2%
1. Verificar saturação do pool de conexões PostgreSQL (`pg_stat_activity`).
2. Checar o último deployment no GitHub (PRs recentes alterando queries ou timeouts).
3. Validar escalonamento do KEDA / HPA no namespace `payments-prod`.
4. **Regra de Ouro:** Nunca executar rollback automático sem aprovação explícita (Human-in-the-Loop) do engenheiro de plantão.
""",
    "auth-gateway": """# Runbook: auth-gateway (Identidade & OAuth)

## Sintoma: Erros 401/403 inesperados
1. Validar rotação de chaves JWKS no Entra ID.
2. Verificar sincronia NTP e clock skew nos nós do cluster.
""",
}


def verify_bearer_token(authorization: str | None = Header(default=None)) -> str:
    """Valida token Bearer enviado pelo cliente (neste caso, o MCP Server)."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Token Bearer ausente ou malformado.")
    token = authorization.removeprefix("Bearer ").strip()
    if token != EXPECTED_TOKEN:
        raise HTTPException(status_code=403, detail="Token inválido ou sem permissão.")
    return token


@app.get("/api/v1/services/{service_name}/health")
def get_service_health(service_name: str, _token: str = Depends(verify_bearer_token)):
    data = SERVICES_DB.get(service_name)
    if not data:
        raise HTTPException(
            status_code=404,
            detail=f"Serviço '{service_name}' não encontrado no catálogo interno.",
        )
    return {
        **data,
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/v1/incidents")
def list_incidents(
    severity: Literal["P1", "P2", "P3", "ALL"] = Query(default="ALL"),
    _token: str = Depends(verify_bearer_token),
):
    items = (
        INCIDENTS_DB
        if severity == "ALL"
        else [inc for inc in INCIDENTS_DB if inc["severity"] == severity]
    )
    return {"total": len(items), "incidents": items}


@app.get("/api/v1/runbooks/{service_name}")
def get_runbook(service_name: str, _token: str = Depends(verify_bearer_token)):
    content = RUNBOOKS_DB.get(service_name)
    if not content:
        raise HTTPException(status_code=404, detail=f"Runbook não encontrado para '{service_name}'.")
    return {"service": service_name, "markdown": content}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
