"""
Motor de detecção de anomalias por segmento (AIOps).
Isolation Forest para métricas numéricas; regras auxiliares para fraude.
"""
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from typing import List, Optional

from config import CONTAMINATION


def _ensure_min_samples(df: pd.DataFrame, min_samples: int = 10) -> pd.DataFrame:
    if len(df) < min_samples:
        out = df.copy()
        out["anomaly"] = False
        return out
    return None


def apply_isolation_forest(
    df: pd.DataFrame,
    feature_columns: List[str],
    contamination: float = CONTAMINATION,
    random_state: int = 42,
) -> pd.DataFrame:
    """
    Aplica Isolation Forest nas colunas numéricas indicadas.
    Retorna o DataFrame com coluna adicional 'anomaly' (True = anomalia).
    """
    early = _ensure_min_samples(df)
    if early is not None:
        return early

    X = df[feature_columns].copy().astype(float)
    X = X.replace([np.inf, -np.inf], np.nan).fillna(X.median())
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    model = IsolationForest(
        n_estimators=100,
        contamination=contamination,
        random_state=random_state,
    )
    pred = model.fit_predict(X_scaled)
    out = df.copy()
    out["anomaly"] = pred == -1
    return out


# --- Segmento: Infraestrutura (GCE) ---
INFRA_FEATURES = ["cpu_pct", "mem_pct", "latency_ms"]


def detect_infra(df: pd.DataFrame, contamination: Optional[float] = None) -> pd.DataFrame:
    return apply_isolation_forest(
        df,
        INFRA_FEATURES,
        contamination=contamination or CONTAMINATION,
    )


# --- Segmento: Aplicação ---
APP_FEATURES = ["rps", "error_rate_pct", "latency_p99_ms"]


def detect_app(df: pd.DataFrame, contamination: Optional[float] = None) -> pd.DataFrame:
    return apply_isolation_forest(
        df,
        APP_FEATURES,
        contamination=contamination or CONTAMINATION,
    )


# --- Segmento: Fraude (Isolation Forest em métricas numéricas + regra de risco) ---
FRAUDE_FEATURES = ["amount_brl", "risk_score"]


def detect_fraude(df: pd.DataFrame, contamination: Optional[float] = None) -> pd.DataFrame:
    df_out = apply_isolation_forest(
        df,
        FRAUDE_FEATURES,
        contamination=contamination or CONTAMINATION,
    )
    # Regra de negócio: risco alto = anomalia mesmo se o modelo não marcar
    high_risk = df_out["risk_score"] > 75
    df_out.loc[high_risk, "anomaly"] = True
    return df_out


def apply_detector(segment: str, df: pd.DataFrame, contamination: Optional[float] = None) -> pd.DataFrame:
    """Despacha para o detector do segmento."""
    if segment == "fraude":
        return detect_fraude(df, contamination)
    if segment == "infraestrutura":
        return detect_infra(df, contamination)
    if segment == "aplicacao":
        return detect_app(df, contamination)
    raise ValueError(f"Segmento desconhecido: {segment}")
