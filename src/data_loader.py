"""
Geradores de dados fake por segmento para AIOps.
Cada segmento simula telemetria em tempo real com anomalias injetadas para demonstração.
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Literal

SegmentType = Literal["fraude", "infraestrutura", "aplicacao"]


def _base_timestamps(n_points: int, step_minutes: int = 1) -> list:
    end_time = datetime.utcnow()
    return [end_time - timedelta(minutes=step_minutes * i) for i in range(n_points, 0, -1)]



# FRAUDE 

def generate_fraude_telemetry(n_points: int = 1000) -> pd.DataFrame:
    """
    Simula eventos de transações com indicadores de risco (segmento Fraude).
    Inclui segmento (produto), canal e país para análise atacado vs estável.
    Anomalias: valor alto, muitas transações mesmo usuário, país de risco, horário atípico.
    """
    np.random.seed(42)
    ts = _base_timestamps(n_points, step_minutes=2)
    user_ids = np.random.randint(1000, 9999, size=n_points)
    countries = np.random.choice(["BR", "US", "MX", "AR", "CO", "PY", "NG", "GH"], size=n_points, p=[0.4, 0.2, 0.1, 0.1, 0.05, 0.05, 0.05, 0.05])
    segmento = np.random.choice(["cartão", "PIX", "boleto", "transferência"], size=n_points, p=[0.35, 0.35, 0.2, 0.1])
    canal = np.random.choice(["app", "web", "API"], size=n_points, p=[0.5, 0.35, 0.15])
    amount_brl = np.random.lognormal(mean=5.5, sigma=1.2, size=n_points)
    risk_score = np.random.beta(2, 8, size=n_points) * 100  # maioria baixo risco
    hour = np.array([t.hour + t.minute / 60 for t in ts])
    is_night = (hour >= 2) & (hour <= 5)  # horário atípico

    anomaly_start = n_points - 120
    amount_brl[anomaly_start:] *= np.random.uniform(1.5, 4.0, 120)
    risk_score[anomaly_start:] = np.minimum(100, risk_score[anomaly_start:] + np.random.uniform(20, 50, 120))
    user_ids[anomaly_start:anomaly_start + 40] = 7777
    countries[anomaly_start:anomaly_start + 30] = "NG"
    # Mais anomalias em PIX e API no período de ataque
    segmento[anomaly_start:anomaly_start + 50] = np.random.choice(["PIX", "cartão"], size=50, p=[0.7, 0.3])
    canal[anomaly_start:anomaly_start + 40] = "API"

    amount_brl = np.clip(amount_brl, 1, 500_000)
    risk_score = np.clip(risk_score, 0, 100)

    return pd.DataFrame({
        "timestamp": ts,
        "user_id": user_ids,
        "country": countries,
        "segmento": segmento,
        "canal": canal,
        "amount_brl": amount_brl,
        "risk_score": risk_score,
        "is_night": is_night,
    })



# INFRAESTRUTURA (GCE)

def generate_infra_telemetry(n_points: int = 1000) -> pd.DataFrame:
    """
    Telemetria simulada de instância GCE: CPU, memória, latência.
    Anomalia: spike de CPU/memória e degradação de latência (ex.: deploy com bug).
    """
    np.random.seed(42)
    ts = _base_timestamps(n_points)
    cpu_pct = np.random.normal(loc=35.0, scale=5.0, size=n_points)
    mem_pct = np.random.normal(loc=50.0, scale=2.0, size=n_points)
    latency_ms = np.random.normal(loc=45.0, scale=10.0, size=n_points)

    anomaly_start = n_points - 150
    cpu_pct[anomaly_start:] += np.linspace(0, 55, 150) + np.random.normal(0, 8, 150)
    mem_pct[anomaly_start:] += np.linspace(0, 30, 150)
    latency_ms[anomaly_start:] += np.linspace(0, 200, 150) + np.random.normal(0, 20, 150)

    cpu_pct = np.clip(cpu_pct, 0, 100)
    mem_pct = np.clip(mem_pct, 0, 100)
    latency_ms = np.clip(latency_ms, 0, 1000)

    return pd.DataFrame({
        "timestamp": ts,
        "cpu_pct": cpu_pct,
        "mem_pct": mem_pct,
        "latency_ms": latency_ms,
    })



# APLICAÇÃO

def generate_app_telemetry(n_points: int = 1000) -> pd.DataFrame:
    """
    Métricas de aplicação: RPS, taxa de erro, latência P99.
    Anomalia: pico de erros e latência (ex.: dependência falhando).
    """
    np.random.seed(42)
    ts = _base_timestamps(n_points)
    rps = np.random.poisson(lam=120, size=n_points) + np.random.normal(0, 5, n_points)
    error_rate_pct = np.random.beta(2, 98, size=n_points) * 100
    latency_p99_ms = np.random.normal(loc=80, scale=15, size=n_points)

    anomaly_start = n_points - 100
    rps[anomaly_start:] *= np.random.uniform(0.3, 0.7, 100)
    error_rate_pct[anomaly_start:] += np.linspace(0, 25, 100) + np.random.normal(0, 3, 100)
    latency_p99_ms[anomaly_start:] += np.linspace(0, 300, 100) + np.random.normal(0, 30, 100)

    rps = np.clip(rps, 0, 1000)
    error_rate_pct = np.clip(error_rate_pct, 0, 100)
    latency_p99_ms = np.clip(latency_p99_ms, 0, 2000)

    return pd.DataFrame({
        "timestamp": ts,
        "rps": rps,
        "error_rate_pct": error_rate_pct,
        "latency_p99_ms": latency_p99_ms,
    })


def generate_telemetry(segment: SegmentType, n_points: int = 1000) -> pd.DataFrame:
    """Despacha para o gerador do segmento."""
    if segment == "fraude":
        return generate_fraude_telemetry(n_points)
    if segment == "infraestrutura":
        return generate_infra_telemetry(n_points)
    if segment == "aplicacao":
        return generate_app_telemetry(n_points)
    raise ValueError(f"Segmento desconhecido: {segment}")


# Compatibilidade com código antigo
def generate_gce_telemetry(n_points: int = 1000) -> pd.DataFrame:
    return generate_infra_telemetry(n_points)
