import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio

ORANGE, MINT, CREAM, AMBER, RED = "#FF7A1A", "#3DDC97", "#F2E6DA", "#FFC46B", "#FF6B6B"
SANS = "Manrope, system-ui, sans-serif"
MONO = "JetBrains Mono, ui-monospace, monospace"
GRID = "rgba(255,255,255,0.07)"
TICK = dict(family=MONO, size=11, color="#8A7D73")

# Transparent backgrounds so charts sit on the glass/HUD cards; white hover tooltip as in the reference.
pio.templates["ifm"] = go.layout.Template(layout=dict(
    font=dict(family=SANS, color="#CDBFB3", size=12),
    title=dict(font=dict(family=MONO, size=12, color="#A89A8E"), x=0, xanchor="left", y=0.98, yanchor="top"),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    colorway=[ORANGE, CREAM, MINT, AMBER],
    xaxis=dict(showgrid=False, zeroline=False, linecolor=GRID, tickfont=TICK, title_font=TICK),
    yaxis=dict(gridcolor=GRID, zeroline=False, tickfont=TICK, title_font=TICK),
    hoverlabel=dict(bgcolor="#FFFFFF", bordercolor="#FFFFFF", font=dict(family=SANS, color="#1A1410", size=12)),
    legend=dict(orientation="h", yanchor="top", y=-0.14, x=0, bgcolor="rgba(0,0,0,0)", font=dict(size=12, color="#CDBFB3")),
    margin=dict(l=8, r=8, t=44, b=8), hovermode="x unified", barcornerradius=6,
))
TEMPLATE = "plotly_dark+ifm"
AREA_FILL = dict(type="vertical", colorscale=[[0, "rgba(255,122,26,0)"], [1, "rgba(255,122,26,0.45)"]])


def line_chart(df, x, ys, names, title, theoretical=()):
    """Columns listed in `theoretical` are model benchmarks and are drawn dashed, never as observed data."""
    fig = go.Figure()
    for i, (y, name) in enumerate(zip(ys, names)):
        if y in df.columns:
            fig.add_trace(go.Scatter(x=df[x], y=df[y], mode="lines", name=name,
                                     line=dict(width=2.2 if i == 0 else 1.7, dash="dash" if y in theoretical else "solid")))
    fig.update_layout(title=title, template=TEMPLATE, height=380)
    return fig


def area_chart(df, x, y, name, title="", hover="%{y:,.3f}", height=340):
    """Orange gradient area (reference 1). The fill sits on a floor just below the data, so the axis is not forced to zero."""
    lo, hi = float(df[y].min()), float(df[y].max())
    pad = (hi - lo) * 0.08 or abs(hi) * 0.02 or 1.0
    fig = go.Figure([
        go.Scatter(x=df[x], y=[lo - pad] * len(df), mode="lines", line=dict(width=0), hoverinfo="skip", showlegend=False),
        go.Scatter(x=df[x], y=df[y], name=name, mode="lines", line=dict(color=ORANGE, width=2.2),
                   fill="tonexty", fillgradient=AREA_FILL, hovertemplate=hover + "<extra>" + name + "</extra>"),
    ])
    fig.update_layout(title=title, template=TEMPLATE, height=height, showlegend=False,
                      margin=dict(l=4, r=4, t=40 if title else 8, b=4),
                      yaxis=dict(side="right", range=[lo - pad, hi + pad]), xaxis=dict(hoverformat="%d %b %Y"))
    return fig


def bars_chart(dates, values):
    """Recent periods as bars, latest highlighted (reference 1 'Investments' card)."""
    labels = [d.strftime("%b %y") for d in dates]
    vals = list(values)
    latest = MINT if vals[-1] >= 0 else RED
    fig = go.Figure(go.Bar(x=labels, y=vals, text=[f"{v:+.2f}%" for v in vals], textposition="outside", cliponaxis=False,
                           marker=dict(color=["rgba(255,170,120,0.16)"] * (len(vals) - 1) + [latest]),
                           textfont=dict(family=MONO, size=11, color=["#A89A8E"] * (len(vals) - 1) + [latest]),
                           hovertemplate="Start %{x}: %{y:+.2f}%<extra></extra>"))
    fig.add_hline(y=0, line_color="rgba(255,255,255,0.18)", line_width=1)
    fig.update_layout(template=TEMPLATE, height=240, bargap=0.3, hovermode="closest",
                      margin=dict(l=4, r=4, t=26, b=4), yaxis=dict(visible=False))
    return fig


def globe_chart(us_label, jp_label):
    """Wireframe globe with the US-Japan corridor (reference 2). Locations only; values come from the caller."""
    lon, lat = [-77.04, 139.69], [38.90, 35.68]  # Washington DC, Tokyo
    fig = go.Figure([
        go.Scattergeo(lon=lon, lat=lat, mode="lines", line=dict(width=7, color="rgba(255,122,26,0.18)"), hoverinfo="skip"),
        go.Scattergeo(lon=lon, lat=lat, mode="lines", line=dict(width=2, color=ORANGE), hoverinfo="skip"),
        go.Scattergeo(lon=lon, lat=lat, mode="markers+text", text=[us_label, jp_label], hoverinfo="text",
                      textposition=["bottom left", "bottom right"], textfont=dict(family=MONO, size=12, color=CREAM),
                      marker=dict(size=9, color=[ORANGE, MINT], line=dict(width=5, color="rgba(255,236,222,0.18)"))),
    ])
    fig.update_geos(projection_type="orthographic", projection_rotation=dict(lon=-150, lat=30),
                    showocean=True, oceancolor="rgba(255,236,222,0.025)", showland=True, landcolor="rgba(255,236,222,0.08)",
                    showcoastlines=True, coastlinecolor="rgba(255,236,222,0.6)", coastlinewidth=0.6,
                    showcountries=True, countrycolor="rgba(255,236,222,0.14)", showframe=False, bgcolor="rgba(0,0,0,0)",
                    lataxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.09)", dtick=15),
                    lonaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.09)", dtick=15))
    fig.update_layout(template=TEMPLATE, height=320, showlegend=False, margin=dict(l=0, r=0, t=0, b=0))
    return fig


def misalignment_chart(df):
    colours = {"USD relatively strong vs PPP": ORANGE, "USD relatively weak vs PPP": MINT,
               "Within tolerance": "#6F635A", "Unavailable": "#3A302A"}
    colour = "classification" if "classification" in df.columns else None
    fig = px.bar(df, x="year", y="misalignment_pct", color=colour, color_discrete_map=colours,
                 color_discrete_sequence=[ORANGE], title="USD/JPY PPP misalignment (%)", template=TEMPLATE)
    fig.add_hline(y=0, line_dash="dash", line_color="rgba(255,255,255,0.35)")
    fig.update_layout(height=360, hovermode="closest", legend_title_text="", barcornerradius=3)
    return fig


def scatter_chart(df):
    fig = px.scatter(df, x="inflation_diff_pp", y="nominal_diff_pp", trendline="ols",
                     hover_data=["year"], template=TEMPLATE, color_discrete_sequence=[ORANGE],
                     trendline_color_override=MINT,
                     title="Nominal interest differential vs inflation differential")
    fig.update_traces(selector=dict(mode="markers"), marker=dict(size=9, line=dict(width=1, color="rgba(255,255,255,0.6)")))
    fig.add_trace(go.Scatter(x=[df["inflation_diff_pp"].min(), df["inflation_diff_pp"].max()],
                             y=[df["inflation_diff_pp"].min(), df["inflation_diff_pp"].max()],
                             mode="lines", name="Reference y = x (slope 1, zero real differential)",
                             line=dict(dash="dash", color=CREAM, width=1.4)))
    fig.update_layout(height=380, hovermode="closest", showlegend=True)
    return fig


def carry_chart(df):
    return area_chart(df, "date", "hypothetical_value_jpy", "Portfolio value (JPY)",
                      title="Hypothetical JPY portfolio value (non-overlapping 3-month periods)", hover="¥%{y:,.0f}", height=380)
