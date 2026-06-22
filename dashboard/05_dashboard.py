"""
Script 05 — Interactive Dash Dashboard
========================================
Launches a full multi-page analytics dashboard in your browser.
Covers: Revenue KPIs, Campaign Performance, A/B Test Results, Funnel.

Run: python dashboard/05_dashboard.py
Then open: http://127.0.0.1:8050 in your browser

Input: data/clean_ad_impressions.csv
"""

import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from scipy import stats
import dash
from dash import dcc, html, Input, Output, dash_table
import dash_bootstrap_components as dbc
import os

# ── Load Data ─────────────────────────────────────────────────────
BASE  = os.path.join(os.path.dirname(__file__), '..')
CLEAN = os.path.join(BASE, 'data', 'clean_ad_impressions.csv')

df  = pd.read_csv(CLEAN, parse_dates=['date'])
won = df[df['won_auction'] == 1].copy()

# ── Palette ──────────────────────────────────────────────────────
PRIMARY = '#1F4E79'
GOLD    = '#B5924C'
LIGHT   = '#EAF2FB'
COLORS  = [PRIMARY, GOLD, '#2E75B6', '#A9D18E', '#FF6B6B', '#CE93D8']

# ── Pre-compute ───────────────────────────────────────────────────
daily = (
    won.groupby(won['date'].dt.date)
    .agg(revenue=('revenue','sum'), impressions=('won_auction','count'), clicks=('clicks','sum'), conversions=('conversions','sum'))
    .reset_index()
)
daily['ctr']      = daily['clicks']      / daily['impressions'] * 100
daily['cvr']      = daily['conversions'] / daily['clicks'].replace(0, np.nan) * 100
daily['cum_rev']  = daily['revenue'].cumsum()

# A/B stats
a_grp = won[won['variant'] == 'A']
b_grp = won[won['variant'] == 'B']
cont  = [[a_grp['clicks'].sum(), len(a_grp) - a_grp['clicks'].sum()],
         [b_grp['clicks'].sum(), len(b_grp) - b_grp['clicks'].sum()]]
chi2, p_ctr, _, _ = stats.chi2_contingency(cont)
_, p_rev          = stats.ttest_ind(a_grp['revenue'], b_grp['revenue'], equal_var=False)
lift_ctr  = (b_grp['clicks'].sum()/len(b_grp) - a_grp['clicks'].sum()/len(a_grp)) / (a_grp['clicks'].sum()/len(a_grp)) * 100
lift_rev  = (b_grp['revenue'].mean() - a_grp['revenue'].mean()) / a_grp['revenue'].mean() * 100

# ── KPI Cards ─────────────────────────────────────────────────────
def kpi(label, value, sub='', color=PRIMARY):
    return dbc.Card([
        dbc.CardBody([
            html.P(label, className='text-muted mb-1', style={'fontSize': '12px', 'fontWeight': '600', 'letterSpacing': '0.08em', 'textTransform': 'uppercase'}),
            html.H3(value, style={'fontWeight': '900', 'color': color, 'marginBottom': '2px'}),
            html.P(sub,   className='text-muted',    style={'fontSize': '11px', 'marginBottom': 0}),
        ])
    ], style={'borderLeft': f'4px solid {color}', 'borderRadius': '10px', 'boxShadow': '0 2px 12px rgba(0,0,0,0.07)'})


total_rev   = f"${won['revenue'].sum():,.0f}"
total_imp   = f"{len(df):,}"
win_rate    = f"{len(won)/len(df)*100:.1f}%"
overall_ctr = f"{won['clicks'].sum()/len(won)*100:.3f}%"
overall_cvr = f"{won['conversions'].sum()/won['clicks'].sum()*100:.3f}%"
total_conv  = f"{won['conversions'].sum():,}"

# ── App ───────────────────────────────────────────────────────────
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP], suppress_callback_exceptions=True)
app.title = 'Ad Revenue Intelligence'

TABS_STYLE  = {'fontWeight': '700', 'fontSize': '13px', 'letterSpacing': '0.05em'}
HEADER_STYLE = {
    'background': f'linear-gradient(135deg, {PRIMARY} 0%, #2E75B6 100%)',
    'padding': '24px 32px', 'marginBottom': '28px', 'borderRadius': '0 0 16px 16px',
    'boxShadow': '0 4px 20px rgba(0,0,0,0.15)',
}

app.layout = dbc.Container([

    # ── Header ──────────────────────────────────────────────────────
    dbc.Row([dbc.Col(html.Div([
        html.H2('Ad Revenue Intelligence Dashboard',
                style={'color': 'white', 'fontWeight': '900', 'marginBottom': '4px'}),
        html.P('50,000 simulated ad impression records  ·  SQL · Python · Dash · Statistical A/B Testing',
               style={'color': 'rgba(255,255,255,0.75)', 'marginBottom': 0, 'fontSize': '13px'})
    ], style=HEADER_STYLE))])  ,

    # ── KPI row ─────────────────────────────────────────────────────
    dbc.Row([
        dbc.Col(kpi('Total Revenue',     total_rev,   'Won impressions only', PRIMARY), md=2),
        dbc.Col(kpi('Impressions',       total_imp,   'All records',          '#2E75B6'), md=2),
        dbc.Col(kpi('Win Rate',          win_rate,    'Auction win %',        GOLD), md=2),
        dbc.Col(kpi('Overall CTR',       overall_ctr, 'Clicks / Won imps',    '#43A047'), md=2),
        dbc.Col(kpi('Overall CVR',       overall_cvr, 'Conv / Clicks',        '#E53935'), md=2),
        dbc.Col(kpi('Total Conversions', total_conv,  '',                     '#8E24AA'), md=2),
    ], className='mb-4', style={'gap': '8px'}),

    # ── Tabs ─────────────────────────────────────────────────────────
    dbc.Tabs([

        # ── TAB 1: Revenue Overview ──────────────────────────────────
        dbc.Tab(label='📈 Revenue Overview', tab_style=TABS_STYLE, children=[
            dbc.Row([
                dbc.Col([
                    dcc.Dropdown(
                        id='revenue-metric',
                        options=[
                            {'label': 'Daily Revenue ($)',    'value': 'revenue'},
                            {'label': 'Cumulative Revenue ($)', 'value': 'cum_rev'},
                            {'label': 'CTR (%)',              'value': 'ctr'},
                            {'label': 'CVR (%)',              'value': 'cvr'},
                        ],
                        value='revenue', clearable=False,
                        style={'width': '260px', 'marginBottom': '12px'}
                    ),
                    dcc.Graph(id='revenue-trend'),
                ], md=8),
                dbc.Col([
                    dcc.Graph(id='revenue-by-adtype'),
                ], md=4),
            ]),
            dbc.Row([
                dbc.Col(dcc.Graph(id='revenue-country'), md=6),
                dbc.Col(dcc.Graph(id='revenue-segment'), md=6),
            ]),
        ]),

        # ── TAB 2: Campaign & Publisher ──────────────────────────────
        dbc.Tab(label='🏆 Campaigns & Publishers', tab_style=TABS_STYLE, children=[
            dbc.Row([
                dbc.Col(dcc.Graph(id='publisher-revenue'), md=6),
                dbc.Col(dcc.Graph(id='campaign-roas'),     md=6),
            ]),
            dbc.Row([
                dbc.Col(dcc.Graph(id='hourly-volume'), md=6),
                dbc.Col(dcc.Graph(id='device-funnel'), md=6),
            ]),
        ]),

        # ── TAB 3: A/B Test Results ──────────────────────────────────
        dbc.Tab(label='🧪 A/B Test Results', tab_style=TABS_STYLE, children=[
            dbc.Row([
                dbc.Col([
                    dbc.Alert([
                        html.H5('Experiment Summary', className='alert-heading'),
                        html.P(f"CTR Lift: {lift_ctr:+.2f}%  ·  Revenue Lift: {lift_rev:+.2f}%  ·  CTR p-value: {p_ctr:.4f}  ·  Revenue p-value: {p_rev:.4f}"),
                        html.Hr(),
                        html.P(
                            f"{'✅ SHIP VARIANT B — Statistically significant CTR improvement detected.' if p_ctr < 0.05 and lift_ctr > 0 else '❌ KEEP VARIANT A — Variant B shows regression.' if p_ctr < 0.05 and lift_ctr < 0 else '⚠️ CONTINUE TESTING — No statistically significant difference detected.'}",
                            style={'fontWeight': '700', 'marginBottom': 0}
                        ),
                    ], color='success' if (p_ctr < 0.05 and lift_ctr > 0) else 'danger' if (p_ctr < 0.05 and lift_ctr < 0) else 'warning'),
                ]),
            ]),
            dbc.Row([
                dbc.Col(dcc.Graph(id='ab-ctr'),     md=4),
                dbc.Col(dcc.Graph(id='ab-cvr'),     md=4),
                dbc.Col(dcc.Graph(id='ab-revenue'), md=4),
            ]),
            dbc.Row([
                dbc.Col(dcc.Graph(id='ab-dist'), md=12),
            ]),
        ]),

        # ── TAB 4: Funnel & Data Quality ────────────────────────────
        dbc.Tab(label='🔍 Funnel & Data Quality', tab_style=TABS_STYLE, children=[
            dbc.Row([
                dbc.Col(dcc.Graph(id='full-funnel'), md=6),
                dbc.Col(dcc.Graph(id='page-profit'), md=6),
            ]),
            dbc.Row([
                dbc.Col([
                    html.H5('Data Quality Report', className='mt-3 mb-2', style={'color': PRIMARY, 'fontWeight': '700'}),
                    html.Div(id='dq-table'),
                ]),
            ]),
        ]),

    ], style={'marginTop': '8px'}),

    html.Footer([
        html.P('Shubham Mani Tripathi — Ad Revenue Intelligence Project · SQL · Python · Dash · Statistical A/B Testing',
               className='text-center text-muted', style={'fontSize': '12px', 'marginTop': '40px', 'paddingBottom': '20px'})
    ])

], fluid=True, style={'fontFamily': 'Inter, Arial, sans-serif', 'backgroundColor': '#F8F9FC', 'minHeight': '100vh'})


# ────────────────────────────────────────────────────────────────
# CALLBACKS
# ────────────────────────────────────────────────────────────────

@app.callback(Output('revenue-trend', 'figure'), Input('revenue-metric', 'value'))
def update_trend(metric):
    labels = {'revenue': 'Daily Revenue ($)', 'cum_rev': 'Cumulative Revenue ($)', 'ctr': 'CTR (%)', 'cvr': 'CVR (%)'}
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=daily['date'], y=daily[metric], mode='lines',
                             line=dict(color=PRIMARY, width=2), fill='tozeroy', fillcolor='rgba(31,78,121,0.10)'))
    fig.update_layout(title=labels[metric], xaxis_title='Date', yaxis_title=labels[metric],
                      plot_bgcolor='white', paper_bgcolor='white', margin=dict(t=40, b=20, l=40, r=20))
    return fig


@app.callback(Output('revenue-by-adtype', 'figure'), Input('revenue-metric', 'value'))
def update_adtype(_):
    data = won.groupby('ad_type')['revenue'].sum().reset_index().sort_values('revenue', ascending=False)
    fig  = px.bar(data, x='ad_type', y='revenue', color='ad_type', color_discrete_sequence=COLORS,
                  title='Revenue by Ad Type', text_auto='.0f')
    fig.update_layout(showlegend=False, plot_bgcolor='white', paper_bgcolor='white', margin=dict(t=40, b=20))
    return fig


@app.callback(Output('revenue-country', 'figure'), Input('revenue-metric', 'value'))
def update_country(_):
    data = won.groupby('country')['revenue'].sum().reset_index().sort_values('revenue', ascending=True)
    fig  = px.bar(data, x='revenue', y='country', orientation='h', color='revenue',
                  color_continuous_scale=[[0, '#EAF2FB'], [1, PRIMARY]],
                  title='Revenue by Country', text_auto='.0f')
    fig.update_layout(coloraxis_showscale=False, plot_bgcolor='white', paper_bgcolor='white', margin=dict(t=40, b=20))
    return fig


@app.callback(Output('revenue-segment', 'figure'), Input('revenue-metric', 'value'))
def update_segment(_):
    data = won.groupby('user_segment')['revenue'].sum().reset_index()
    fig  = px.pie(data, values='revenue', names='user_segment', title='Revenue by User Segment',
                  color_discrete_sequence=COLORS, hole=0.4)
    fig.update_layout(paper_bgcolor='white', margin=dict(t=40, b=20))
    return fig


@app.callback(Output('publisher-revenue', 'figure'), Input('revenue-metric', 'value'))
def update_publisher(_):
    data = won.groupby('publisher_id').agg(revenue=('revenue','sum'), win_rate=('won_auction','mean')).reset_index()
    data['win_rate'] = data['win_rate'] * 100
    fig  = px.bar(data, x='publisher_id', y='revenue', color='win_rate',
                  color_continuous_scale=[[0, '#EAF2FB'], [1, PRIMARY]],
                  title='Publisher Revenue & Win Rate', text_auto='.0f',
                  labels={'win_rate': 'Win Rate (%)', 'revenue': 'Revenue ($)'})
    fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', margin=dict(t=40, b=20))
    return fig


@app.callback(Output('campaign-roas', 'figure'), Input('revenue-metric', 'value'))
def update_roas(_):
    data = won.groupby('campaign_id').agg(
        revenue=('revenue','sum'), cost=('impression_cost','sum')
    ).reset_index()
    data['roas'] = data['revenue'] / data['cost'].replace(0, np.nan)
    top10 = data.nlargest(10, 'roas')
    fig   = px.bar(top10, x='campaign_id', y='roas', color='revenue',
                   color_continuous_scale=[[0, '#FFF8E1'], [1, GOLD]],
                   title='Top 10 Campaigns by ROAS', text_auto='.2f',
                   labels={'roas': 'ROAS', 'revenue': 'Revenue ($)'})
    fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', margin=dict(t=40, b=20, l=10))
    fig.update_xaxes(tickangle=30)
    return fig


@app.callback(Output('hourly-volume', 'figure'), Input('revenue-metric', 'value'))
def update_hourly(_):
    data = df.groupby('hour').size().reset_index(name='impressions')
    fig  = px.line(data, x='hour', y='impressions', markers=True, title='Impression Volume by Hour',
                   color_discrete_sequence=[GOLD])
    fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', margin=dict(t=40, b=20))
    return fig


@app.callback(Output('device-funnel', 'figure'), Input('revenue-metric', 'value'))
def update_device(_):
    data = won.groupby('device_type').agg(
        ctr=('clicks', 'mean'), cvr=('conversions', lambda x: x.sum() / won.loc[x.index, 'clicks'].replace(0, np.nan).sum()),
        revenue=('revenue', 'sum')
    ).reset_index()
    fig = px.bar(data, x='device_type', y='revenue', color='device_type',
                 color_discrete_sequence=COLORS, title='Revenue by Device Type', text_auto='.0f')
    fig.update_layout(showlegend=False, plot_bgcolor='white', paper_bgcolor='white', margin=dict(t=40, b=20))
    return fig


def ab_bar(metric_a, metric_b, title, fmt=',.3f'):
    fig = go.Figure()
    fig.add_trace(go.Bar(name='Variant A', x=['A'], y=[metric_a], marker_color=PRIMARY,
                         text=[f'{metric_a:{fmt}}'], textposition='outside'))
    fig.add_trace(go.Bar(name='Variant B', x=['B'], y=[metric_b], marker_color=GOLD,
                         text=[f'{metric_b:{fmt}}'], textposition='outside'))
    lift = (metric_b - metric_a) / metric_a * 100
    fig.update_layout(title=f'{title}<br><sup>Lift: {lift:+.2f}%</sup>',
                      plot_bgcolor='white', paper_bgcolor='white',
                      showlegend=True, margin=dict(t=60, b=20), barmode='group')
    return fig


@app.callback(Output('ab-ctr', 'figure'), Input('revenue-metric', 'value'))
def ab_ctr(_):
    return ab_bar(a_grp['clicks'].sum()/len(a_grp)*100, b_grp['clicks'].sum()/len(b_grp)*100, f'CTR (%)<br>p={p_ctr:.4f}', '.3f')

@app.callback(Output('ab-cvr', 'figure'), Input('revenue-metric', 'value'))
def ab_cvr(_):
    cvr_a = a_grp['conversions'].sum() / a_grp['clicks'].sum() * 100
    cvr_b = b_grp['conversions'].sum() / b_grp['clicks'].sum() * 100
    return ab_bar(cvr_a, cvr_b, 'CVR (%)', '.3f')

@app.callback(Output('ab-revenue', 'figure'), Input('revenue-metric', 'value'))
def ab_rev(_):
    return ab_bar(a_grp['revenue'].mean(), b_grp['revenue'].mean(), f'Avg Revenue / Imp ($)<br>p={p_rev:.4f}', ',.4f')


@app.callback(Output('ab-dist', 'figure'), Input('revenue-metric', 'value'))
def ab_dist(_):
    fig = go.Figure()
    fig.add_trace(go.Histogram(x=a_grp['revenue'], name='Variant A', opacity=0.65,
                               marker_color=PRIMARY, histnorm='probability density', nbinsx=40))
    fig.add_trace(go.Histogram(x=b_grp['revenue'], name='Variant B', opacity=0.65,
                               marker_color=GOLD,    histnorm='probability density', nbinsx=40))
    fig.add_vline(x=a_grp['revenue'].mean(), line_dash='dash', line_color=PRIMARY,
                  annotation_text=f'A mean: ${a_grp["revenue"].mean():.4f}')
    fig.add_vline(x=b_grp['revenue'].mean(), line_dash='dash', line_color=GOLD,
                  annotation_text=f'B mean: ${b_grp["revenue"].mean():.4f}')
    fig.update_layout(title='Revenue Distribution — Variant A vs B (Probability Density)',
                      barmode='overlay', plot_bgcolor='white', paper_bgcolor='white',
                      xaxis_title='Revenue per Impression ($)', yaxis_title='Density',
                      margin=dict(t=50, b=20))
    return fig


@app.callback(Output('full-funnel', 'figure'), Input('revenue-metric', 'value'))
def update_funnel(_):
    stages = ['Impressions', 'Won Auctions', 'Clicks', 'Conversions']
    values = [len(df), len(won), int(won['clicks'].sum()), int(won['conversions'].sum())]
    fig = go.Figure(go.Funnel(
        y=stages, x=values,
        textinfo='value+percent initial',
        marker_color=[PRIMARY, '#2E75B6', GOLD, '#43A047']
    ))
    fig.update_layout(title='Full Ad Delivery Funnel', paper_bgcolor='white', margin=dict(t=40, b=20))
    return fig


@app.callback(Output('page-profit', 'figure'), Input('revenue-metric', 'value'))
def update_page(_):
    data = won.groupby('page_category').agg(revenue=('revenue','sum'), profit=('profit','sum')).reset_index()
    fig  = go.Figure()
    fig.add_trace(go.Bar(name='Revenue', x=data['page_category'], y=data['revenue'], marker_color=PRIMARY))
    fig.add_trace(go.Bar(name='Profit',  x=data['page_category'], y=data['profit'],  marker_color=GOLD))
    fig.update_layout(title='Revenue vs Profit by Page Category', barmode='group',
                      plot_bgcolor='white', paper_bgcolor='white', margin=dict(t=40, b=20))
    return fig


@app.callback(Output('dq-table', 'children'), Input('revenue-metric', 'value'))
def update_dq(_):
    issues = [
        ('Total Rows',              f"{len(df):,}",                                    '✅'),
        ('Duplicate Rows',          '0 (removed in cleaning)',                          '✅'),
        ('Negative Bid Prices',     '0 (removed in cleaning)',                          '✅'),
        ('Null Country Values',     '0 (filled with Unknown in cleaning)',               '✅'),
        ('Null Revenue on Won Imps','0 (filled with 0 in cleaning)',                    '✅'),
        ('Revenue > 0 on Lost Imps',f"{((df['won_auction']==0)&(df['revenue']>0)).sum():,}", '✅' if ((df['won_auction']==0)&(df['revenue']>0)).sum()==0 else '⚠️'),
    ]
    rows = [html.Tr([html.Td(i, style={'padding':'8px 12px', 'fontWeight':'600'}),
                     html.Td(v, style={'padding':'8px 12px'}),
                     html.Td(s, style={'padding':'8px 12px', 'textAlign':'center'})]) for i,v,s in issues]
    return dbc.Table([
        html.Thead(html.Tr([html.Th('Check'), html.Th('Value'), html.Th('Status')],
                           style={'background': PRIMARY, 'color': 'white'})),
        html.Tbody(rows)
    ], bordered=True, hover=True, responsive=True, striped=True, style={'fontSize': '13px'})


if __name__ == '__main__':
    print("\n" + "="*55)
    print("  Ad Revenue Intelligence Dashboard")
    print("="*55)
    print("  Opening at: http://127.0.0.1:8050")
    print("  Press Ctrl+C to stop\n")
    app.run(debug=False, port=8050)
