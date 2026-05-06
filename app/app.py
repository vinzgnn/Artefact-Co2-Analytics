import streamlit as st
import pandas as pd
import plotly.express as px
import time

# ---------------------------------------------------------------------------
# CHARGEMENT DES DONNÉES
# st.spinner affiche une animation pendant le chargement
# ---------------------------------------------------------------------------
with st.spinner("Chargement des données..."):
    # Lecture du fichier CSV des émissions de CO2
    co2_df = pd.read_csv("data/CO2_per_capita.csv", sep=None, engine="python")
    
    # Lecture du fichier CSV des données géographiques (continents)
    geo_df = pd.read_csv("data/geo_data.csv", sep=None, engine="python")
    
    # On garde uniquement les deux colonnes utiles du fichier geo
    geo_df = geo_df[["Three_Letter_Country_Code", "Continent_Name"]]
    
    # Jointure entre les deux dataframes sur le code pays (ex: FRA, USA...)
    # how="left" : on garde tous les pays du co2_df même sans correspondance dans geo_df
    co2_df_to_plot = co2_df.merge(geo_df, left_on="Country Code", right_on="Three_Letter_Country_Code", how="left")

# ---------------------------------------------------------------------------
# TITRE PRINCIPAL
# ---------------------------------------------------------------------------
st.title("🌍 Émissions de CO2 par habitant")

# ---------------------------------------------------------------------------
# SIDEBAR — panneau latéral avec tous les contrôles utilisateur
# st.sidebar.xxx place l'élément dans la barre latérale gauche
# ---------------------------------------------------------------------------
st.sidebar.header("⚙️ Filtres")

# Slider double : permet de sélectionner une plage d'années
# value=(1950, 2010) définit les valeurs par défaut
start_year, end_year = st.sidebar.slider("Période", min_value=1950, max_value=2010, value=(1950, 2010))

# Selectbox : liste déroulante pour choisir le nombre de pays à afficher
top_n = st.sidebar.selectbox("Nombre de pays à afficher", [3, 5, 10, 20, 30])

# Selectbox : filtre par continent
# On récupère la liste unique des continents + "Tous" en première option
continents = ["Tous"] + sorted(co2_df_to_plot["Continent_Name"].dropna().unique().tolist())
continent_filter = st.sidebar.selectbox("Filtrer par continent", continents)

# Bouton dans la sidebar — déclenche l'animation ballons au clic
if st.sidebar.button("🎉 Click me"):
    st.balloons()

# ---------------------------------------------------------------------------
# FILTRAGE PAR CONTINENT
# Si "Tous" est sélectionné, on garde le dataframe complet
# Sinon on filtre sur le continent choisi
# ---------------------------------------------------------------------------
df_filtered = co2_df_to_plot.copy()
if continent_filter != "Tous":
    df_filtered = df_filtered[df_filtered["Continent_Name"] == continent_filter]

# ---------------------------------------------------------------------------
# EXPANDER — bloc rétractable pour ne pas encombrer la page
# L'utilisateur peut cliquer pour afficher ou masquer les données brutes
# ---------------------------------------------------------------------------
with st.expander("📋 Voir les données brutes"):
    st.dataframe(df_filtered)
    
    # Conversion du dataframe en CSV encodé en UTF-8 pour le téléchargement
    csv = df_filtered.to_csv(index=False).encode("utf-8")
    
    # Bouton de téléchargement — génère un fichier CSV téléchargeable
    st.download_button("⬇️ Télécharger les données", csv, "co2_data.csv", "text/csv")

# ---------------------------------------------------------------------------
# MÉTRIQUES CLÉS
# st.metric affiche une valeur mise en avant avec un label
# st.columns(3) crée 3 colonnes côte à côte
# ---------------------------------------------------------------------------
st.subheader("📊 Indicateurs clés")

# Filtrage sur la période sélectionnée
df_period = df_filtered[(df_filtered["Year"] >= start_year) & (df_filtered["Year"] <= end_year)]

# Moyenne des émissions par pays sur la période
df_mean = (
    df_period.groupby("Country Name")["CO2 Per Capita (metric tons)"]
    .mean()
    .reset_index()
)

# Création de 3 colonnes pour afficher les métriques côte à côte
col1, col2, col3 = st.columns(3)

if not df_mean.empty:
    # Pays avec la valeur maximale
    top_country = df_mean.loc[df_mean["CO2 Per Capita (metric tons)"].idxmax(), "Country Name"]
    top_value = df_mean["CO2 Per Capita (metric tons)"].max()
    world_mean = df_mean["CO2 Per Capita (metric tons)"].mean()
    
    # Affichage dans chaque colonne
    col1.metric("🏆 Pays le plus émetteur", top_country)
    col2.metric("📈 Émissions max", f"{top_value:.2f} t/hab")
    col3.metric("🌐 Moyenne mondiale", f"{world_mean:.2f} t/hab")

# ---------------------------------------------------------------------------
# ONGLETS — st.tabs crée des onglets navigables
# Chaque "with tab" définit le contenu de l'onglet correspondant
# ---------------------------------------------------------------------------
tab1, tab2, tab3 = st.tabs(["📊 Classement", "🗺️ Cartes", "📈 Évolution"])

# ---------------------------------------------------------------------------
# ONGLET 1 — Bar chart du classement des pays
# ---------------------------------------------------------------------------
with tab1:
    st.subheader(f"Top {top_n} émetteurs ({start_year}–{end_year})")

    # Fonction qui génère le bar chart
    # Prend en paramètre le dataframe, les années et le nombre de pays
    def top_n_emitters(df, start_year, end_year, nb_displayed):
        # Filtre sur la période
        df_f = df[(df["Year"] >= start_year) & (df["Year"] <= end_year)]
        
        # Moyenne par pays et continent
        df_m = (
            df_f.groupby(["Country Name", "Continent_Name"])["CO2 Per Capita (metric tons)"]
            .mean()
            .reset_index()
        )
        
        # Tri décroissant et sélection du top n
        df_top = df_m.sort_values("CO2 Per Capita (metric tons)", ascending=False).head(nb_displayed)
        
        # Création du bar chart avec couleur par continent
        fig = px.bar(
            df_top,
            x="Country Name",
            y="CO2 Per Capita (metric tons)",
            color="Continent_Name",
            labels={
                "Country Name": "Pays",
                "CO2 Per Capita (metric tons)": "CO2 par habitant (tonnes)",
                "Continent_Name": "Continent"
            },
            title=f"Top {nb_displayed} émetteurs de CO2 par habitant ({start_year}–{end_year})"
            
        )
        return fig
    st.caption("💡 Les pays affichés sont ceux avec les émissions moyennes les plus élevées sur la période sélectionnée, toutes régions confondues.")

    with st.spinner("Génération du classement..."):
        # use_container_width=True : le graphique prend toute la largeur disponible
        st.plotly_chart(top_n_emitters(df_filtered, start_year, end_year, top_n), use_container_width=True)

# ---------------------------------------------------------------------------
# ONGLET 2 — Cartes mondiales
# ---------------------------------------------------------------------------
with tab2:
    with st.spinner("Génération des cartes..."):
        
        # Carte à bulles — taille proportionnelle aux émissions
        st.subheader(f"Carte par bulles — {end_year}")
        fig_map = px.scatter_geo(
            # Filtre sur l'année de fin et suppression des NaN
            df_filtered[df_filtered["Year"] == end_year].dropna(subset=["CO2 Per Capita (metric tons)"]),
            locations="Country Code",       # code ISO 3 lettres pour positionner le pays
            size="CO2 Per Capita (metric tons)",  # taille de la bulle
            color="Continent_Name",         # couleur par continent
            hover_name="Country Name",      # nom affiché au survol
            projection="natural earth",     # style de projection de la carte
            labels={
                "Continent_Name": "Continent",
                "CO2 Per Capita (metric tons)": "CO2 par habitant (tonnes)"
            },
            title=f"Émissions de CO2 par habitant — {end_year}"
        )
        st.plotly_chart(fig_map, use_container_width=True)

        # Carte choroplèthe — pays colorés selon leurs émissions
        st.subheader(f"Carte choroplèthe — {end_year}")
        fig_choro = px.choropleth(
            df_filtered[df_filtered["Year"] == end_year].dropna(subset=["CO2 Per Capita (metric tons)"]),
            locations="Country Code",
            color="CO2 Per Capita (metric tons)",  # intensité de couleur selon les émissions
            hover_name="Country Name",
            color_continuous_scale="Reds",  # dégradé de couleur du blanc au rouge
            labels={"CO2 Per Capita (metric tons)": "CO2 par habitant (tonnes)"},
            title=f"Carte choroplèthe — CO2 par habitant en {end_year}"
        )
        st.plotly_chart(fig_choro, use_container_width=True)

# ---------------------------------------------------------------------------
# ONGLET 3 — Évolution temporelle d'un pays
# ---------------------------------------------------------------------------
with tab3:
    st.subheader("📈 Évolution d'un pays")
    
    # Liste déroulante pour choisir un pays
    pays_liste = sorted(df_filtered["Country Name"].dropna().unique().tolist())
    pays_choisi = st.selectbox("Choisir un pays", pays_liste)

    # Filtre sur le pays choisi
    df_pays = df_filtered[df_filtered["Country Name"] == pays_choisi].dropna(subset=["CO2 Per Capita (metric tons)"])
    
    # Line chart — évolution année par année
    fig_line = px.line(
        df_pays,
        x="Year",
        y="CO2 Per Capita (metric tons)",
        labels={
            "Year": "Année",
            "CO2 Per Capita (metric tons)": "CO2 par habitant (tonnes)"
        },
        title=f"Évolution des émissions de CO2 par habitant — {pays_choisi}",
        markers=True  # affiche un point à chaque année
    )
    st.plotly_chart(fig_line, use_container_width=True)