"""
Configuração central do projeto AIOps.
Ambiente preparado para GCP: variáveis lidas aqui quando disponíveis.
"""
import os
from typing import Optional

# --- GCP (preparado para quando for deploy em GCP) ---
GCP_PROJECT_ID: Optional[str] = os.environ.get("GCP_PROJECT_ID")
GOOGLE_APPLICATION_CREDENTIALS: Optional[str] = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
GCP_REGION: str = os.environ.get("GCP_REGION", "us-central1")

# --- App ---
DEBUG: bool = os.environ.get("DEBUG", "0").lower() in ("1", "true", "yes")
HOST: str = os.environ.get("HOST", "0.0.0.0")
PORT: int = int(os.environ.get("PORT", "8050"))

# --- Data / Demo ---
LIVE_INTERVAL_MS: int = int(os.environ.get("LIVE_INTERVAL_MS", "2000"))
WINDOW_SIZE: int = int(os.environ.get("WINDOW_SIZE", "300"))
CONTAMINATION: float = float(os.environ.get("CONTAMINATION", "0.05"))

# Segmentos disponíveis no dashboard
SEGMENTS = ["fraude", "infraestrutura", "aplicacao"]

def is_gcp_configured() -> bool:
    """Indica se credenciais GCP estão configuradas (para uso futuro)."""
    return bool(GCP_PROJECT_ID or GOOGLE_APPLICATION_CREDENTIALS)
