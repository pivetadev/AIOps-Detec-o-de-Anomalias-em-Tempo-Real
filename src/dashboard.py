"""
Dashboard AIOps — Detecção de Anomalias em Tempo Real por Segmento.
UI/UX profissional, múltiplos gráficos, tabelas e painel de cibersegurança.
Preparado para execução em Docker e ambiente GCP.
"""
import dash
from dash import dcc, html, Input, Output
from dash import dash_table
import plotly.graph_objects as go
import pandas as pd

from config import (
    SEGMENTS,
    LIVE_INTERVAL_MS,
    WINDOW_SIZE,
    GCP_PROJECT_ID,
    is_gcp_configured,
)
from data_loader import generate_telemetry
from detector import apply_detector


# Constantes de design 

THEME = {
    "bg_dark": "#0d1117",
    "bg_card": "#161b22",
    "bg_elevated": "#21262d",
    "border": "#30363d",
    "text": "#e6edf3",
    "text_muted": "#8b949e",
    "primary": "#58a6ff",
    "success": "#3fb950",
    "warning": "#d29922",
    "danger": "#f85149",
    "grid": "#21262d",
    "font": "Inter, 'Segoe UI', system-ui, sans-serif",
    "radius": "12px",
    "shadow": "0 4px 24px rgba(0,0,0,0.35)",
    "shadow_sm": "0 2px 8px rgba(0,0,0,0.2)",
}

# Pré-carrega dados por segmento (simulação de buffer em tempo real)
DATA = {seg: generate_telemetry(seg, n_points=1200) for seg in SEGMENTS}
TOTAL_ROWS = min(len(DATA[s]) for s in SEGMENTS)
START_INDEX = 650


def _label(segment: str) -> str:
    return {
        "fraude": "Fraude",
        "infraestrutura": "Infraestrutura (GCE)",
        "aplicacao": "Aplicação",
    }.get(segment, segment)



# App Dash

app = dash.Dash(
    __name__,
    title="AIOps — Detecção de Anomalias",
    suppress_callback_exceptions=True,
)
app.layout = html.Div(
    className="app-container",
    style={
        "backgroundColor": THEME["bg_dark"],
        "color": THEME["text"],
        "fontFamily": THEME["font"],
        "minHeight": "100vh",
        "margin": 0,
        "padding": 0,
    },
    children=[
        # ----- Header -----
        html.Header(
            style={
                "background": "linear-gradient(135deg, #161b22 0%, #21262d 100%)",
                "borderBottom": f"1px solid {THEME['border']}",
                "boxShadow": THEME["shadow_sm"],
                "padding": "18px 28px",
                "display": "flex",
                "alignItems": "center",
                "justifyContent": "space-between",
                "flexWrap": "wrap",
                "gap": "16px",
            },
            children=[
                html.Div(
                    style={"display": "flex", "alignItems": "center", "gap": "12px"},
                    children=[
                        html.Span(
                            "◉",
                            style={"fontSize": "24px", "color": THEME["primary"]},
                        ),
                        html.H1(
                            "AIOps — Detecção de Anomalias",
                            style={
                                "margin": 0,
                                "fontSize": "1.35rem",
                                "fontWeight": 600,
                            },
                        ),
                    ],
                ),
                html.Div(
                    style={"display": "flex", "alignItems": "center", "gap": "24px", "flexWrap": "wrap"},
                    children=[
                        html.Label("Segmento:", style={"color": THEME["text"], "fontSize": "0.95rem", "fontWeight": 600}),
                        dcc.RadioItems(
                            id="segment-dropdown",
                            options=[{"label": "  " + _label(s), "value": s} for s in SEGMENTS],
                            value=SEGMENTS[0],
                            inline=True,
                            style={"color": THEME["text"], "fontSize": "0.95rem", "display": "flex", "gap": "20px"},
                            inputStyle={"marginRight": "6px", "accentColor": THEME["primary"]},
                            labelStyle={"cursor": "pointer"},
                        ),
                        html.Span(
                            "Tempo real",
                            style={
                                "fontSize": "0.75rem",
                                "color": THEME["success"],
                                "background": "rgba(63, 185, 80, 0.2)",
                                "padding": "4px 10px",
                                "borderRadius": "999px",
                                "fontWeight": 500,
                            },
                        ),
                    ],
                ),
            ],
        ),
        # ----- Conteúdo principal -----
        html.Main(
            style={"padding": "28px", "maxWidth": "1680px", "margin": "0 auto"},
            children=[
                # KPIs em tempo real
                html.Div(id="kpi-cards", style={"marginBottom": "28px"}),
                # Painel Fraude: Perda R$, Alertas, Segmentos atacados/estáveis (só quando segmento = fraude)
                html.Div(id="fraude-panel", style={"marginBottom": "28px"}),
                # Gráfico principal
                html.Div(
                    style={
                        "backgroundColor": THEME["bg_card"],
                        "border": f"1px solid {THEME['border']}",
                        "borderRadius": THEME["radius"],
                        "boxShadow": THEME["shadow_sm"],
                        "overflow": "hidden",
                        "marginBottom": "28px",
                    },
                    children=[
                        html.Div(
                            "Série temporal e anomalias",
                            style={
                                "padding": "12px 16px",
                                "borderBottom": f"1px solid {THEME['border']}",
                                "fontWeight": 600,
                                "fontSize": "0.95rem",
                            },
                        ),
                        dcc.Graph(
                            id="live-graph",
                            config={"displayModeBar": True, "responsive": True},
                            style={"height": "420px"},
                        ),
                    ],
                ),
                # Segundo gráfico (métricas adicionais por segmento)
                html.Div(
                    style={
                        "backgroundColor": THEME["bg_card"],
                        "border": f"1px solid {THEME['border']}",
                        "borderRadius": THEME["radius"],
                        "boxShadow": THEME["shadow_sm"],
                        "overflow": "hidden",
                        "marginBottom": "28px",
                    },
                    children=[
                        html.Div(
                            id="secondary-title",
                            style={
                                "padding": "12px 16px",
                                "borderBottom": f"1px solid {THEME['border']}",
                                "fontWeight": 600,
                                "fontSize": "0.95rem",
                            },
                        ),
                        dcc.Graph(
                            id="secondary-graph",
                            config={"displayModeBar": True, "responsive": True},
                            style={"height": "320px"},
                        ),
                    ],
                ),
                # ----- Painel: Tipos de anomalias para Cibersegurança -----
                html.Div(
                    style={
                        "backgroundColor": THEME["bg_card"],
                        "border": f"1px solid {THEME['border']}",
                        "borderRadius": THEME["radius"],
                        "boxShadow": THEME["shadow_sm"],
                        "overflow": "hidden",
                        "marginBottom": "28px",
                    },
                    children=[
                        html.Div(
                            " Tipos de anomalias detectáveis (Cibersegurança / SOC)",
                            style={
                                "padding": "12px 16px",
                                "borderBottom": f"1px solid {THEME['border']}",
                                "fontWeight": 600,
                                "fontSize": "0.95rem",
                                "color": THEME["primary"],
                            },
                        ),
                        html.Div(
                            style={"padding": "16px", "display": "grid", "gridTemplateColumns": "repeat(auto-fill, minmax(260px, 1fr))", "gap": "12px"},
                            children=[
                                html.Div([
                                    html.Strong("Fraude / Transações", style={"color": THEME["warning"]}),
                                    html.Ul(style={"margin": "6px 0 0 0", "paddingLeft": "20px", "color": THEME["text_muted"], "fontSize": "0.85rem"}, children=[
                                        html.Li("Transações em valor atípico"),
                                        html.Li("Múltiplas transações mesmo usuário (velocity)"),
                                        html.Li("Risco por país / horário atípico"),
                                        html.Li("Padrões de cartão roubado ou teste"),
                                    ]),
                                ]),
                                html.Div([
                                    html.Strong("Infraestrutura / Recursos", style={"color": THEME["success"]}),
                                    html.Ul(style={"margin": "6px 0 0 0", "paddingLeft": "20px", "color": THEME["text_muted"], "fontSize": "0.85rem"}, children=[
                                        html.Li("Spike de CPU/memória (mineração maliciosa, DDoS)"),
                                        html.Li("Degradação de latência (abuso de rede)"),
                                        html.Li("Padrões de uso fora do horário (lateral movement)"),
                                        html.Li("Exfiltração por alto volume de dados"),
                                    ]),
                                ]),
                                html.Div([
                                    html.Strong("Aplicação / Tráfego", style={"color": THEME["danger"]}),
                                    html.Ul(style={"margin": "6px 0 0 0", "paddingLeft": "20px", "color": THEME["text_muted"], "fontSize": "0.85rem"}, children=[
                                        html.Li("Pico de erros (ataque, exploit)"),
                                        html.Li("Queda de RPS (DDoS, bloqueio)"),
                                        html.Li("Latência anormal (scanning, brute force)"),
                                        html.Li("Padrões de requisições suspeitas (bot, scraping)"),
                                    ]),
                                ]),
                            ],
                        ),
                    ],
                ),
                # ----- Linha: Gráfico de barras + Heatmap/Scatter -----
                html.Div(
                    style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "24px", "marginBottom": "28px"},
                    children=[
                        html.Div(
                            style={
                                "backgroundColor": THEME["bg_card"],
                                "border": f"1px solid {THEME['border']}",
                                "borderRadius": THEME["radius"],
                                "boxShadow": THEME["shadow_sm"],
                                "overflow": "hidden",
                            },
                            children=[
                                html.Div([
                                    html.Div("Eventos por intervalo de tempo", style={"fontWeight": 600, "fontSize": "1rem"}),
                                    html.Div("Cada barra = um intervalo (ex.: 5 min). Verde = eventos normais, vermelho = anomalias. Acompanhe a evolução do volume ao longo do tempo.", style={"fontSize": "0.8rem", "color": THEME["text_muted"], "marginTop": "4px"}),
                                ], style={"padding": "14px 18px", "borderBottom": f"1px solid {THEME['border']}"}),
                                dcc.Graph(id="bar-graph", config={"displayModeBar": True, "responsive": True}, style={"height": "300px"}),
                            ],
                        ),
                        html.Div(
                            style={
                                "backgroundColor": THEME["bg_card"],
                                "border": f"1px solid {THEME['border']}",
                                "borderRadius": THEME["radius"],
                                "boxShadow": THEME["shadow_sm"],
                                "overflow": "hidden",
                            },
                            children=[
                                html.Div(id="third-chart-title", style={"padding": "14px 18px", "borderBottom": f"1px solid {THEME['border']}", "fontWeight": 600, "fontSize": "1rem"}),
                                dcc.Graph(id="third-graph", config={"displayModeBar": True, "responsive": True}, style={"height": "300px"}),
                            ],
                        ),
                    ],
                ),
                # ----- Tabela: Últimas anomalias detectadas -----
                html.Div(
                    style={
                        "backgroundColor": THEME["bg_card"],
                        "border": f"1px solid {THEME['border']}",
                        "borderRadius": THEME["radius"],
                        "boxShadow": THEME["shadow_sm"],
                        "overflow": "hidden",
                        "marginBottom": "28px",
                    },
                    children=[
                        html.Div(
                            "Tabela: últimas anomalias detectadas (identificação e triagem)",
                            style={
                                "padding": "12px 16px",
                                "borderBottom": f"1px solid {THEME['border']}",
                                "fontWeight": 600,
                                "fontSize": "0.95rem",
                            },
                        ),
                        html.Div(id="anomaly-table-container", style={"padding": "12px"}),
                    ],
                ),
            ],
        ),
        # ----- Footer (GCP-ready) -----
        html.Footer(
            style={
                "borderTop": f"1px solid {THEME['border']}",
                "padding": "16px 24px",
                "color": THEME["text_muted"],
                "fontSize": "0.8rem",
                "textAlign": "center",
            },
            children=[
                html.Div(
                    [
                        "Fonte: dados simulados para demonstração. ",
                        "Motor: Isolation Forest (scikit-learn). ",
                        html.Span(
                            id="gcp-footer-msg",
                            children="Ambiente preparado para GCP." if not is_gcp_configured() else f"GCP Project: {GCP_PROJECT_ID or 'credenciado'}",
                        ),
                    ]
                ),
            ],
        ),
        dcc.Interval(
            id="interval",
            interval=LIVE_INTERVAL_MS,
            n_intervals=0,
        ),
    ],
)


def _build_kpis(segment: str, df: pd.DataFrame, analyzed: pd.DataFrame) -> list:
    n_total = len(analyzed)
    n_anom = int(analyzed["anomaly"].sum())
    pct_anom = (100 * n_anom / n_total) if n_total else 0

    if segment == "fraude":
        last = analyzed.iloc[-1]
        perda = analyzed.loc[analyzed["anomaly"], "amount_brl"].sum()
        cards = [
            ("Transações (janela)", f"{n_total}", THEME["text"]),
            ("Anomalias", f"{n_anom}", THEME["danger"] if n_anom else THEME["text_muted"]),
            ("% anomalia", f"{pct_anom:.1f}%", THEME["warning"] if pct_anom > 5 else THEME["success"]),
            ("Último risco", f"{last['risk_score']:.0f}", THEME["danger"] if last["risk_score"] > 70 else THEME["success"]),
            ("Valor médio (R$)", f"{analyzed['amount_brl'].mean():,.0f}", THEME["primary"]),
        ]
    elif segment == "infraestrutura":
        last = analyzed.iloc[-1]
        n_anom = int(analyzed["anomaly"].sum())
        cards = [
            ("Pontos (janela)", f"{n_total}", THEME["text"]),
            ("Anomalias", f"{int(n_anom)}", THEME["danger"] if n_anom else THEME["text_muted"]),
            ("CPU (%)", f"{last['cpu_pct']:.1f}", THEME["danger"] if last["cpu_pct"] > 85 else THEME["success"]),
            ("Memória (%)", f"{last['mem_pct']:.1f}", THEME["text"]),
            ("Latência (ms)", f"{last['latency_ms']:.0f}", THEME["warning"] if last["latency_ms"] > 150 else THEME["text"]),
        ]
    else:  # aplicacao
        last = analyzed.iloc[-1]
        n_anom = int(analyzed["anomaly"].sum())
        cards = [
            ("Pontos (janela)", f"{n_total}", THEME["text"]),
            ("Anomalias", f"{int(n_anom)}", THEME["danger"] if n_anom else THEME["text_muted"]),
            ("RPS", f"{last['rps']:.0f}", THEME["primary"]),
            ("Erro (%)", f"{last['error_rate_pct']:.1f}", THEME["danger"] if last["error_rate_pct"] > 10 else THEME["success"]),
            ("P99 (ms)", f"{last['latency_p99_ms']:.0f}", THEME["warning"] if last["latency_p99_ms"] > 200 else THEME["text"]),
        ]

    return [
        html.Div(
            style={
                "backgroundColor": THEME["bg_card"],
                "border": f"1px solid {THEME['border']}",
                "borderRadius": THEME["radius"],
                "boxShadow": THEME["shadow_sm"],
                "padding": "16px",
                "flex": "1",
                "minWidth": "140px",
            },
            children=[
                html.Div(title, style={"fontSize": "0.8rem", "color": THEME["text_muted"], "marginBottom": "4px"}),
                html.Div(value, style={"fontSize": "1.25rem", "fontWeight": 600, "color": color}),
            ],
        )
        for title, value, color in cards
    ]


@app.callback(
    [
        Output("kpi-cards", "children"),
        Output("live-graph", "figure"),
        Output("secondary-title", "children"),
        Output("secondary-graph", "figure"),
        Output("bar-graph", "figure"),
        Output("third-chart-title", "children"),
        Output("third-graph", "figure"),
        Output("anomaly-table-container", "children"),
        Output("fraude-panel", "children"),
    ],
    [Input("interval", "n_intervals"), Input("segment-dropdown", "value")],
)
def update_live(n: int, segment: str):
    if segment not in SEGMENTS:
        segment = SEGMENTS[0]
    current_index = min(START_INDEX + (n * 3), TOTAL_ROWS)
    df_full = DATA[segment]
    df_window = df_full.iloc[:current_index].tail(WINDOW_SIZE).copy()
    analyzed = apply_detector(segment, df_window)

    kpis = html.Div(
        style={"display": "flex", "flexWrap": "wrap", "gap": "16px"},
        children=_build_kpis(segment, df_window, analyzed),
    )

    # Gráfico principal + secundário (lógica existente)
    fig_main = go.Figure()
    fig_secondary = go.Figure()
    x = analyzed["timestamp"]
    anomalies = analyzed[analyzed["anomaly"]]

    if segment == "fraude":
        fig_main.add_trace(go.Scatter(x=x, y=analyzed["risk_score"], mode="lines", name="Risk Score", line=dict(color=THEME["primary"], width=2)))
        fig_main.add_trace(go.Scatter(x=anomalies["timestamp"], y=anomalies["risk_score"], mode="markers", name="Anomalia", marker=dict(color=THEME["danger"], size=10, symbol="circle", line=dict(width=1, color="white"))))
        fig_main.update_layout(yaxis_title="Risk Score", yaxis=dict(range=[0, 105], gridcolor=THEME["grid"]))
        fig_secondary.add_trace(go.Scatter(x=x, y=analyzed["amount_brl"], mode="lines", name="Valor (R$)", line=dict(color=THEME["primary"], width=2)))
        fig_secondary.update_layout(yaxis_title="Valor (R$)")

    elif segment == "infraestrutura":
        fig_main.add_trace(go.Scatter(x=x, y=analyzed["cpu_pct"], mode="lines", name="CPU (%)", line=dict(color=THEME["primary"], width=2)))
        fig_main.add_trace(go.Scatter(x=anomalies["timestamp"], y=anomalies["cpu_pct"], mode="markers", name="Anomalia", marker=dict(color=THEME["danger"], size=10, symbol="circle", line=dict(width=1, color="white"))))
        fig_main.add_hline(y=85, line_dash="dash", line_color=THEME["warning"], annotation_text="Alerta > 85%")
        fig_main.update_layout(yaxis_title="CPU (%)", yaxis=dict(range=[0, 105], gridcolor=THEME["grid"]))
        fig_secondary.add_trace(go.Scatter(x=x, y=analyzed["mem_pct"], mode="lines", name="Memória (%)", line=dict(color=THEME["success"], width=2)))
        fig_secondary.add_trace(go.Scatter(x=x, y=analyzed["latency_ms"], mode="lines", name="Latência (ms)", line=dict(color=THEME["warning"], width=2)))
        fig_secondary.update_layout(yaxis_title="Métricas", legend=dict(orientation="h"))

    else:
        fig_main.add_trace(go.Scatter(x=x, y=analyzed["error_rate_pct"], mode="lines", name="Taxa de Erro (%)", line=dict(color=THEME["danger"], width=2)))
        fig_main.add_trace(go.Scatter(x=anomalies["timestamp"], y=anomalies["error_rate_pct"], mode="markers", name="Anomalia", marker=dict(color=THEME["danger"], size=10, symbol="circle", line=dict(width=1, color="white"))))
        fig_main.add_hline(y=10, line_dash="dash", line_color=THEME["warning"], annotation_text="Alerta > 10%")
        fig_main.update_layout(yaxis_title="Taxa de Erro (%)", yaxis=dict(gridcolor=THEME["grid"]))
        fig_secondary.add_trace(go.Scatter(x=x, y=analyzed["rps"], mode="lines", name="RPS", line=dict(color=THEME["primary"], width=2)))
        fig_secondary.add_trace(go.Scatter(x=x, y=analyzed["latency_p99_ms"], mode="lines", name="P99 (ms)", line=dict(color=THEME["warning"], width=2)))
        fig_secondary.update_layout(yaxis_title="RPS / Latência", legend=dict(orientation="h"))

    for fig in (fig_main, fig_secondary):
        _apply_fig_layout(fig)
        fig.layout.xaxis.title = "Timeline"

    secondary_title = {"fraude": "Valor das transações (R$) — janela atual", "infraestrutura": "Memória e latência — janela atual", "aplicacao": "RPS e latência P99 — janela atual"}.get(segment, "Métricas secundárias")

    # Gráfico de barras: contagem de anomalias por intervalo — últimos intervalos para acompanhamento claro
    analyzed["_bucket"] = pd.to_datetime(analyzed["timestamp"]).dt.floor("5min")
    bar_df = analyzed.groupby("_bucket").agg(anomalias=("anomaly", "sum"), total=("anomaly", "count")).reset_index()
    bar_df["normal"] = bar_df["total"] - bar_df["anomalias"]
    bar_df = bar_df.tail(14)  # últimos 14 intervalos = acompanhamento mais legível
    fig_bar = go.Figure()
    if len(bar_df) > 0:
        fig_bar.add_trace(go.Bar(x=bar_df["_bucket"], y=bar_df["normal"], name="Normal", marker_color=THEME["success"], opacity=0.85))
        fig_bar.add_trace(go.Bar(x=bar_df["_bucket"], y=bar_df["anomalias"], name="Anomalias", marker_color=THEME["danger"], opacity=0.95))
    fig_bar.update_layout(
        barmode="stack",
        yaxis_title="Quantidade de eventos",
        xaxis_title="Horário (intervalos de 5 min)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        xaxis_tickformat="%H:%M",
    )
    _apply_fig_layout(fig_bar)

    # Terceiro gráfico: por segmento — scatter (fraude), heatmap (infra), box (app)
    fig_third = go.Figure()
    third_title = html.Span("Distribuição / visão multivariada")
    if segment == "fraude":
        third_title = html.Span("Risco vs valor (R$) — pontos vermelhos = anomalia")
        norm = analyzed[~analyzed["anomaly"]]
        anom = analyzed[analyzed["anomaly"]]
        fig_third.add_trace(go.Scatter(x=norm["amount_brl"], y=norm["risk_score"], mode="markers", name="Normal", marker=dict(color=THEME["primary"], size=6, opacity=0.6)))
        fig_third.add_trace(go.Scatter(x=anom["amount_brl"], y=anom["risk_score"], mode="markers", name="Anomalia", marker=dict(color=THEME["danger"], size=10, symbol="x", line=dict(width=2))))
        fig_third.update_layout(xaxis_title="Valor (R$)", yaxis_title="Risk Score")
    elif segment == "infraestrutura":
        # Heatmap com eixos em faixas reais de CPU% e Memória% — cor = latência média (ms). Vermelho = pior.
        third_title = html.Div([
            html.Div("CPU (%) × Memória (%) — intensidade = latência média (ms)", style={"fontWeight": 600}),
            html.Div("Cada célula = uma combinação de uso de CPU e Memória. Cor mais quente (vermelho) = latência maior naquele estado.", style={"fontSize": "0.8rem", "color": THEME["text_muted"], "marginTop": "4px"}),
        ])
        try:
            bins_cpu = [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
            bins_mem = [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
            df_heat = analyzed.copy()
            df_heat["cpu_bin"] = pd.cut(df_heat["cpu_pct"], bins=bins_cpu, labels=False, include_lowest=True)
            df_heat["mem_bin"] = pd.cut(df_heat["mem_pct"], bins=bins_mem, labels=False, include_lowest=True)
            heat = df_heat.groupby(["cpu_bin", "mem_bin"])["latency_ms"].mean().unstack(fill_value=0)
            y_labels = [f"{bins_cpu[i]}-{bins_cpu[i+1]}%" for i in range(len(bins_cpu) - 1)]
            x_labels = [f"{bins_mem[j]}-{bins_mem[j+1]}%" for j in range(len(bins_mem) - 1)]
            z_max = float(heat.values.max()) if heat.size else 1
            fig_third = go.Figure(data=go.Heatmap(
                z=heat.values,
                x=x_labels[: heat.shape[1]],
                y=y_labels[: heat.shape[0]],
                colorscale="RdYlGn_r",
                zmin=0,
                zmax=max(z_max, 1),
                colorbar=dict(title=dict(text="Latência (ms)", side="right"), thickness=18, len=0.7),
                hovertemplate="CPU %: %{y}<br>Mem %: %{x}<br>Latência média: %{z:.0f} ms<extra></extra>",
            ))
            fig_third.update_layout(xaxis_title="Memória (%)", yaxis_title="CPU (%)")
        except Exception:
            fig_third.add_annotation(text="Dados insuficientes para heatmap", x=0.5, y=0.5, showarrow=False, font=dict(size=14))
    else:
        third_title = html.Span("Distribuição da taxa de erro e RPS (box)")
        fig_third.add_trace(go.Box(y=analyzed["error_rate_pct"], name="Taxa de Erro (%)", marker_color=THEME["danger"]))
        fig_third.add_trace(go.Box(y=analyzed["rps"], name="RPS", marker_color=THEME["primary"]))
        fig_third.update_layout(yaxis_title="Valor", boxmode="group")
    _apply_fig_layout(fig_third)

    # Tabela: últimas anomalias 
    table_df = analyzed[analyzed["anomaly"]].tail(15).copy()
    if segment == "fraude":
        cols_table = ["timestamp", "user_id", "country", "segmento", "canal", "amount_brl", "risk_score"]
        cols_table = [c for c in cols_table if c in analyzed.columns]
        table_df = table_df[cols_table].round({"amount_brl": 2, "risk_score": 0})
        table_df["timestamp"] = table_df["timestamp"].astype(str)
        columns = [{"name": c, "id": c} for c in table_df.columns]
    elif segment == "infraestrutura":
        table_df = table_df[["timestamp", "cpu_pct", "mem_pct", "latency_ms"]].round(2)
        table_df["timestamp"] = table_df["timestamp"].astype(str)
        columns = [{"name": c, "id": c} for c in table_df.columns]
    else:
        table_df = table_df[["timestamp", "rps", "error_rate_pct", "latency_p99_ms"]].round(2)
        table_df["timestamp"] = table_df["timestamp"].astype(str)
        columns = [{"name": c, "id": c} for c in table_df.columns]

    if table_df.empty:
        table_el = html.P("Nenhuma anomalia na janela atual.", style={"color": THEME["text_muted"], "padding": "12px"})
    else:
        table_el = dash_table.DataTable(
            data=table_df.to_dict("records"),
            columns=columns,
            page_size=10,
            style_table={"overflowX": "auto"},
            style_cell={"backgroundColor": THEME["bg_card"], "color": THEME["text"], "border": f"1px solid {THEME['border']}", "textAlign": "left"},
            style_header={"backgroundColor": THEME["bg_dark"], "fontWeight": 600, "color": THEME["primary"]},
            style_data_conditional=[{"if": {"row_index": "odd"}, "backgroundColor": "rgba(22,27,34,0.6)"}],
        )

    # Painel Fraude: ranking, gráficos, tabelas e legendas por segmento (só quando segmento = fraude)
    if segment == "fraude" and "segmento" in analyzed.columns and "canal" in analyzed.columns:
        anom_df = analyzed[analyzed["anomaly"]]
        perda_total = anom_df["amount_brl"].sum()
        n_alertas = len(anom_df)

        def _agg_segment(g, name_col):
            tot = len(g)
            anom = g["anomaly"].sum()
            perda = g.loc[g["anomaly"], "amount_brl"].sum()
            taxa = 100 * anom / tot if tot else 0
            status = "Atacado" if taxa > 15 else "Estável"
            return pd.Series({"total": tot, "anomalias": int(anom), "taxa_pct": round(taxa, 1), "perda_brl": perda, "status": status})

        por_pais = analyzed.groupby("country").apply(lambda g: _agg_segment(g, "country")).reset_index()
        por_pais = por_pais.sort_values("perda_brl", ascending=False).reset_index(drop=True)
        por_pais["rank"] = range(1, len(por_pais) + 1)

        por_seg = analyzed.groupby("segmento").apply(lambda g: _agg_segment(g, "segmento")).reset_index()
        por_seg = por_seg.sort_values("perda_brl", ascending=False).reset_index(drop=True)
        por_seg["rank"] = range(1, len(por_seg) + 1)

        por_canal = analyzed.groupby("canal").apply(lambda g: _agg_segment(g, "canal")).reset_index()
        por_canal = por_canal.sort_values("perda_brl", ascending=False).reset_index(drop=True)
        por_canal["rank"] = range(1, len(por_canal) + 1)

        n_atacados = sum(por_pais["status"] == "Atacado") + sum(por_seg["status"] == "Atacado") + sum(por_canal["status"] == "Atacado")
        n_estaveis = sum(por_pais["status"] == "Estável") + sum(por_seg["status"] == "Estável") + sum(por_canal["status"] == "Estável")

        def _mini_bar_fig(df, name_col, title, color_col="status"):
            df = df.head(8).copy()
            df = df.iloc[::-1]  # maior perda no topo do gráfico
            colors = [THEME["danger"] if s == "Atacado" else THEME["success"] for s in df["status"]]
            fig = go.Figure(go.Bar(y=df[name_col], x=df["perda_brl"], orientation="h", marker_color=colors, text=[f"R$ {v:,.0f}" for v in df["perda_brl"]], textposition="outside", textfont=dict(color=THEME["text"], size=11)))
            fig.update_layout(title=dict(text=title, font=dict(size=13)), xaxis_title="Perda (R$)", yaxis_title="", margin=dict(l=10, r=100, t=36, b=36), height=240, showlegend=False, plot_bgcolor=THEME["bg_card"], paper_bgcolor=THEME["bg_card"], font=dict(color=THEME["text"], size=11), xaxis=dict(gridcolor=THEME["grid"]), yaxis=dict(gridcolor=THEME["grid"]))
            return fig

        def _ranking_table(df, name_col):
            cols = [{"name": "#", "id": "rank"}, {"name": name_col.capitalize(), "id": name_col}, {"name": "Transações", "id": "total"}, {"name": "Anomalias", "id": "anomalias"}, {"name": "Taxa %", "id": "taxa_pct"}, {"name": "Perda (R$)", "id": "perda_brl"}, {"name": "Status", "id": "status"}]
            data = df[["rank", name_col, "total", "anomalias", "taxa_pct", "perda_brl", "status"]].copy()
            data["perda_brl"] = data["perda_brl"].apply(lambda x: f"{x:,.0f}")
            return dash_table.DataTable(columns=cols, data=data.to_dict("records"), page_size=5, style_table={"overflowX": "auto"}, style_cell={"backgroundColor": THEME["bg_card"], "color": THEME["text"], "border": f"1px solid {THEME['border']}", "fontSize": "12px"}, style_header={"backgroundColor": THEME["bg_dark"], "fontWeight": 600, "color": THEME["primary"]}, style_data_conditional=[{"if": {"filter_query": "{status} = 'Atacado'"}, "backgroundColor": "rgba(248,81,73,0.15)"}, {"if": {"filter_query": "{status} = 'Estável'"}, "backgroundColor": "rgba(63,185,80,0.12)"}])

        fig_pais = _mini_bar_fig(por_pais, "country", "Ranking por perda (R$) — País")
        fig_seg = _mini_bar_fig(por_seg, "segmento", "Ranking por perda (R$) — Produto")
        fig_canal = _mini_bar_fig(por_canal, "canal", "Ranking por perda (R$) — Canal")

        alertas_data = []
        for i, (_, row) in enumerate(anom_df.tail(10).iterrows(), 1):
            if row["risk_score"] > 85:
                tipo = "Risco muito alto"
            elif row["amount_brl"] > analyzed["amount_brl"].quantile(0.95):
                tipo = "Valor atípico"
            else:
                tipo = "Padrão suspeito"
            alertas_data.append({"#": i, "Horário": str(row["timestamp"])[:16], "Tipo": tipo, "Valor (R$)": f"{row['amount_brl']:,.0f}", "Risco": f"{row['risk_score']:.0f}", "País": row["country"], "Produto": row["segmento"], "Canal": row["canal"]})
        if not alertas_data:
            alertas_data = [{"#": "-", "Horário": "-", "Tipo": "Nenhum alerta na janela", "Valor (R$)": "-", "Risco": "-", "País": "-", "Produto": "-", "Canal": "-"}]
        alertas_cols = [{"name": c, "id": c} for c in ["#", "Horário", "Tipo", "Valor (R$)", "Risco", "País", "Produto", "Canal"]]

        fraude_panel = html.Div(
            style={"backgroundColor": THEME["bg_card"], "border": f"1px solid {THEME['border']}", "borderRadius": THEME["radius"], "boxShadow": THEME["shadow_sm"], "overflow": "hidden", "padding": "24px"},
            children=[
                html.Div(" Fraude — Perda, alertas e segmentos", style={"fontWeight": 700, "fontSize": "1.1rem", "marginBottom": "8px", "color": THEME["warning"]}),
                html.Div("Rankings, gráficos e tabelas por segmento para acompanhamento preciso (tech e negócio).", style={"fontSize": "0.85rem", "color": THEME["text_muted"], "marginBottom": "20px"}),
                # Cards resumo
                html.Div(
                    style={"display": "grid", "gridTemplateColumns": "repeat(4, 1fr)", "gap": "16px", "marginBottom": "24px"},
                    children=[
                        html.Div([html.Div("Perda total (R$)", style={"fontSize": "0.8rem", "color": THEME["text_muted"]}), html.Div(f"{perda_total:,.0f}", style={"fontSize": "1.4rem", "fontWeight": 700, "color": THEME["danger"]})], style={"padding": "16px", "backgroundColor": THEME["bg_dark"], "borderRadius": "8px", "border": f"1px solid {THEME['border']}"}),
                        html.Div([html.Div("Alertas (janela)", style={"fontSize": "0.8rem", "color": THEME["text_muted"]}), html.Div(f"{n_alertas}", style={"fontSize": "1.4rem", "fontWeight": 700, "color": THEME["warning"]})], style={"padding": "16px", "backgroundColor": THEME["bg_dark"], "borderRadius": "8px", "border": f"1px solid {THEME['border']}"}),
                        html.Div([html.Div("Segmentos atacados", style={"fontSize": "0.8rem", "color": THEME["text_muted"]}), html.Div(f"{n_atacados}", style={"fontSize": "1.4rem", "fontWeight": 700, "color": THEME["danger"]})], style={"padding": "16px", "backgroundColor": THEME["bg_dark"], "borderRadius": "8px", "border": f"1px solid {THEME['border']}"}),
                        html.Div([html.Div("Segmentos estáveis", style={"fontSize": "0.8rem", "color": THEME["text_muted"]}), html.Div(f"{n_estaveis}", style={"fontSize": "1.4rem", "fontWeight": 700, "color": THEME["success"]})], style={"padding": "16px", "backgroundColor": THEME["bg_dark"], "borderRadius": "8px", "border": f"1px solid {THEME['border']}"}),
                    ],
                ),
                # Legenda geral
                html.Div(
                    style={"padding": "12px 16px", "backgroundColor": THEME["bg_dark"], "borderRadius": "8px", "marginBottom": "20px", "fontSize": "0.85rem"},
                    children=[
                        html.Strong("Legenda: ", style={"color": THEME["primary"]}),
                        html.Span("Atacado = taxa de anomalia > 15% no segmento. ", style={"color": THEME["text_muted"]}),
                        html.Span("Estável = taxa ≤ 15%. ", style={"color": THEME["text_muted"]}),
                        html.Span("Perda = soma dos valores (R$) das transações anômalas. ", style={"color": THEME["text_muted"]}),
                        html.Span("Ranking ordenado por maior perda (R$).", style={"color": THEME["text_muted"]}),
                    ],
                ),
                # Segmento: País — tabela + gráfico
                html.Div([
                    html.Div(" Por país", style={"fontWeight": 700, "fontSize": "1rem", "marginBottom": "12px", "color": THEME["text"]}),
                    html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "20px", "alignItems": "start"},
                        children=[
                            html.Div([html.Div("Tabela ranking (transações, anomalias, taxa %, perda, status)", style={"fontSize": "0.8rem", "color": THEME["text_muted"], "marginBottom": "8px"}), _ranking_table(por_pais, "country")]),
                            html.Div([dcc.Graph(figure=fig_pais, config={"displayModeBar": False}, style={"height": "240px"}), html.Div("Verde = Estável | Vermelho = Atacado. Eixo X = Perda em R$.", style={"fontSize": "0.75rem", "color": THEME["text_muted"], "marginTop": "6px"})]),
                        ],
                    ),
                ], style={"marginBottom": "24px"}),
                # Segmento: Produto
                html.Div([
                    html.Div(" Por produto", style={"fontWeight": 700, "fontSize": "1rem", "marginBottom": "12px", "color": THEME["text"]}),
                    html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "20px", "alignItems": "start"},
                        children=[
                            html.Div([html.Div("Tabela ranking", style={"fontSize": "0.8rem", "color": THEME["text_muted"], "marginBottom": "8px"}), _ranking_table(por_seg, "segmento")]),
                            html.Div([dcc.Graph(figure=fig_seg, config={"displayModeBar": False}, style={"height": "240px"}), html.Div("Verde = Estável | Vermelho = Atacado. Eixo X = Perda em R$.", style={"fontSize": "0.75rem", "color": THEME["text_muted"], "marginTop": "6px"})]),
                        ],
                    ),
                ], style={"marginBottom": "24px"}),
                # Segmento: Canal
                html.Div([
                    html.Div(" Por canal", style={"fontWeight": 700, "fontSize": "1rem", "marginBottom": "12px", "color": THEME["text"]}),
                    html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "20px", "alignItems": "start"},
                        children=[
                            html.Div([html.Div("Tabela ranking", style={"fontSize": "0.8rem", "color": THEME["text_muted"], "marginBottom": "8px"}), _ranking_table(por_canal, "canal")]),
                            html.Div([dcc.Graph(figure=fig_canal, config={"displayModeBar": False}, style={"height": "240px"}), html.Div("Verde = Estável | Vermelho = Atacado. Eixo X = Perda em R$.", style={"fontSize": "0.75rem", "color": THEME["text_muted"], "marginTop": "6px"})]),
                        ],
                    ),
                ], style={"marginBottom": "24px"}),
                # Tabela de alertas
                html.Div([
                    html.Div(" Últimos alertas (tempo real)", style={"fontWeight": 700, "fontSize": "1rem", "marginBottom": "8px", "color": THEME["text"]}),
                    html.Div("Horário, tipo do alerta, valor, risco e segmento (país, produto, canal) para triagem.", style={"fontSize": "0.8rem", "color": THEME["text_muted"], "marginBottom": "10px"}),
                    dash_table.DataTable(columns=alertas_cols, data=alertas_data, page_size=5, style_table={"overflowX": "auto"}, style_cell={"backgroundColor": THEME["bg_card"], "color": THEME["text"], "border": f"1px solid {THEME['border']}", "fontSize": "12px"}, style_header={"backgroundColor": THEME["bg_dark"], "fontWeight": 600, "color": THEME["primary"]}, style_data_conditional=[{"if": {"row_index": "odd"}, "backgroundColor": "rgba(22,27,34,0.5)"}]),
                ]),
            ],
        )
    else:
        fraude_panel = html.Div()

    return kpis, fig_main, secondary_title, fig_secondary, fig_bar, third_title, fig_third, table_el, fraude_panel


def _apply_fig_layout(fig):
    fig.update_layout(
        template="plotly_dark",
        plot_bgcolor=THEME["bg_card"],
        paper_bgcolor=THEME["bg_card"],
        font=dict(color=THEME["text"], family=THEME["font"]),
        xaxis=dict(gridcolor=THEME["grid"]),
        margin=dict(l=50, r=30, t=30, b=40),
        hovermode="closest",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    if fig.layout.yaxis:
        fig.layout.yaxis.gridcolor = THEME["grid"]


if __name__ == "__main__":
    from config import HOST, PORT
    app.run_server(debug=False, host=HOST, port=PORT)
