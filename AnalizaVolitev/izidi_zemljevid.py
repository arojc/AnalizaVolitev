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

def barvna_lestvica(referendum, povprecje=False, drzava=0.5):
    if referendum:
        if povprecje:
            barvna_lestvica = [
                [0.0, "#800000"],  # 0 % – izrazito proti
                [drzava, "#e0e0e0"],  # 50 % – nevtralno
                [1.0, "#008000"]  # 100 % – izrazito za
            ]
        else:
            barvna_lestvica = [
                [0.0, "#800000"],  # 0 % – izrazito proti
                # [0.25, "#c08080"],  # 25 % – svetlo rdeča
                [0.5, "#e0e0e0"],  # 50 % – nevtralno
                # [0.75, "#80c080"],  # 75 % – svetlo zelena
                [1.0, "#008000"]  # 100 % – izrazito za
            ]
    else:
        barvna_lestvica = "YlGn"

    return barvna_lestvica

def get_buttons_for_parties(stranke, gdf, trim_range, name, referendum, one_issue_referendum):

    # Gumbi za izbiro stranke
    buttons = []

    if one_issue_referendum:
        buttons = None

    else:

        for stranka in stranke:

            vrednosti = pd.to_numeric(
                gdf[stranka], errors="coerce"
            ).to_numpy()

            veljavne = vrednosti[np.isfinite(vrednosti)]

            vmax = (
                np.max(veljavne)
                if trim_range and len(veljavne)
                else 1
            )

            buttons.append(dict(
                label=stranka,
                method="update",
                args=[
                    {
                        "z": [vrednosti] * 4
                    },
                    {
                        "title.text":
                            f"{get_title(name, referendum)}",
                        "coloraxis.cmax": vmax
                    }
                ]
            ))

    return buttons

def get_buttons_for_colorscale(vrednosti, referendum:bool, drzavni_izid:float):

    if not referendum:
        buttons = None
    else:
        buttons = [
            dict(
                label="Meja 50 %",
                method="update",
                args=[
                    {"z": [vrednosti] * 4},
                    {
                        "coloraxis.cmin": 0,
                        "coloraxis.cmax": 1,
                        "coloraxis.colorscale": barvna_lestvica(referendum, False, drzavni_izid)
                    }
                ]
            ),
            dict(
                label="Meja državno povprečje",
                method="update",
                args=[
                    {"z": [
                              vrednosti
                          ] * 4},
                    {
                        "coloraxis.cmin": 0,
                        "coloraxis.cmax": 1,
                        "coloraxis.colorscale": barvna_lestvica(referendum, True, drzavni_izid)
                    }
                ]
            )
        ]

    return buttons

def get_title(name:str, referendum=False):

    if referendum:
        df = pd.read_csv(
            "splosni_podatki/splosni_podatki.csv",
            on_bad_lines="skip",
            lineterminator="\n"
        )
        df = df.set_index("id")
        title = df.loc[name, "ime"]
    else:
        title = f"Državnozborske volitve {name.split("_")[1]}"

    return title

def get_zoomed_areas():

    # Koordinate in povečave posameznih območij
    obmocja = {
        "Maribor": {
            "lon_min": 15.57, "lon_max": 15.71,
            "lat_min": 46.50, "lat_max": 46.60,
            "zoom": 10.3,
            "subplot": "map2"
        },
        "Ljubljana": {
            "lon_min": 14.45, "lon_max": 14.60,
            "lat_min": 46.00, "lat_max": 46.12,
            "zoom": 9.5,
            "subplot": "map3"
        },
        "Obala": {
            "lon_min": 13.55, "lon_max": 13.90,
            "lat_min": 45.48, "lat_max": 45.60,
            "zoom": 9,
            "subplot": "map4"
        }
    }
    return obmocja

def get_drzavni_izid(df, referendum, one_issue_referendum):

    if one_issue_referendum:
        drzavni_izid = float(df.iloc[0]["ZA-%"])
    elif referendum:
        drzavni_izid = 0.5
    else:
        drzavni_izid = 0

    return drzavni_izid





def draw_map_interactive(leto, stranke, trim_range=False, referendum=False, povprecje=False):

    # Enote
    enote = gpd.read_file(path_enote)
    enote = enote.to_crs(epsg=4326).reset_index(drop=True)

    # Okraji
    okraji = gpd.read_file(path_okraji)

    df = pd.read_csv(
        f"{leto}/okraji.csv",
        on_bad_lines="skip",
        lineterminator="\n"
    )

    one_issue_referendum = referendum and (len(stranke) < 2)

    drzavni_izid = get_drzavni_izid(df, referendum, one_issue_referendum)

    gdf = okraji.merge(
        df,
        left_on="NAZIV",
        right_on="Volilni_Okraj_Ime",
        how="inner"
    )

    gdf = gdf.to_crs(epsg=4326).reset_index(drop=True)
    gdf["map_id"] = gdf.index.astype(str)

    # GeoJSON
    gdf['DATUM_SYS'] = gdf['DATUM_SYS'].astype(str)
    geojson = json.loads(gdf.to_json())

    # Središče Slovenije
    center_geom = (
        gdf.to_crs(epsg=3794)
        .geometry.union_all()
        .centroid
    )

    center_geom = gpd.GeoSeries(
        [center_geom], crs=3794
    ).to_crs(epsg=4326).iloc[0]

    obmocja = get_zoomed_areas()

    # Začetna stranka
    prva_stranka = stranke[0]
    # first_vmax = 1.0

    vrednosti = pd.to_numeric(
        gdf[prva_stranka], errors="coerce"
    ).to_numpy()

    veljavne = vrednosti[np.isfinite(vrednosti)]

    first_vmax = (
        np.max(veljavne)
        if trim_range and len(veljavne)
        else 1
    )

    fig = go.Figure()

    # Nastavitve za vse štiri zemljevide
    zemljevidi = [
        {
            "subplot": "map",
            "center": {
                "lat": center_geom.y,
                "lon": center_geom.x
            },
            "zoom": 7.8
        }
    ]

    for ime, obmocje in obmocja.items():
        zemljevidi.append({
            "subplot": obmocje["subplot"],
            "center": {
                "lat": (
                    obmocje["lat_min"] +
                    obmocje["lat_max"]
                ) / 2,
                "lon": (
                    obmocje["lon_min"] +
                    obmocje["lon_max"]
                ) / 2
            },
            "zoom": obmocje["zoom"]
        })

    #Enote
    for geom in enote.geometry:
        if geom.geom_type == "Polygon":
            poligoni = [geom]
        elif geom.geom_type == "MultiPolygon":
            poligoni = list(geom.geoms)
        else:
            continue

        for poligon in poligoni:
            x, y = poligon.exterior.xy

            for subplot_name in ["map", "map2", "map3", "map4"]:
                fig.add_trace(go.Scattermap(
                    lon=list(x),
                    lat=list(y),
                    mode="lines",
                    line=dict(color="white", width=2),
                    hoverinfo="skip",
                    subplot=subplot_name,
                    showlegend=False,
                ))

    # Območja povečav na glavnem zemljevidu
    for ime, obmocje in obmocja.items():
        fig.add_trace(
            go.Scattermap(
                lon=[
                    obmocje["lon_min"],
                    obmocje["lon_max"],
                    obmocje["lon_max"],
                    obmocje["lon_min"],
                    obmocje["lon_min"]
                ],
                lat=[
                    obmocje["lat_min"],
                    obmocje["lat_min"],
                    obmocje["lat_max"],
                    obmocje["lat_max"],
                    obmocje["lat_min"]
                ],
                mode="lines",
                line=dict(color="black", width=2),
                subplot="map",
                name=f"Povečava: {ime}",
                hoverinfo="name",
                showlegend=False,
            )
        )


    # Dodamo štiri enake tematske zemljevide
    for i, zemljevid in enumerate(zemljevidi):

        fig.add_trace(
            go.Choroplethmap(
                geojson=geojson,
                locations=gdf["map_id"],
                featureidkey="properties.map_id",
                z=vrednosti,
                customdata=gdf["NAZIV"],
                subplot=zemljevid["subplot"],
                coloraxis="coloraxis",
                marker=dict(
                    opacity=0.8,
                    line=dict(
                        color="white",
                        width=0.5
                    )
                ),
                hovertemplate=(
                    "%{customdata} - %{z:.2%}"
                    "<extra></extra>"
                )
            )
        )

    # Gumbi za izbiro stranke
    buttons_parties = get_buttons_for_parties(stranke, gdf, trim_range, leto, referendum, one_issue_referendum)

    buttons_colorscale = get_buttons_for_colorscale(vrednosti, one_issue_referendum, drzavni_izid)


    # Postavitev zemljevidov
    fig.update_layout(

        title=dict(
            text=get_title(leto, referendum),
            x=0.5,
            xanchor="center",
            y=0.98,
            yanchor="top"
        ),

        # Glavni zemljevid Slovenije
        map=dict(
            style="white-bg",
            center=zemljevidi[0]["center"],
            zoom=zemljevidi[0]["zoom"],
            bearing=0,
            pitch=0,
            domain=dict(
                x=[0.00, 0.70],
                y=[0.05, 0.94]
            ),
        ),

        # Maribor
        map2=dict(
            style="white-bg",
            center=zemljevidi[1]["center"],
            zoom=zemljevidi[1]["zoom"],
            bearing=0,
            pitch=0,
            domain=dict(
                x=[0.70, 0.94],
                y=[0.70, 0.94]
            ),
        ),

        # Obala
        map3=dict(
            style="white-bg",
            center=zemljevidi[2]["center"],
            zoom=zemljevidi[2]["zoom"],
            bearing=0,
            pitch=0,
            domain=dict(
                x=[0.70, 0.94],
                y=[0.385, 0.625]
            ),
        ),

        # Ljubljana
        map4=dict(
            style="white-bg",
            center=zemljevidi[3]["center"],
            zoom=zemljevidi[3]["zoom"],
            bearing=0,
            pitch=0,
            domain=dict(
                x=[0.70, 0.94],
                y=[0.07, 0.31]
            ),
        ),

        # Skupna barvna lestvica
        coloraxis=dict(
            colorscale=barvna_lestvica(referendum, povprecje, drzavni_izid),
            cmin=0,
            cmax=first_vmax,
            colorbar=dict(
                title="Podpora",
                tickformat=".0%",
                x=1.0,
                xanchor="left",
                y=0.5,
                len=0.8
            )
        ),

        # Naslovi povečav
        annotations=[
            dict(
                text="<b>Maribor</b>",
                x=0.82, y=0.965,
                xref="paper", yref="paper",
                showarrow=False
            ),
            dict(
                text="<b>Ljubljana</b>",
                x=0.82, y=0.65,
                xref="paper", yref="paper",
                showarrow=False
            ),
            dict(
                text="<b>Obala</b>",
                x=0.82, y=0.335,
                xref="paper", yref="paper",
                showarrow=False
            )
        ],

        updatemenus=[
            dict(
                buttons=buttons_parties,
                direction="down",
                showactive=True,
                x=0.01,
                xanchor="left",
                y=1.04,
                yanchor="top",
                active=0,
                bgcolor="white",
                bordercolor="gray",
                borderwidth=1
            ),

            dict(
                buttons=buttons_colorscale,
                direction="down",
                x=0.01,
                y=1.04
            )
        ],

        width=1800,
        height=900,

        margin=dict(
            l=0,
            r=120,
            t=100,
            b=0
        )
    )

    fig.show(config={
        "scrollZoom": False,
        "doubleClick": False,
        "staticPlot": False,
        "displayModeBar": False
    })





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


stranke_22 = ["SVOBODA-%", "SDS-%", "SD-%", "NSI-%", "LEVICA-%", "LMŠ-%", "POVEŽIMO-%", "RESNICA-%"]
stranke_26 = ["SVOBODA-%", "SDS-%", "SD-%", "NSI-%", "LEVICA-%", "DEMOKRATI-%", "RESNICA-%"]
referendum_26_4 = ["Udelezba-%", "Preiskava_ZA-%", "RTV_ZA-%", "Tujci_ZA-%", "Socialna_ZA-%", "Deljeni_glasovi-%"]
referendum_26_iz = ["ZA-%"]

import plotly
print(plotly.__version__)

# draw_map_interactive("volitve_2026_dz", stranke_26, True)
# draw_map_interactive("volitve_2026_r_2", referendum_26_iz, False, True, povprecje=False)
draw_map_interactive("volitve_2026_r_1", referendum_26_4, False, True, povprecje=False)





