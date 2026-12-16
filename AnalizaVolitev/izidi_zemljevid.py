import geopandas as gpd
import pandas as pd
import matplotlib.pyplot as plt

import plotly.graph_objects as go
import json

import numpy as np


import ipywidgets as widgets
from IPython.display import display

# =========================
# 1. NALOŽI PODATKE
# =========================

path_okraji = "zemljevidi/volilni_okraji.json"
path_okraji_1 = "zemljevidi/volilni_okraji.json"
path_enote = "zemljevidi/volilne_enote.json"
stolpec_okraj = "Volilni_Okraj"

def draw_units(ax, color="white"):

    # narisi meje volilnih enot (čez)
    enote = gpd.read_file(path_enote)
    enote = enote.to_crs(epsg=4326)
    enote.boundary.plot(
        ax=ax,
        linewidth=1,
        edgecolor=color
    )

def draw_districts(ax, color="white", povecaj=True):

    # narisi meje volilnih enot (čez)
    if povecaj:
        okraji = gpd.read_file(path_okraji)
    else:
        okraji = gpd.read_file(path_okraji_1)
    okraji = okraji.to_crs(epsg=4326)
    okraji.boundary.plot(
        ax=ax,
        linewidth=0.2,
        edgecolor=color
    )

def posrafiraj(ax, volitve, stranka="Svoboda"):

    okraji = gpd.read_file(path_okraji)
    try:
        mandati = pd.read_excel(f"volitve_{volitve}/mandati.ods", sheet_name=stranka)
    except :
        print()
        return

    df = pd.read_csv(f"volitve_{volitve}/okraji.csv", on_bad_lines='skip', lineterminator='\n')

    okraji_id = "NAZIV"
    # rez_id = stolpec_okraj
    rez_id = "Volilni_Okraj_Ime"

    gdf = okraji.merge(df, left_on=okraji_id, right_on=rez_id)
    gdf = gdf.merge(mandati, left_on=okraji_id, right_on="Okraj")

    gdf = gdf.to_crs(epsg=4326)

    gdf.plot(
        ax=ax,
        linewidth=1,
        edgecolor="black",
        hatch="..",
        facecolor="none"
    )

def draw_map(volitve, podatek_za_prikaz="Odstotek udeležbe", trim_range=True, posrafiram=False):

    okraji = gpd.read_file(path_okraji)

    df = pd.read_csv(f"{volitve}/okraji.csv", on_bad_lines='skip', lineterminator='\n')
    print(df.columns)
    print(podatek_za_prikaz)

    # >>> TU PRILAGODI IMENA <<<
    # okraji_id = "NAZIV"
    # rez_id = stolpec_okraj
    okraji_id = "NAZIV"
    rez_id = "Volilni_Okraj_Ime"
    value_col = podatek_za_prikaz   # npr. % glasov

    gdf = okraji.merge(df, left_on=okraji_id, right_on=rez_id)

    gdf = gdf.to_crs(epsg=4326)

    if trim_range:
        vmin=gdf[value_col].min()
        vmax=gdf[value_col].max()
    else:
        vmin=0
        vmax=1

    fig, ax = plt.subplots(figsize=(10, 10))

    # narisi okraje (barvani)
    gdf.plot(
        column=value_col,
        cmap="YlGn",
        linewidth=0.2,
        edgecolor="white",
        legend=True,
        vmin=vmin,
        vmax=vmax,
        ax=ax
    )

    if(posrafiram):
        posrafiraj(ax, volitve, podatek_za_prikaz.split('-')[0])

    draw_districts(ax, "black")
    draw_units(ax, "black")

    ax.set_title("Volilni rezultati po okrajih (%)")
    ax.axis("off")

    plt.show()

def samo_ime(stranka):
    return stranka.split('-')[0]




def draw_map_interactive(leto, stranke, trim_range=False):

    okraji = gpd.read_file(path_okraji)

    df = pd.read_csv(
        f"{leto}/okraji.csv",
        on_bad_lines="skip",
        lineterminator="\n"
    )

    gdf = okraji.merge(
        df,
        left_on="NAZIV",
        right_on="Volilni_Okraj_Ime",
        how="inner"
    )

    gdf = gdf.to_crs(epsg=4326).reset_index(drop=True)

    # Enolični ID vsakega okraja
    gdf["map_id"] = gdf.index.astype(str)

    # GeoJSON
    gdf['DATUM_SYS'] = gdf['DATUM_SYS'].astype(str)
    geojson = json.loads(gdf.to_json())

    # Podatki prve stranke
    prva_stranka = stranke[0]

    vrednosti = pd.to_numeric(
        gdf[prva_stranka], errors="coerce"
    ).to_numpy()

    vmax = (
        np.nanmax(vrednosti)
        if trim_range else 1
    )

    fig = go.Figure()

    fig.add_trace(go.Choroplethmap(
        geojson=geojson,
        locations=gdf["map_id"],
        featureidkey="properties.map_id",
        z=vrednosti,
        zmin=0,
        zmax=vmax,
        colorscale="YlGn",
        marker_opacity=0.8,
        marker_line_color="white",
        marker_line_width=0.5,
        colorbar=dict(
            title="Podpora",
            tickformat=".0%",
            x=1.02,
            xanchor="left",
            y=0.5,
            yanchor="middle",
            len=0.8
        ),
        customdata=gdf["NAZIV"],
        hovertemplate=(
            "Okraj: %{customdata}<br>"
            "Podpora: %{z:.2%}"
            "<extra></extra>"
        )
    ))

    # Izbirnik strank
    buttons = []

    for stranka in stranke:

        vrednosti = pd.to_numeric(
            gdf[stranka], errors="coerce"
        ).to_numpy()

        veljavne = vrednosti[np.isfinite(vrednosti)]

        vmax = (
            np.max(veljavne)
            if trim_range and len(veljavne) else 1
        )

        buttons.append(dict(
            label=stranka,
            method="update",
            args=[
                {"z": [vrednosti], "zmax": [vmax]},
                {"title.text": f"Volilni rezultati – {samo_ime(stranka)}"}
            ]
        ))

    center_geom = gdf.to_crs(epsg=3794).geometry.union_all().centroid
    center_geom = gpd.GeoSeries([center_geom], crs=3794).to_crs(epsg=4326).iloc[0]

    fig.update_layout(
        title=dict(
            text=f"Volilni rezultati – {samo_ime(prva_stranka)}",
            x=0.5,
            xanchor="center",
            y=0.98,
            yanchor="top"
        ),
        map=dict(
            style="white-bg",
            bearing=0,
            pitch=0,
            center=dict(lat=center_geom.y, lon=center_geom.x),
            zoom=7.8
        ),
        updatemenus=[
            dict(
                buttons=buttons,
                direction="down",
                showactive=True,
                x=0.01,
                xanchor="left",
                y=1.02,
                yanchor="top",
                active=0,
                bgcolor="white",
                bordercolor="gray",
                borderwidth=1
            )
        ],
        width=1300,
        height=900,
        margin=dict(l=10, r=100, t=10, b=10)
    )

    fig.show()




def draw_dots():

    # GeoJSON s točkami
    points = gpd.read_file("zemljevidi/tocke.geojson")
    mandati = pd.read_excel(f"volitve_2026/mandati_2026.ods", sheet_name="SDS")

    # ODS rezultati
    df = pd.read_excel("volitve_2026/izidi_2026.ods", engine="odf")

    # # >>> PRILAGODI <<<
    points_id = "name"  # ID v GeoJSON
    rez_id = "Volilni Okraj"  # ID v ODS
    value_col = "Odstotek udeležbe"  # vrednost (0–100)
    gdf = points.merge(df, left_on=points_id, right_on=rez_id)
    gdf = gdf.merge(mandati, left_on=points_id, right_on="Okraj")

    gdf = gdf.to_crs(epsg=4326)

    fig, ax = plt.subplots(figsize=(10, 10))

    gdf.plot(
        column=value_col,
        cmap="viridis",
        markersize=70,
        legend=True,
        vmin=0,
        vmax=1,
        ax=ax
    )

    ax.set_title("Rezultati po točkah (%)")
    ax.axis("off")

    draw_districts(ax)
    draw_units(ax)

    plt.show()


# elections = ["2022_dz", "2026_dz"]
# parties = ["SDS", "SVOBODA", "SD", "NSI", "LEVICA"]
# widgets.interact(
#     draw_map,
#     leto="2022_dz",
#     podatek_za_prikaz=parties,
#     trim_range=parties,
#     posrafiram=parties
# )

# draw_map("2026_dz", "DEMOKRATI-%", True, True)
# draw_dots()
# posrafiraj()


stranke_22 = ["SVOBODA-%", "SDS-%", "SD-%", "NSI-%", "LEVICA-%", "LMŠ-%", "POVEŽIMO-%"]
stranke_26 = ["SVOBODA-%", "SDS-%", "SD-%", "NSI-%", "LEVICA-%", "DEMOKRATI-%"]

import plotly
print(plotly.__version__)

draw_map_interactive("volitve_2026_dz", stranke_26, True)





