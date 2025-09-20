import streamlit as st
import pandas as pd
import plotly.express as px
from urllib.request import urlopen
import json

st.set_page_config(
    page_title="Social Vulnerability & Premature Death",
    layout="wide",
    page_icon="📊"
)

@st.cache_data
def load_data():
    df = pd.read_csv("cleaned_merged_data.csv")
    df = df.dropna()
    
    if len(df['year'].unique()) < 2:
        st.warning("Data for both years (2020 and 2022) not available for comparison")

    for col in ['poverty_rate', 'unemployment_rate', 'uninsured_svi']:
        if df[col].max() > 100:  
            df[col] = (df[col] / df['population']) * 100
        elif df[col].max() <= 1:  
            df[col] = df[col] * 100
        df[col] = df[col].round(1)  
    
   
    df['premature_death_rate'] = (df['premature_death'] / df['population']) * 100000
    df['premature_death_pct'] = (df['premature_death'] / df['population']) * 100
    
    return df

df = load_data()

@st.cache_data
def load_geojson():
    with urlopen('https://raw.githubusercontent.com/plotly/datasets/master/geojson-counties-fips.json') as response:
        return json.load(response)

geojson = load_geojson()

st.sidebar.header("Filter by")
states = df["state"].unique()
selected_state = st.sidebar.selectbox("Select a State", options=sorted(states))

filtered_df = df[df["state"] == selected_state]

counties = filtered_df["county"].unique()
selected_county = st.sidebar.selectbox("Select a County (optional)", options=["All"] + sorted(counties.tolist()))

if selected_county != "All":
    filtered_df = filtered_df[filtered_df["county"] == selected_county]


st.title("📊 Social Vulnerability vs Premature Death in U.S. Counties")
st.markdown("""
Explore how **socioeconomic factors** correlate with **premature death rates**.
""")

filtered_df['fips'] = filtered_df['fips'].astype(str).str.zfill(5)


st.subheader("Geographic Distribution")

if filtered_df.empty:
    st.warning("No data available for the selected filters.")
else:
    col1, col2 = st.columns(2)

    with col1:
        fig_map = px.choropleth(
            filtered_df,
            geojson=geojson,
            locations='fips',
            color='premature_death_rate',
            color_continuous_scale="Viridis",
            range_color=(
                filtered_df['premature_death_rate'].quantile(0.1),
                filtered_df['premature_death_rate'].quantile(0.9)
            ),
            scope="usa",
            hover_data=['county', 'state', 'poverty_rate'],
            labels={'premature_death_rate': 'Premature Death (per 100k)'},
            title='Premature Death Rate by County'
        )
        fig_map.update_geos(fitbounds="locations", visible=False)
        st.plotly_chart(fig_map, use_container_width=True)

    with col2:
        fig_map_pov = px.choropleth(
            filtered_df,
            geojson=geojson,
            locations='fips',
            color='poverty_rate',
            color_continuous_scale="OrRd",
            range_color=(0, 50),
            scope="usa",
            hover_data=['county', 'state', 'premature_death_rate'],
            labels={'poverty_rate': 'Poverty Rate (%)'},
            title='Poverty Rate by County'
        )
        fig_map_pov.update_geos(fitbounds="locations", visible=False)
        st.plotly_chart(fig_map_pov, use_container_width=True)




st.subheader("Correlation Between Variables")
corr_df = filtered_df[['premature_death_rate', 'poverty_rate', 'unemployment_rate', 'uninsured_svi']]
fig_corr = px.imshow(
    corr_df.corr(),
    text_auto=True,
    color_continuous_scale='RdBu',
    aspect='auto',
    labels=dict(color="Correlation"),
    title="Correlation Matrix"
)
st.plotly_chart(fig_corr, use_container_width=True)

st.subheader("Socioeconomic Factors vs Premature Death")

tab1, tab2, tab3 = st.tabs(["Poverty Rate", "Unemployment Rate", "Uninsured Rate"])

with tab1:
    fig1 = px.scatter(
        filtered_df,
        x='poverty_rate',
        y='premature_death_rate',
        color='state',
        hover_data=['county', 'population'],
        labels={
            'poverty_rate': 'Poverty Rate (%)',
            'premature_death_rate': 'Premature Death (per 100k)'
        },
        title='Poverty vs Premature Death'
    )
    fig1.update_layout(
        xaxis=dict(tickformat=".0f%", title="Poverty Rate (%)"),
        yaxis=dict(title="Premature Death Count"),
        hovermode='closest'
    )
    st.plotly_chart(fig1, use_container_width=True)

with tab2:
    fig2 = px.scatter(
        filtered_df,
        x='unemployment_rate',
        y='premature_death_rate',
        color='state',
        hover_data=['county', 'population'],
        labels={
            'unemployment_rate': 'Unemployment Rate (%)',
            'premature_death_rate': 'Premature Death (per 100k)'
        },
        title='Unemployment vs Premature Death'
    )
    fig2.update_layout(
        xaxis=dict(tickformat=".0f%", title="Unemployment Rate (%)"),
        yaxis=dict(title="Premature Death Count"),
        hovermode='closest'
    )
    st.plotly_chart(fig2, use_container_width=True)

with tab3:
    fig3 = px.scatter(
        filtered_df,
        x='uninsured_svi',
        y='premature_death_rate',
        color='state',
        hover_data=['county', 'population'],
        labels={
            'uninsured_svi': 'Uninsured Rate (%)',
            'premature_death_rate': 'Premature Death (per 100k)'
        },
        title='Uninsured Population vs Premature Death'
    )
    fig3.update_layout(
        xaxis=dict(tickformat=".0f%", title="Uninsured Rate (%)"),
        yaxis=dict(title="Premature Death Count"),
        hovermode='closest'
    )
    st.plotly_chart(fig3, use_container_width=True)


st.subheader("County Health Rankings")

top_counties = filtered_df.nlargest(10, 'premature_death_pct')[['county', 'state', 'premature_death_pct', 'poverty_rate']]
bottom_counties = filtered_df.nsmallest(10, 'premature_death_pct')[['county', 'state', 'premature_death_pct', 'poverty_rate']]

col1, col2 = st.columns(2)
with col1:
    st.markdown("**Highest Premature Death Rates**")
    st.dataframe(
        top_counties.style.format({
            'premature_death_pct': '{:.3f}%', 
            'poverty_rate': '{:.1f}%'
        }).background_gradient(subset=['premature_death_pct'], cmap='OrRd'),
        height=400,
        column_config={
            "county": "County",
            "state": "State",
            "premature_death_pct": st.column_config.NumberColumn(
                "Premature Death %",
                format="%.3f%%"
            ),
            "poverty_rate": st.column_config.NumberColumn(
                "Poverty Rate",
                format="%.1f%%"
            )
        }
    )

with col2:
    st.markdown("**Lowest Premature Death Rates**")
    st.dataframe(
        bottom_counties.style.format({
            'premature_death_pct': '{:.3f}%',
            'poverty_rate': '{:.1f}%'
        }).background_gradient(subset=['premature_death_pct'], cmap='Blues'),
        height=400,
        column_config={
            "county": "County",
            "state": "State",
            "premature_death_pct": st.column_config.NumberColumn(
                "Premature Death %",
                format="%.3f%%"
            ),
            "poverty_rate": st.column_config.NumberColumn(
                "Poverty Rate",
                format="%.1f%%"
            )
        }
    )

with st.expander("📁 View Raw Data", expanded=False):
    st.dataframe(
        filtered_df.style.format({
            'poverty_rate': '{:.1f}%',
            'unemployment_rate': '{:.1f}%',
            'uninsured_svi': '{:.1f}%',
            'premature_death_rate': '{:,.1f}',
            'premature_death_pct': '{:.3f}%'
        }),
        height=300
    )


st.subheader("Top 10 Most Vulnerable Counties")

df['combined_vulnerability'] = (
    0.6 * (df['poverty_rate'] / df['poverty_rate'].max()) +
    0.4 * (df['premature_death_pct'] / df['premature_death_pct'].max())
)

top_vulnerable = df.sort_values('combined_vulnerability', ascending=False).head(10)


col1, col2 = st.columns(2)

with col1:
    st.markdown("**By Poverty Rate**")
    poverty_rank = df.sort_values('poverty_rate', ascending=False).head(10)
    st.dataframe(
        poverty_rank[['county', 'state', 'poverty_rate', ]]
        .style.format({
            'poverty_rate': '{:.1f}%'
        }).background_gradient(subset=['poverty_rate'], cmap='OrRd'),
        height=400,
        column_config={
            "county": "County",
            "state": "State",
            "poverty_rate": st.column_config.NumberColumn(
                "Poverty Rate",
                format="%.1f%%"
            ),
            
        }
    )



st.subheader("📍 Geographic Distribution of Vulnerable Counties")
vulnerable_counties = df.nlargest(50, 'combined_vulnerability')

fig = px.choropleth(
    vulnerable_counties,
    geojson=geojson,
    locations='fips',
    color='combined_vulnerability',
    hover_name='county',
    hover_data=['state', 'poverty_rate', 'premature_death_rate'],
    color_continuous_scale="OrRd",
    scope="usa",
    labels={'combined_vulnerability': 'Vulnerability Score'},
    title='Top 50 Most Vulnerable Counties',
    basemap_visible=True 
)

fig.update_geos(
    visible=True,  
    showcountries=True,  
    showcoastlines=True,  
    showland=True,  
    landcolor='lightgray', 
    countrycolor='white',  
    coastlinecolor='white',  
    projection_type='albers usa',  
    fitbounds="locations" 
)


fig.update_layout(
    margin={"r":0,"t":40,"l":0,"b":0},
    geo=dict(
        bgcolor='rgba(0,0,0,0)',  
        lakecolor='blue',
        subunitcolor='white'
    )
)

st.plotly_chart(fig, use_container_width=True)


st.markdown("---")
st.markdown("""
**Data Sources**:  
- County Health Rankings (CHR)  
- Social Vulnerability Index (SVI)  
""")
