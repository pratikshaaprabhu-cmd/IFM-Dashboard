import plotly.express as px
import plotly.graph_objects as go

TEMPLATE = "plotly_dark"

def line_chart(df, x, ys, names, title):
    fig = go.Figure()
    for y, name in zip(ys, names):
        if y in df.columns:
            fig.add_trace(go.Scatter(x=df[x], y=df[y], mode="lines", name=name))
    fig.update_layout(title=title, template=TEMPLATE, hovermode="x unified",
                      paper_bgcolor="#0b1220", plot_bgcolor="#101b2d",
                      margin=dict(l=20, r=20, t=55, b=20))
    return fig

def misalignment_chart(df):
    fig = px.bar(df, x="year", y="misalignment_pct", title="USD/JPY PPP misalignment (%)",
                 template=TEMPLATE)
    fig.add_hline(y=0, line_dash="dash")
    fig.update_layout(paper_bgcolor="#0b1220", plot_bgcolor="#101b2d")
    return fig

def scatter_chart(df):
    fig = px.scatter(df, x="inflation_diff_pp", y="nominal_diff_pp", trendline="ols",
                     hover_data=["year"], template=TEMPLATE,
                     title="Nominal interest differential vs inflation differential")
    fig.add_trace(go.Scatter(x=[df["inflation_diff_pp"].min(), df["inflation_diff_pp"].max()],
                             y=[df["inflation_diff_pp"].min(), df["inflation_diff_pp"].max()],
                             mode="lines", name="Reference y = x (slope 1, zero real differential)",
                             line=dict(dash="dash")))
    fig.update_layout(paper_bgcolor="#0b1220", plot_bgcolor="#101b2d")
    return fig

def carry_chart(df):
    fig = px.line(df, x="date", y="hypothetical_value_jpy",
                  title="Hypothetical JPY portfolio value (non-overlapping 3-month periods)",
                  template=TEMPLATE)
    fig.update_layout(paper_bgcolor="#0b1220", plot_bgcolor="#101b2d")
    return fig
