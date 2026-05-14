import dash
from dash import dcc, html, dash_table, Input, Output, State, callback_context, clientside_callback
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np
from datetime import datetime
import base64
import io
from flask import Flask
from flask_login import LoginManager, UserMixin, login_user, logout_user, current_user
import uuid
import os

# Initialize Flask and Dash
server = Flask(__name__)
server.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', str(uuid.uuid4()))
app = dash.Dash(__name__, server=server, suppress_callback_exceptions=True)

# Flask-Login setup
login_manager = LoginManager()
login_manager.init_app(server)
login_manager.login_view = '/login'

# Mock user class for authentication
class User(UserMixin):
    def __init__(self, id, role):
        self.id = id
        self.role = role

# Mock user database with hashed passwords
from werkzeug.security import generate_password_hash, check_password_hash
users = {
    'admin': {'password': generate_password_hash('admin123'), 'role': 'admin'},
    'analyst': {'password': generate_password_hash('analyst123'), 'role': 'analyst'},
    'marketing': {'password': generate_password_hash('marketing123'), 'role': 'marketing'}
}

@login_manager.user_loader
def load_user(user_id):
    return User(user_id, users[user_id]['role'])

# Continent to country mapping
continent_country_mapping = {
    'Africa': ['Nigeria', 'Kenya', 'South Africa', 'Egypt', 'Ghana', 'Algeria', 'Morocco', 'Ethiopia', 'Angola', 'Sudan', 'Tunisia', 'Cameroon', 'Zimbabwe', 'Botswana', 'Senegal', 'Mali', 'Uganda', 'Rwanda', 'Somalia', 'Libya'],
    'Asia': ['India', 'Japan', 'China', 'South Korea', 'Indonesia', 'Pakistan', 'Bangladesh', 'Vietnam', 'Philippines', 'Thailand', 'Malaysia', 'Singapore', 'Myanmar', 'Sri Lanka', 'Nepal', 'Cambodia', 'Laos', 'Mongolia', 'Bhutan', 'Maldives'],
    'Australia': ['Australia'],
    'Europe': ['United Kingdom', 'Germany', 'Russia'],
    'North America': ['United States'],
    'South America': ['Brazil']
}

# Sample data with additional fields
np.random.seed(42)
dates = pd.date_range(start='2022-01-01', end='2025-04-29', freq='H')
countries = [country for continent in continent_country_mapping.values() for country in continent]
salesperson_ids = [f'SPID{str(i).zfill(3)}' for i in range(1, 51)]  # 50 salespeople
product_types = ['Software', 'Hardware', 'Service']
marketing_channels = ['LinkedIn', 'X', 'Facebook', 'Direct']
sample_data = {
    'timestamp': np.random.choice(dates, 1000),
    'country': np.random.choice(countries, 1000),
    'salesperson_id': np.random.choice(salesperson_ids, 1000),
    'product_type': np.random.choice(product_types, 1000),
    'request_type': np.random.choice(['demo', 'ai_interaction', 'event'], 1000),
    'value': np.random.randint(1000, 10000, 1000),  # Sales value in USD
    'job_category': np.random.choice(['technical', 'consulting', 'marketing'], 1000),
    'age': np.random.randint(18, 65, 1000),
    'marketing_channel': np.random.choice(marketing_channels, 1000)
}
sample_df = pd.DataFrame(sample_data)
sample_df['timestamp'] = pd.to_datetime(sample_df['timestamp'])
sample_df['continent'] = sample_df['country'].map(
    {country: continent for continent, countries in continent_country_mapping.items() for country in countries}
).fillna('Unknown')
sample_df['target_value'] = 5000

# Global variable to store uploaded data
uploaded_df = None

# Mock exchange rates (USD as base) - as of May 22, 2025, approximate rates
exchange_rates = {
    'USD': {'rate': 1.0, 'symbol': '$'},
    'EUR': {'rate': 0.90, 'symbol': '€'},
    'GBP': {'rate': 0.76, 'symbol': '£'},
    'JPY': {'rate': 150.0, 'symbol': '¥'},
    'ZAR': {'rate': 18.0, 'symbol': 'R'}
}

# Sky Blue Color Palette
PRIMARY_COLOR = '#0EA5E9'  # Sky blue 500
PRIMARY_DARK = '#0284C7'   # Sky blue 600
PRIMARY_LIGHT = '#38BDF8'  # Sky blue 400
ACCENT_COLOR = '#06B6D4'   # Cyan 500
DARK_BG = '#0C4A6E'        # Sky blue 900
HEADER_BG = '#075985'      # Sky blue 800

# Button styles with sky blue
button_style = {
    'margin': '10px',
    'padding': '15px 30px',
    'fontSize': '18px',
    'backgroundColor': PRIMARY_COLOR,
    'color': 'white',
    'border': 'none',
    'borderRadius': '8px',
    'cursor': 'pointer',
    'transition': 'all 0.3s ease',
    'boxShadow': '0 2px 5px rgba(0,0,0,0.2)',
    'fontFamily': 'Roboto, sans-serif',
    'fontWeight': '400'
}
active_button_style = {
    'margin': '10px',
    'padding': '15px 30px',
    'fontSize': '18px',
    'backgroundColor': PRIMARY_LIGHT,
    'color': 'white',
    'border': 'none',
    'borderRadius': '8px',
    'borderBottom': f'3px solid {ACCENT_COLOR}',
    'cursor': 'pointer',
    'transition': 'all 0.3s ease',
    'boxShadow': '0 2px 5px rgba(0,0,0,0.2)',
    'fontFamily': 'Roboto, sans-serif',
    'fontWeight': '700'
}

# CSS
app.index_string = f'''
<!DOCTYPE html>
<html>
    <head>
        {{%metas%}}
        <title>Sales Dashboard</title>
        {{%favicon%}}
        {{%css%}}
        <link href="https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700&display=swap" rel="stylesheet">
        <script src="https://kit.fontawesome.com/a076d05399.js" crossorigin="anonymous"></script>
        <style>
            body {{
                font-family: 'Roboto', sans-serif;
                background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
                margin: 0;
                padding: 0;
            }}
            .button:hover {{
                background-color: {PRIMARY_DARK} !important;
                transform: translateY(-2px);
                box-shadow: 0 4px 8px rgba(0,0,0,0.3) !important;
            }}
            .button:active {{
                transform: translateY(0);
                box-shadow: 0 2px 5px rgba(0,0,0,0.2) !important;
            }}
            .dashboard-container {{
                background: white;
                border-radius: 12px;
                padding: 20px;
                box-shadow: 0 4px 12px rgba(0,0,0,0.1);
                margin: 20px auto;
                max-width: 90%;
                animation: fadeIn 0.5s ease-in;
            }}
            .control-panel {{
                background: #f0f9ff;
                border-radius: 8px;
                padding: 15px;
                margin-bottom: 20px;
                box-shadow: 0 2px 8px rgba(0,0,0,0.1);
                display: flex;
                flex-direction: row;
                justify-content: center;
                align-items: center;
                flex-wrap: wrap;
                gap: 10px;
            }}
            .control-panel > * {{
                flex: 1 1 auto;
                min-width: 150px;
                max-width: 200px;
                margin: 5px;
            }}
            h1, h2, h3 {{
                color: #0c4a6e;
                font-weight: 500;
            }}
            .kpi-container {{
                background: {DARK_BG};
                padding: 20px;
                border-radius: 12px;
                box-shadow: 0 4px 12px rgba(0,0,0,0.2);
                margin: 20px auto;
                max-width: 90%;
            }}
            .kpi-card {{
                background: linear-gradient(135deg, {PRIMARY_COLOR} 0%, {ACCENT_COLOR} 100%);
                border-radius: 10px;
                padding: 15px;
                margin: 10px;
                box-shadow: 0 4px 8px rgba(0,0,0,0.2);
                transition: transform 0.2s ease, box-shadow 0.2s ease;
                text-align: center;
                color: white;
            }}
            .kpi-card:hover {{
                transform: translateY(-5px);
                box-shadow: 0 6px 12px rgba(0,0,0,0.3);
            }}
            .kpi-card h4 {{
                margin: 0;
                font-size: 16px;
                font-weight: 400;
            }}
            .kpi-card p {{
                margin: 10px 0 0;
                font-size: 24px;
                font-weight: 700;
            }}
            .kpi-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 20px;
            }}
            .report-stats {{
                background: #f0f9ff;
                border-radius: 8px;
                padding: 15px;
                margin: 20px 0;
                box-shadow: 0 2px 8px rgba(0,0,0,0.1);
                text-align: left;
            }}
            .report-stats p {{
                margin: 10px 0;
                font-size: 16px;
                color: #0c4a6e;
            }}
            @keyframes fadeIn {{
                from {{ opacity: 0; transform: translateY(10px); }}
                to {{ opacity: 1; transform: translateY(0); }}
            }}
        </style>
    </head>
    <body>
        {{%app_entry%}}
        <footer>
            {{%config%}}
            {{%scripts%}}
            {{%renderer%}}
        </footer>
    </body>
</html>
'''

# Layout
app.layout = html.Div([
    dcc.Location(id='url', refresh=False),
    html.Div(id='page-content'),
    dcc.Store(id='active-button', data='report-button'),
    dcc.Store(id='country-selection', data=['all']),
    dcc.Store(id='currency-selection', data='USD')  # Default currency
])

# Login page
login_layout = html.Div([
    html.H2('Login', style={'textAlign': 'center', 'color': '#0c4a6e'}),
    dcc.Input(id='username', type='text', placeholder='Username', style={
        'margin': '10px', 'width': '200px', 'padding': '10px', 'borderRadius': '5px', 'border': '1px solid #bae6fd'
    }),
    dcc.Input(id='password', type='password', placeholder='Password', style={
        'margin': '10px', 'width': '200px', 'padding': '10px', 'borderRadius': '5px', 'border': '1px solid #bae6fd'
    }),
    html.Button('Login', id='login-button', style={
        'margin': '10px', 'padding': '10px 20px', 'backgroundColor': PRIMARY_COLOR, 'color': 'white', 'borderRadius': '5px', 'border': 'none', 'cursor': 'pointer'
    }),
    html.Div(id='login-output', style={'textAlign': 'center', 'color': '#dc3545'})
], className='dashboard-container')

# Dashboard layout
dashboard_layout = html.Div([
    html.H1('Sales Dashboard', style={'textAlign': 'center', 'color': '#0c4a6e', 'margin': '20px 0'}),
    
    # KPI Display
    html.Div(id='kpi-display', className='kpi-container'),
    
    # Navigation buttons
    html.Div([
        html.Button('Analysis Report', id='report-button', className='button', style=active_button_style),
        html.Button('Geographical Map', id='geo-button', className='button', style=button_style),
        html.Button('Temporal Trend', id='temporal-button', className='button', style=button_style),
        html.Button('Request Breakdown', id='breakdown-button', className='button', style=button_style),
        html.Button('Data Table', id='table-button', className='button', style=button_style),
        html.Button('Age Distribution', id='age-button', className='button', style=button_style),
        html.Button('Performance View', id='performance-button', className='button', style=button_style),
    ], style={'textAlign': 'center', 'margin': '20px'}),
    
    # User controls
    html.Div([
        dcc.Upload(
            id='upload-data',
            children=html.Button('Upload CSV', style={
                'padding': '10px 20px', 'backgroundColor': PRIMARY_COLOR, 'color': 'white', 'borderRadius': '5px', 'border': 'none', 'fontSize': '14px'
            }),
            multiple=False
        ),
        html.Button('Download Data', id='export-button', style={
            'padding': '10px 20px', 'backgroundColor': PRIMARY_COLOR, 'color': 'white', 'borderRadius': '5px', 'border': 'none', 'fontSize': '14px'
        }),
        dcc.Dropdown(
            id='time-frame',
            options=[
                {'label': 'Hourly', 'value': 'H'},
                {'label': 'Daily', 'value': 'D'},
                {'label': 'Weekly', 'value': 'W'},
                {'label': 'Monthly', 'value': 'M'},
                {'label': 'Yearly', 'value': 'Y'}
            ],
            value='D',
            style={'borderRadius': '5px', 'fontSize': '14px'}
        ),
        dcc.Dropdown(
            id='request-filter',
            options=[
                {'label': 'All', 'value': 'all'},
                {'label': 'Demo', 'value': 'demo'},
                {'label': 'AI Interaction', 'value': 'ai_interaction'},
                {'label': 'Event', 'value': 'event'}
            ],
            value=['all'],
            multi=True,
            style={'borderRadius': '5px', 'fontSize': '14px'}
        ),
        dcc.Dropdown(
            id='job-category-filter',
            options=[
                {'label': 'All', 'value': 'all'},
                {'label': 'Technical', 'value': 'technical'},
                {'label': 'Consulting', 'value': 'consulting'},
                {'label': 'Marketing', 'value': 'marketing'}
            ],
            value=['all'],
            multi=True,
            style={'borderRadius': '5px', 'fontSize': '14px'}
        ),
        dcc.Dropdown(
            id='continent-filter',
            options=[{'label': 'All', 'value': 'all'}] + [{'label': continent, 'value': continent} for continent in continent_country_mapping.keys()],
            value=['all'],
            multi=True,
            style={'borderRadius': '5px', 'fontSize': '14px'}
        ),
        dcc.Dropdown(
            id='country-filter',
            options=[{'label': 'All', 'value': 'all'}] + [{'label': country, 'value': country} for country in countries],
            value=['all'],
            multi=True,
            style={'borderRadius': '5px', 'fontSize': '14px'}
        ),
        dcc.Dropdown(
            id='salesperson-filter',
            options=[{'label': 'All', 'value': 'all'}] + [{'label': sp_id, 'value': sp_id} for sp_id in salesperson_ids],
            value=['all'],
            multi=True,
            style={'borderRadius': '5px', 'fontSize': '14px'}
        ),
        dcc.Dropdown(
            id='product-type-filter',
            options=[{'label': 'All', 'value': 'all'}] + [{'label': pt, 'value': pt} for pt in product_types],
            value=['all'],
            multi=True,
            style={'borderRadius': '5px', 'fontSize': '14px'}
        ),
        dcc.Dropdown(
            id='currency-filter',
            options=[{'label': currency, 'value': currency} for currency in exchange_rates.keys()],
            value='USD',
            style={'borderRadius': '5px', 'fontSize': '14px'}
        ),
        dcc.Download(id='download-data'),
        dcc.Download(id='download-report'),
        dcc.Download(id='download-table')
    ], className='control-panel', style={'textAlign': 'center', 'margin': '20px'}),
    
    # Dashboard content area with loading
    dcc.Loading(
        id="loading",
        children=html.Div(id='dashboard-content', className='dashboard-container', style={'textAlign': 'center'}),
        type="circle",
        color=PRIMARY_COLOR
    ),
    
    # Logout button
    html.Button('Logout', id='logout-button', style={
        'margin': '20px', 'padding': '10px 20px', 'backgroundColor': '#dc3545', 'color': 'white', 'borderRadius': '5px', 'border': 'none', 'cursor': 'pointer'
    }),
])

# Sky blue color sequences for charts
SKY_BLUE_SEQUENCE = ['#0EA5E9', '#06B6D4', '#38BDF8', '#0284C7', '#0369A1', '#22D3EE', '#67E8F9', '#A5F3FC']
SKY_BLUE_CONTINUOUS = ['#f0f9ff', '#bae6fd', '#7dd3fc', '#38bdf8', '#0ea5e9', '#0284c7', '#0369a1', '#075985']

# Clientside callback for Geographical Map click
clientside_callback(
    """
    function(clickData, currentCountryFilter) {
        if (clickData && clickData.points && clickData.points.length > 0) {
            var country = clickData.points[0].location;
            if (country) {
                return [
                    ['report-button'],
                    [country]
                ];
            }
        }
        return [window.dash_clientside.no_update, window.dash_clientside.no_update];
    }
    """,
    [Output('active-button', 'data'), Output('country-filter', 'value')],
    Input('geo-figure', 'clickData'),
    State('country-filter', 'value')
)

# Callbacks
@app.callback(
    [Output('report-button', 'style'),
     Output('geo-button', 'style'),
     Output('temporal-button', 'style'),
     Output('breakdown-button', 'style'),
     Output('table-button', 'style'),
     Output('age-button', 'style'),
     Output('performance-button', 'style')],
    [Input('report-button', 'n_clicks'),
     Input('geo-button', 'n_clicks'),
     Input('temporal-button', 'n_clicks'),
     Input('breakdown-button', 'n_clicks'),
     Input('table-button', 'n_clicks'),
     Input('age-button', 'n_clicks'),
     Input('performance-button', 'n_clicks'),
     Input('active-button', 'data')]
)
def update_button_styles(report_clicks, geo_clicks, temporal_clicks, breakdown_clicks, table_clicks, age_clicks, performance_clicks, active_button):
    ctx = callback_context
    if not ctx.triggered:
        return [active_button_style, button_style, button_style, button_style, button_style, button_style, button_style]
    
    button_id = active_button if active_button else ctx.triggered[0]['prop_id'].split('.')[0]
    styles = [button_style] * 7
    button_ids = ['report-button', 'geo-button', 'temporal-button', 'breakdown-button', 'table-button', 'age-button', 'performance-button']
    
    if button_id in button_ids:
        styles[button_ids.index(button_id)] = active_button_style
    
    return styles

@app.callback(
    Output('page-content', 'children'),
    Input('url', 'pathname')
)
def display_page(pathname):
    if pathname == '/login':
        return login_layout
    elif current_user.is_authenticated:
        return dashboard_layout
    else:
        return login_layout

@app.callback(
    Output('login-output', 'children'),
    Input('login-button', 'n_clicks'),
    State('username', 'value'),
    State('password', 'value')
)
def login(n_clicks, username, password):
    if n_clicks:
        if username in users and check_password_hash(users[username]['password'], password):
            user = User(username, users[username]['role'])
            login_user(user)
            return dcc.Location(pathname='/dashboard', id='redirect')
        return html.Div('Invalid credentials', style={'color': '#dc3545'})
    return ''

@app.callback(
    Output('country-filter', 'options'),
    Input('continent-filter', 'value')
)
def update_country_options(selected_continents):
    if not selected_continents or 'all' in selected_continents:
        return [{'label': 'All', 'value': 'all'}] + [{'label': country, 'value': country} for country in countries]
    else:
        available_countries = [
            country for continent in selected_continents for country in continent_country_mapping.get(continent, [])
        ]
        return [{'label': 'All', 'value': 'all'}] + [{'label': country, 'value': country} for country in available_countries]

@app.callback(
    [Output('kpi-display', 'children'),
     Output('dashboard-content', 'children')],
    [Input('report-button', 'n_clicks'),
     Input('geo-button', 'n_clicks'),
     Input('temporal-button', 'n_clicks'),
     Input('breakdown-button', 'n_clicks'),
     Input('table-button', 'n_clicks'),
     Input('age-button', 'n_clicks'),
     Input('performance-button', 'n_clicks'),
     Input('active-button', 'data'),
     Input('time-frame', 'value'),
     Input('request-filter', 'value'),
     Input('job-category-filter', 'value'),
     Input('continent-filter', 'value'),
     Input('country-filter', 'value'),
     Input('salesperson-filter', 'value'),
     Input('product-type-filter', 'value'),
     Input('currency-filter', 'value'),
     Input('upload-data', 'contents')],
    [State('upload-data', 'filename')]
)
def update_dashboard(report_clicks, geo_clicks, temporal_clicks, breakdown_clicks, table_clicks, age_clicks, performance_clicks, active_button, time_frame, request_filter, job_category_filter, continent_filter, country_filter, salesperson_filter, product_type_filter, currency, contents, filename):
    global uploaded_df
    ctx = callback_context
    button_id = active_button if active_button else 'report-button'
    if ctx.triggered and ctx.triggered[0]['prop_id'] != 'active-button.data':
        button_id = ctx.triggered[0]['prop_id'].split('.')[0]
    
    # Handle file upload with validation
    if contents is not None:
        content_type, content_string = contents.split(',')
        decoded = base64.b64decode(content_string)
        try:
            if 'csv' in filename.lower():
                uploaded_df = pd.read_csv(io.StringIO(decoded.decode('utf-8')))
                required_columns = ['timestamp', 'country', 'salesperson_id', 'product_type', 'request_type', 'value', 'marketing_channel']
                if not all(col in uploaded_df.columns for col in required_columns):
                    return (html.Div("CSV must contain columns: timestamp, country, salesperson_id, product_type, request_type, value, marketing_channel", style={'color': '#dc3545'}), html.Div())
                uploaded_df['timestamp'] = pd.to_datetime(uploaded_df['timestamp'])
                if 'job_category' not in uploaded_df.columns:
                    uploaded_df['job_category'] = np.random.choice(['technical', 'consulting', 'marketing'], len(uploaded_df))
                if 'age' not in uploaded_df.columns:
                    uploaded_df['age'] = np.random.randint(18, 65, len(uploaded_df))
                if 'continent' not in uploaded_df.columns:
                    uploaded_df['continent'] = uploaded_df['country'].map(
                        {country: continent for continent, countries in continent_country_mapping.items() for country in countries}
                    ).fillna('Unknown')
                if 'target_value' not in uploaded_df.columns:
                    uploaded_df['target_value'] = 5000
            else:
                uploaded_df = None
                return (html.Div("Please upload a CSV file.", style={'color': '#dc3545'}), html.Div())
        except Exception as e:
            uploaded_df = None
            return (html.Div(f"Error uploading file: {str(e)}", style={'color': '#dc3545'}), html.Div())
    
    df_to_use = uploaded_df if uploaded_df is not None else sample_df
    filtered_df = df_to_use.copy()
    if 'all' not in request_filter and request_filter:
        filtered_df = filtered_df[filtered_df['request_type'].isin(request_filter)]
    if 'all' not in job_category_filter and job_category_filter:
        filtered_df = filtered_df[filtered_df['job_category'].isin(job_category_filter)]
    if 'all' not in continent_filter and continent_filter:
        filtered_df = filtered_df[filtered_df['continent'].isin(continent_filter)]
    if 'all' not in country_filter and country_filter:
        filtered_df = filtered_df[filtered_df['country'].isin(country_filter)]
    if 'all' not in salesperson_filter and salesperson_filter:
        filtered_df = filtered_df[filtered_df['salesperson_id'].isin(salesperson_filter)]
    if 'all' not in product_type_filter and product_type_filter:
        filtered_df = filtered_df[filtered_df['product_type'].isin(product_type_filter)]
    
    if filtered_df.empty:
        return (html.Div("No data available for the selected filters.", style={'textAlign': 'center', 'color': '#dc3545'}), html.Div())
    
    dashboard_style = {
        'width': '80%',
        'height': '600px',
        'marginLeft': 'auto',
        'marginRight': 'auto',
        'display': 'block',
        'background': 'white',
        'borderRadius': '8px',
        'boxShadow': '0 2px 8px rgba(0,0,0,0.1)'
    }
    
    # KPI Calculations
    total_sales = filtered_df['value'].sum() * exchange_rates[currency]['rate']
    avg_sales_per_person = filtered_df.groupby('salesperson_id')['value'].sum().mean() * exchange_rates[currency]['rate']
    target_achievement = (total_sales / (filtered_df['target_value'].sum() * exchange_rates[currency]['rate'])) * 100
    kpi_color = PRIMARY_COLOR if target_achievement >= 100 else '#FFA500' if target_achievement >= 75 else '#DC3545'
    total_jobs = len(filtered_df)
    mean_value = filtered_df['value'].mean() * exchange_rates[currency]['rate']
    std_value = filtered_df['value'].std() * exchange_rates[currency]['rate']
    
    kpi_display = html.Div([
        html.H3('Key Performance Indicators', style={'textAlign': 'center', 'color': 'white', 'marginBottom': '20px'}),
        html.Div([
            html.Div([
                html.H4('Total Sales', style={'margin': '0', 'fontSize': '16px', 'fontWeight': '400'}),
                html.P(f"{exchange_rates[currency]['symbol']}{total_sales:,.2f}", style={'margin': '10px 0 0', 'fontSize': '24px', 'fontWeight': '700'}),
                html.I(className='fas fa-dollar-sign', style={'fontSize': '20px', 'marginTop': '5px'})
            ], className='kpi-card'),
            html.Div([
                html.H4('Avg. Sales per Person', style={'margin': '0', 'fontSize': '16px', 'fontWeight': '400'}),
                html.P(f"{exchange_rates[currency]['symbol']}{avg_sales_per_person:,.2f}", style={'margin': '10px 0 0', 'fontSize': '24px', 'fontWeight': '700'}),
                html.I(className='fas fa-user', style={'fontSize': '20px', 'marginTop': '5px'})
            ], className='kpi-card'),
            html.Div([
                html.H4('Target Achievement', style={'margin': '0', 'fontSize': '16px', 'fontWeight': '400'}),
                html.P(f"{target_achievement:.1f}%", style={'margin': '10px 0 0', 'fontSize': '24px', 'fontWeight': '700', 'color': kpi_color}),
                html.I(className='fas fa-bullseye', style={'fontSize': '20px', 'marginTop': '5px'})
            ], className='kpi-card'),
            html.Div([
                html.H4('Total Jobs', style={'margin': '0', 'fontSize': '16px', 'fontWeight': '400'}),
                html.P(f"{total_jobs:,}", style={'margin': '10px 0 0', 'fontSize': '24px', 'fontWeight': '700'}),
                html.I(className='fas fa-briefcase', style={'fontSize': '20px', 'marginTop': '5px'})
            ], className='kpi-card'),
            html.Div([
                html.H4('Mean Value', style={'margin': '0', 'fontSize': '16px', 'fontWeight': '400'}),
                html.P(f"{exchange_rates[currency]['symbol']}{mean_value:,.2f}", style={'margin': '10px 0 0', 'fontSize': '24px', 'fontWeight': '700'}),
                html.I(className='fas fa-calculator', style={'fontSize': '20px', 'marginTop': '5px'})
            ], className='kpi-card'),
            html.Div([
                html.H4('Standard Deviation', style={'margin': '0', 'fontSize': '16px', 'fontWeight': '400'}),
                html.P(f"{exchange_rates[currency]['symbol']}{std_value:,.2f}", style={'margin': '10px 0 0', 'fontSize': '24px', 'fontWeight': '700'}),
                html.I(className='fas fa-chart-line', style={'fontSize': '20px', 'marginTop': '5px'})
            ], className='kpi-card'),
        ], className='kpi-grid')
    ])
    
    request_title = "All Requests" if 'all' in request_filter or not request_filter else ", ".join(request_filter).title()
    country_title = f" in {country_filter[0]}" if country_filter != ['all'] and len(country_filter) == 1 else ""
    
    # ANALYSIS REPORT - Stacked Area Chart + Funnel Chart + Waterfall Chart
    if button_id == 'report-button':
        total_jobs = len(filtered_df)
        jobs_by_country = filtered_df.groupby('country').size().reset_index(name='job_count')
        mean_value = filtered_df['value'].mean() * exchange_rates[currency]['rate']
        std_value = filtered_df['value'].std() * exchange_rates[currency]['rate']
        
        # Stacked Area Chart - Sales by Product Type over Time
        filtered_df['date'] = filtered_df['timestamp'].dt.date
        area_data = filtered_df.groupby(['date', 'product_type'])['value'].sum().reset_index()
        area_data['value'] = area_data['value'] * exchange_rates[currency]['rate']
        area_fig = px.area(
            area_data,
            x='date',
            y='value',
            color='product_type',
            title=f'Sales by Product Type Over Time for {request_title}{country_title}',
            color_discrete_sequence=SKY_BLUE_SEQUENCE
        )
        area_fig.update_layout(
            plot_bgcolor='white',
            paper_bgcolor='white',
            font=dict(size=14),
            xaxis_title="Date",
            yaxis_title=f"Sales Value ({currency})",
            legend_title="Product Type"
        )
        
        # Funnel Chart - Sales Pipeline by Request Type
        funnel_data = filtered_df.groupby('request_type')['value'].sum().reset_index()
        funnel_data['value'] = funnel_data['value'] * exchange_rates[currency]['rate']
        funnel_data = funnel_data.sort_values('value', ascending=False)
        funnel_fig = go.Figure(go.Funnel(
            y=funnel_data['request_type'],
            x=funnel_data['value'],
            textposition="inside",
            textinfo="value+percent initial",
            marker=dict(color=SKY_BLUE_SEQUENCE[:len(funnel_data)])
        ))
        funnel_fig.update_layout(
            title=f'Sales Funnel by Request Type for {request_title}{country_title}',
            plot_bgcolor='white',
            paper_bgcolor='white',
            font=dict(size=14)
        )
        
        # Waterfall Chart - Sales Contribution by Category
        waterfall_data = filtered_df.groupby('job_category')['value'].sum().reset_index()
        waterfall_data['value'] = waterfall_data['value'] * exchange_rates[currency]['rate']
        waterfall_fig = go.Figure(go.Waterfall(
            name="Sales",
            orientation="v",
            measure=["relative"] * len(waterfall_data) + ["total"],
            x=list(waterfall_data['job_category']) + ["Total"],
            y=list(waterfall_data['value']) + [0],
            connector={"line": {"color": PRIMARY_DARK}},
            increasing={"marker": {"color": PRIMARY_COLOR}},
            decreasing={"marker": {"color": "#DC3545"}},
            totals={"marker": {"color": ACCENT_COLOR}}
        ))
        waterfall_fig.update_layout(
            title=f'Sales Contribution by Job Category for {request_title}{country_title}',
            plot_bgcolor='white',
            paper_bgcolor='white',
            font=dict(size=14),
            xaxis_title="Job Category",
            yaxis_title=f"Sales Value ({currency})"
        )
        
        stats_display = html.Div([
            html.H4('Summary Statistics', style={'color': '#0c4a6e', 'marginBottom': '10px'}),
            html.P(f"Total Jobs Placed: {total_jobs:,}", style={'fontSize': '16px', 'color': '#0c4a6e'}),
            html.P(f"Mean Request Value: {exchange_rates[currency]['symbol']}{mean_value:,.2f}", style={'fontSize': '16px', 'color': '#0c4a6e'}),
            html.P(f"Standard Deviation of Request Value: {exchange_rates[currency]['symbol']}{std_value:,.2f}", style={'fontSize': '16px', 'color': '#0c4a6e'}),
        ], className='report-stats')
        
        return (kpi_display, html.Div([
            html.H3(f'Comprehensive Analysis Report for {request_title}{country_title}', style={'textAlign': 'center', 'color': '#0c4a6e'}),
            stats_display,
            dcc.Graph(figure=area_fig, style=dashboard_style),
            dcc.Graph(figure=funnel_fig, style=dashboard_style),
            dcc.Graph(figure=waterfall_fig, style=dashboard_style),
            html.Button('Download Report', id='download-report-button', style={
                'margin': '20px', 'padding': '10px 20px', 'backgroundColor': PRIMARY_COLOR, 'color': 'white', 'borderRadius': '5px', 'border': 'none', 'cursor': 'pointer'
            })
        ]))
    
    # GEOGRAPHICAL MAP - Treemap instead of Choropleth
       # GEOGRAPHICAL MAP - Choropleth Map
    elif button_id == 'geo-button':
        geo_data = filtered_df.groupby('country')['value'].sum().reset_index()
        geo_data['value'] = geo_data['value'] * exchange_rates[currency]['rate']

        # Choropleth World Map
        choropleth_fig = px.choropleth(
            geo_data,
            locations='country',
            locationmode='country names',
            color='value',
            hover_name='country',
            color_continuous_scale=SKY_BLUE_CONTINUOUS,
            title=f'Sales Distribution by Country for {request_title}',
            labels={'value': f'Sales ({currency})'}
        )

        choropleth_fig.update_layout(
            plot_bgcolor='white',
            paper_bgcolor='white',
            font=dict(size=14),
            geo=dict(
                showframe=False,
                showcoastlines=True,
                coastlinecolor='LightGray',
                projection_type='equirectangular',
                bgcolor='rgba(0,0,0,0)'
            ),
            margin=dict(l=0, r=0, t=50, b=0)
        )

        choropleth_fig.update_traces(
            hovertemplate="<b>%{location}</b><br>Sales: %{z:,.2f}<extra></extra>"
        )

        return (kpi_display, html.Div([
            dcc.Graph(
                id='geo-figure',
                figure=choropleth_fig,
                style=dashboard_style,
                config={'displayModeBar': True}
            )
        ]))
    
    # TEMPORAL TREND - Combo Chart (Bar + Line) with Moving Average
    elif button_id == 'temporal-button':
        filtered_df['timestamp'] = pd.to_datetime(filtered_df['timestamp'])
        temporal_data = filtered_df.groupby(pd.Grouper(key='timestamp', freq=time_frame))['value'].sum().reset_index()
        temporal_data['value'] = temporal_data['value'] * exchange_rates[currency]['rate']
        temporal_data['moving_avg'] = temporal_data['value'].rolling(window=7, min_periods=1).mean()
        target_data = filtered_df.groupby(pd.Grouper(key='timestamp', freq=time_frame))['target_value'].sum().reset_index()
        target_data['target_value'] = target_data['target_value'] * exchange_rates[currency]['rate']
        
        # Create combo chart with bars and lines
        combo_fig = go.Figure()
        
        # Bar chart for actual sales
        combo_fig.add_trace(go.Bar(
            x=temporal_data['timestamp'],
            y=temporal_data['value'],
            name='Sales',
            marker_color=PRIMARY_COLOR,
            opacity=0.7
        ))
        
        # Line for moving average
        combo_fig.add_trace(go.Scatter(
            x=temporal_data['timestamp'],
            y=temporal_data['moving_avg'],
            name='7-Period Moving Avg',
            line=dict(color=ACCENT_COLOR, width=3, dash='solid'),
            mode='lines'
        ))
        
        # Line for target
        combo_fig.add_trace(go.Scatter(
            x=target_data['timestamp'],
            y=target_data['target_value'],
            name='Target',
            line=dict(color='#FFA500', width=2, dash='dash'),
            mode='lines'
        ))
        
        combo_fig.update_layout(
            title=f'Sales Trend with Moving Average for {request_title}{country_title}',
            plot_bgcolor='white',
            paper_bgcolor='white',
            font=dict(size=14),
            xaxis_title="Date",
            yaxis_title=f"Sales Value ({currency})",
            legend_title="Metric",
            barmode='overlay'
        )
        
        return (kpi_display, dcc.Graph(
            figure=combo_fig,
            style=dashboard_style
        ))
    
    # REQUEST BREAKDOWN - Donut Chart + Polar Area Chart
    elif button_id == 'breakdown-button':
        breakdown_data = filtered_df.groupby('request_type')['value'].sum().reset_index()
        breakdown_data['value'] = breakdown_data['value'] * exchange_rates[currency]['rate']
        
        # Donut Chart
        donut_fig = go.Figure(data=[go.Pie(
            labels=breakdown_data['request_type'],
            values=breakdown_data['value'],
            hole=0.5,
            marker_colors=SKY_BLUE_SEQUENCE[:len(breakdown_data)],
            textinfo='label+percent',
            textposition='outside'
        )])
        donut_fig.update_layout(
            title=f'Request Type Distribution (Donut) for {request_title}{country_title}',
            plot_bgcolor='white',
            paper_bgcolor='white',
            font=dict(size=14),
            annotations=[dict(text=f'{exchange_rates[currency]["symbol"]}{breakdown_data["value"].sum():,.0f}', x=0.5, y=0.5, font_size=20, showarrow=False)]
        )
        
        # Polar/Radar Chart - by Marketing Channel
        channel_data = filtered_df.groupby('marketing_channel')['value'].sum().reset_index()
        channel_data['value'] = channel_data['value'] * exchange_rates[currency]['rate']
        
        radar_fig = go.Figure()
        radar_fig.add_trace(go.Scatterpolar(
            r=channel_data['value'],
            theta=channel_data['marketing_channel'],
            fill='toself',
            name='Sales by Channel',
            line_color=PRIMARY_COLOR,
            fillcolor=f'rgba(14, 165, 233, 0.3)'
        ))
        radar_fig.update_layout(
            title=f'Sales by Marketing Channel for {request_title}{country_title}',
            polar=dict(
                radialaxis=dict(visible=True, range=[0, channel_data['value'].max() * 1.1])
            ),
            plot_bgcolor='white',
            paper_bgcolor='white',
            font=dict(size=14)
        )
        
        return (kpi_display, html.Div([
            dcc.Graph(figure=donut_fig, style=dashboard_style),
            dcc.Graph(figure=radar_fig, style=dashboard_style)
        ]))
    
    # DATA TABLE - Enhanced with sky blue styling
    elif button_id == 'table-button':
        table_data = filtered_df.copy()
        table_data['value'] = table_data['value'] * exchange_rates[currency]['rate']
        table_data['target_value'] = table_data['target_value'] * exchange_rates[currency]['rate']
        return (kpi_display, html.Div([
            dash_table.DataTable(
                id='data-table',
                columns=[
                    {'name': 'Timestamp', 'id': 'timestamp'},
                    {'name': 'Country', 'id': 'country'},
                    {'name': 'Continent', 'id': 'continent'},
                    {'name': 'Salesperson ID', 'id': 'salesperson_id'},
                    {'name': 'Product Type', 'id': 'product_type'},
                    {'name': 'Request Type', 'id': 'request_type'},
                    {'name': 'Job Category', 'id': 'job_category'},
                    {'name': 'Age', 'id': 'age'},
                    {'name': 'Marketing Channel', 'id': 'marketing_channel'},
                    {'name': f'Value ({currency})', 'id': 'value'},
                    {'name': f'Target ({currency})', 'id': 'target_value'}
                ],
                data=table_data.to_dict('records'),
                style_table={'width': '80%', 'margin': '0 auto', 'overflowX': 'auto', 'height': '600px', 'overflowY': 'auto', 'borderRadius': '8px'},
                style_cell={'textAlign': 'left', 'padding': '10px', 'fontSize': '14px', 'color': '#0c4a6e'},
                style_header={'backgroundColor': PRIMARY_COLOR, 'color': 'white', 'fontWeight': 'bold'},
                style_data_conditional=[
                    {'if': {'row_index': 'odd'}, 'backgroundColor': '#f0f9ff'}
                ],
                page_size=20,
                filter_action='native',
                sort_action='native',
                sort_mode='multi'
            ),
            html.Button('Download Table', id='download-table-button', style={
                'margin': '20px', 'padding': '10px 20px', 'backgroundColor': PRIMARY_COLOR, 'color': 'white', 'borderRadius': '5px', 'border': 'none', 'cursor': 'pointer'
            })
        ]))
    
    # AGE DISTRIBUTION - Horizontal Bar + Box Plot
    elif button_id == 'age-button':
        bins = [18, 25, 35, 45, 55, 65]
        labels = ['18-24', '25-34', '35-44', '45-54', '55-64']
        filtered_df['age_group'] = pd.cut(filtered_df['age'], bins=bins, labels=labels, include_lowest=True)
        age_data = filtered_df.groupby('age_group', observed=True).agg({'value': 'sum', 'age': 'count'}).reset_index()
        age_data.columns = ['age_group', 'total_value', 'job_count']
        age_data['total_value'] = age_data['total_value'] * exchange_rates[currency]['rate']
        
        # Horizontal Bar Chart
        hbar_fig = go.Figure(go.Bar(
            x=age_data['job_count'],
            y=age_data['age_group'],
            orientation='h',
            marker_color=SKY_BLUE_SEQUENCE[:len(age_data)],
            text=age_data['job_count'],
            textposition='auto'
        ))
        hbar_fig.update_layout(
            title=f'Job Requests by Age Group for {request_title}{country_title}',
            plot_bgcolor='white',
            paper_bgcolor='white',
            font=dict(size=14),
            xaxis_title="Number of Requests",
            yaxis_title="Age Group"
        )
        
        # Box Plot - Age Distribution by Request Type
        box_fig = px.box(
            filtered_df,
            x='request_type',
            y='age',
            color='request_type',
            title=f'Age Distribution by Request Type for {request_title}{country_title}',
            color_discrete_sequence=SKY_BLUE_SEQUENCE
        )
        box_fig.update_layout(
            plot_bgcolor='white',
            paper_bgcolor='white',
            font=dict(size=14),
            xaxis_title="Request Type",
            yaxis_title="Age",
            showlegend=False
        )
        
        return (kpi_display, html.Div([
            dcc.Graph(figure=hbar_fig, style=dashboard_style),
            dcc.Graph(figure=box_fig, style=dashboard_style)
        ]))
    
    # PERFORMANCE VIEW - Bubble Chart + Heatmap
    elif button_id == 'performance-button':
        performance_data = filtered_df.groupby('salesperson_id').agg({
            'value': 'sum',
            'target_value': 'sum',
            'request_type': 'count'
        }).reset_index()
        performance_data.columns = ['salesperson_id', 'total_sales', 'total_target', 'transaction_count']
        performance_data['total_sales'] = performance_data['total_sales'] * exchange_rates[currency]['rate']
        performance_data['total_target'] = performance_data['total_target'] * exchange_rates[currency]['rate']
        performance_data['achievement'] = (performance_data['total_sales'] / performance_data['total_target']) * 100
        top_performers = performance_data.sort_values('achievement', ascending=False).head(15)
        
        # Bubble Chart
        bubble_fig = px.scatter(
            top_performers,
            x='total_sales',
            y='achievement',
            size='transaction_count',
            color='achievement',
            hover_name='salesperson_id',
            title=f'Top 15 Salespeople Performance for {request_title}{country_title}',
            color_continuous_scale=SKY_BLUE_CONTINUOUS,
            size_max=60,
            hover_data={'total_target': ':,.2f', 'transaction_count': True}
        )
        bubble_fig.update_layout(
            plot_bgcolor='white',
            paper_bgcolor='white',
            font=dict(size=14),
            xaxis_title=f"Total Sales ({currency})",
            yaxis_title="Target Achievement (%)",
            coloraxis_colorbar_title="Achievement %"
        )
        
        # Heatmap - Sales by Product Type and Job Category
        heatmap_data = filtered_df.groupby(['product_type', 'job_category'])['value'].sum().reset_index()
        heatmap_data['value'] = heatmap_data['value'] * exchange_rates[currency]['rate']
        heatmap_pivot = heatmap_data.pivot(index='product_type', columns='job_category', values='value').fillna(0)
        
        heatmap_fig = px.imshow(
            heatmap_pivot,
            title=f'Sales Heatmap: Product Type vs Job Category for {request_title}{country_title}',
            color_continuous_scale=SKY_BLUE_CONTINUOUS,
            aspect='auto',
            labels=dict(x="Job Category", y="Product Type", color=f"Sales ({currency})")
        )
        heatmap_fig.update_layout(
            plot_bgcolor='white',
            paper_bgcolor='white',
            font=dict(size=14)
        )
        
        return (kpi_display, html.Div([
            dcc.Graph(figure=bubble_fig, style=dashboard_style),
            dcc.Graph(figure=heatmap_fig, style=dashboard_style)
        ]))
    
    return (kpi_display, html.Div("Select a visualization to display.", style={'textAlign': 'center', 'color': '#0c4a6e'}))

@app.callback(
    Output('download-data', 'data'),
    Input('export-button', 'n_clicks'),
    State('time-frame', 'value'),
    State('request-filter', 'value'),
    State('job-category-filter', 'value'),
    State('continent-filter', 'value'),
    State('country-filter', 'value'),
    State('salesperson-filter', 'value'),
    State('product-type-filter', 'value'),
    State('currency-filter', 'value'),
    prevent_initial_call=True
)
def export_data(n_clicks, time_frame, request_filter, job_category_filter, continent_filter, country_filter, salesperson_filter, product_type_filter, currency):
    global uploaded_df
    if n_clicks is None:
        return dash.no_update
    
    df_to_use = uploaded_df if uploaded_df is not None else sample_df
    filtered_df = df_to_use.copy()
    if 'all' not in request_filter and request_filter:
        filtered_df = filtered_df[filtered_df['request_type'].isin(request_filter)]
    if 'all' not in job_category_filter and job_category_filter:
        filtered_df = filtered_df[filtered_df['job_category'].isin(job_category_filter)]
    if 'all' not in continent_filter and continent_filter:
        filtered_df = filtered_df[filtered_df['continent'].isin(continent_filter)]
    if 'all' not in country_filter and country_filter:
        filtered_df = filtered_df[filtered_df['country'].isin(country_filter)]
    if 'all' not in salesperson_filter and salesperson_filter:
        filtered_df = filtered_df[filtered_df['salesperson_id'].isin(salesperson_filter)]
    if 'all' not in product_type_filter and product_type_filter:
        filtered_df = filtered_df[filtered_df['product_type'].isin(product_type_filter)]
    
    filtered_df['value'] = filtered_df['value'] * exchange_rates[currency]['rate']
    filtered_df['target_value'] = filtered_df['target_value'] * exchange_rates[currency]['rate']
    
    filter_suffix = '_'.join(sorted(request_filter + job_category_filter + continent_filter + country_filter + salesperson_filter + product_type_filter)) if all([request_filter, job_category_filter, continent_filter, country_filter, salesperson_filter, product_type_filter]) else 'all'
    timestamp_str = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"dashboard_data_{filter_suffix}_{timestamp_str}.csv"
    
    return dcc.send_data_frame(filtered_df.to_csv, filename)

@app.callback(
    Output('download-report', 'data'),
    Input('download-report-button', 'n_clicks'),
    State('time-frame', 'value'),
    State('request-filter', 'value'),
    State('job-category-filter', 'value'),
    State('continent-filter', 'value'),
    State('country-filter', 'value'),
    State('salesperson-filter', 'value'),
    State('product-type-filter', 'value'),
    State('currency-filter', 'value'),
    prevent_initial_call=True
)
def download_report(n_clicks, time_frame, request_filter, job_category_filter, continent_filter, country_filter, salesperson_filter, product_type_filter, currency):
    global uploaded_df
    if n_clicks is None:
        return dash.no_update
    
    df_to_use = uploaded_df if uploaded_df is not None else sample_df
    filtered_df = df_to_use.copy()
    if 'all' not in request_filter and request_filter:
        filtered_df = filtered_df[filtered_df['request_type'].isin(request_filter)]
    if 'all' not in job_category_filter and job_category_filter:
        filtered_df = filtered_df[filtered_df['job_category'].isin(job_category_filter)]
    if 'all' not in continent_filter and continent_filter:
        filtered_df = filtered_df[filtered_df['continent'].isin(continent_filter)]
    if 'all' not in country_filter and country_filter:
        filtered_df = filtered_df[filtered_df['country'].isin(country_filter)]
    if 'all' not in salesperson_filter and salesperson_filter:
        filtered_df = filtered_df[filtered_df['salesperson_id'].isin(salesperson_filter)]
    if 'all' not in product_type_filter and product_type_filter:
        filtered_df = filtered_df[filtered_df['product_type'].isin(product_type_filter)]
    
    total_jobs = len(filtered_df)
    jobs_by_country = filtered_df.groupby('country').size().reset_index(name='job_count')
    jobs_by_request_type = filtered_df.groupby('request_type')['value'].sum().reset_index()
    jobs_by_category = filtered_df.groupby('job_category')['value'].sum().reset_index()
    bins = [18, 25, 35, 45, 55, 65]
    labels = ['18-24', '25-34', '35-44', '45-54', '55-64']
    filtered_df['age_group'] = pd.cut(filtered_df['age'], bins=bins, labels=labels, include_lowest=True)
    jobs_by_age = filtered_df.groupby('age_group', observed=True).size().reset_index(name='job_count')
    mean_value = filtered_df['value'].mean() * exchange_rates[currency]['rate']
    std_value = filtered_df['value'].std() * exchange_rates[currency]['rate']
    
    report_content = [
        {'Section': 'Summary', 'Content': f'Total Jobs Placed: {total_jobs}'},
        {'Section': 'Summary', 'Content': f'Mean Request Value: {exchange_rates[currency]["symbol"]}{mean_value:.2f}'},
        {'Section': 'Summary', 'Content': f'Standard Deviation of Request Value: {exchange_rates[currency]["symbol"]}{std_value:.2f}'},
    ]
    report_content.extend([
        {'Section': 'Jobs by Country', 'Content': f"{row['country']}: {row['job_count']} jobs"}
        for _, row in jobs_by_country.iterrows()
    ])
    report_content.extend([
        {'Section': 'Jobs by Request Type', 'Content': f"{row['request_type']}: {exchange_rates[currency]['symbol']}{row['value'] * exchange_rates[currency]['rate']:.2f} total value"}
        for _, row in jobs_by_request_type.iterrows()
    ])
    report_content.extend([
        {'Section': 'Jobs by Category', 'Content': f"{row['job_category']}: {exchange_rates[currency]['symbol']}{row['value'] * exchange_rates[currency]['rate']:.2f} total value"}
        for _, row in jobs_by_category.iterrows()
    ])
    report_content.extend([
        {'Section': 'Jobs by Age Group', 'Content': f"{row['age_group']}: {row['job_count']} jobs"}
        for _, row in jobs_by_age.iterrows()
    ])
    
    report_df = pd.DataFrame(report_content)
    
    timestamp_str = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"analysis_report_{timestamp_str}.csv"
    
    return dcc.send_data_frame(report_df.to_csv, filename)

@app.callback(
    Output('download-table', 'data'),
    Input('download-table-button', 'n_clicks'),
    State('request-filter', 'value'),
    State('job-category-filter', 'value'),
    State('continent-filter', 'value'),
    State('country-filter', 'value'),
    State('salesperson-filter', 'value'),
    State('product-type-filter', 'value'),
    State('currency-filter', 'value'),
    prevent_initial_call=True
)
def download_table(n_clicks, request_filter, job_category_filter, continent_filter, country_filter, salesperson_filter, product_type_filter, currency):
    global uploaded_df
    if n_clicks is None:
        return dash.no_update
    
    df_to_use = uploaded_df if uploaded_df is not None else sample_df
    filtered_df = df_to_use.copy()
    if 'all' not in request_filter and request_filter:
        filtered_df = filtered_df[filtered_df['request_type'].isin(request_filter)]
    if 'all' not in job_category_filter and job_category_filter:
        filtered_df = filtered_df[filtered_df['job_category'].isin(job_category_filter)]
    if 'all' not in continent_filter and continent_filter:
        filtered_df = filtered_df[filtered_df['continent'].isin(continent_filter)]
    if 'all' not in country_filter and country_filter:
        filtered_df = filtered_df[filtered_df['country'].isin(country_filter)]
    if 'all' not in salesperson_filter and salesperson_filter:
        filtered_df = filtered_df[filtered_df['salesperson_id'].isin(salesperson_filter)]
    if 'all' not in product_type_filter and product_type_filter:
        filtered_df = filtered_df[filtered_df['product_type'].isin(product_type_filter)]
    
    filtered_df['value'] = filtered_df['value'] * exchange_rates[currency]['rate']
    filtered_df['target_value'] = filtered_df['target_value'] * exchange_rates[currency]['rate']
    
    timestamp_str = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"data_table_{timestamp_str}.csv"
    
    return dcc.send_data_frame(filtered_df.to_csv, filename)

@app.callback(
    Output('url', 'pathname'),
    Input('logout-button', 'n_clicks'),
    prevent_initial_call=True
)
def logout(n_clicks):
    logout_user()
    return '/login'

@app.callback(
    Output('export-button', 'style'),
    Input('url', 'pathname')
)
def toggle_export_button(pathname):
    if current_user.is_authenticated:
        return {'padding': '10px 20px', 'backgroundColor': PRIMARY_COLOR, 'color': 'white', 'borderRadius': '5px', 'border': 'none', 'fontSize': '14px'}
    return {'display': 'none'}

if __name__ == '__main__':
    app.run(debug=True)

server = app.server