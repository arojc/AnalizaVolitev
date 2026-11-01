import numpy as np
import pandas as pd

from tkinter import *
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from scipy.stats import gaussian_kde
from rapidfuzz import fuzz
import re

import plotly.graph_objects as go



default_col = "Udelezba-%"
ve = "Volilna_Enota"
vo = "Volilni_Okraj"
id = "ID_Volisca"
volisce = "Volisce"
udelezba = "Udelezba"
lvlv = "volisca"
lvlo = "okraji"

def dot_size(level):

    if level == "volisca":
        dot_size = 1
    elif level == "okraji":
        dot_size = 10

    return dot_size

def dodaj_odstotek(word):
    return word + "-%"

def get_data(df1, party1):

    if dodaj_odstotek(party1) not in df1:
        p1_old = (df1[[vo, default_col]])
        p1_old[default_col] = 0
        print("Not found")
    else:
        p1_old = (
            df1[[vo, dodaj_odstotek(party1)]]
        )
        print("Found")

    p1_old[[dodaj_odstotek(party1)]] *= 100

    return p1_old

def get_data_1(df1, party1, level):

    if dodaj_odstotek(party1) not in df1:
        if level == lvlv:
            # result = (df1[[ve, vo, id, default_col]])
            result = (df1[[ve, vo, id, volisce, default_col]])
        else:
            result = (df1[[ve, vo, default_col]])
        result[default_col] = 0
        result = result.rename(columns={default_col: dodaj_odstotek(party1)})
    elif level == lvlv:
        # result = (df1[[ve, vo, id, dodaj_odstotek(party1)]])
        result = (df1[[ve, vo, id, volisce, dodaj_odstotek(party1)]])
    elif level == lvlo:
        result = (df1[[ve, vo, dodaj_odstotek(party1)]])

    result[[dodaj_odstotek(party1)]] *= 100

    return result

def similarity(s1, s2):
    # normalizacija
    s1 = re.sub(r"\s+", " ", s1.lower()).strip()
    s2 = re.sub(r"\s+", " ", s2.lower()).strip()

    return round(fuzz.token_sort_ratio(s1, s2))

def throw_out_bad_matches(p1, reliability=50):
    print("throw_out_bad_matches - ", end='')
    nofrowsbefore = p1.shape[0]

    p1["similarity"] = p1.apply(
        lambda row: similarity(row["Volisce_before"], row["Volisce_after"]),
        axis=1
    )
    p1 = p1.drop(p1[p1.similarity < reliability].index)

    p1 = p1.drop('similarity', axis=1)
    nofrowsafter = p1.shape[0]
    print(f"{nofrowsbefore - nofrowsafter}")

    return p1

def check_pairing(election1, election2):
    level = "volisca"
    mergeon = get_params_from_level(level)
    print(mergeon)

    df1 = pd.read_csv(f"volitve_{election1}/{level}.csv", on_bad_lines='skip', lineterminator='\n')
    df2 = pd.read_csv(f"volitve_{election2}/{level}.csv", on_bad_lines='skip', lineterminator='\n')


    p1_old = df1[[ve, vo, id, "Volisce"]]
    p1_new = df2[[ve, vo, id, "Volisce"]]

    p1 = p1_old.merge(
        p1_new,
        on=mergeon,
        how="inner",
        suffixes=("_before", "_after")
    )
    # p1["similarity"] = 0

    p1["similarity"] = p1.apply(
        lambda row: similarity(row["Volisce_before"], row["Volisce_after"]),
        axis=1
    )
    p1.sort_values(by=["similarity"], inplace=True)

    p1 = throw_out_bad_matches(p1)

    # print(p1.head())
    print(len(p1))
    print(min(p1["similarity"]))
    print(max(p1["similarity"]))

    p1.to_csv(f"volitve_{election1}/similarity.csv", index=False)



def sheet_to_csv(volitve, shname="Podatki"):
    try:
        df1 = pd.read_excel(f"volitve_{volitve}/izidi.ods", engine="odf", sheet_name=shname)
        df1.to_csv(f"volitve_{volitve}/{shname}.csv")
    except:
        print(f"{shname} not found")

def remove_outliers(xs, ys, n, std=False):
    xs = np.asarray(xs)
    ys = np.asarray(ys)

    # povprečje
    mx = xs.mean()
    my = ys.mean()

    sx = xs.std()
    sy = ys.std()

    if std:
        # standardizirana razdalja
        dist = np.sqrt(
            ((xs - mx) / sx)**2 +
            ((ys - my) / sy)**2
        )
    else:
        dist = np.sqrt(
            (xs - mx)**2 +
            (ys - my)**2
        )

    # # razdalja od povprečja
    # dist = np.sqrt((xs - mx)**2 + (ys - my)**2)

    # indeksi n najbolj oddaljenih
    outliers = np.argsort(dist)[-n:]

    # obdrži ostale
    mask = np.ones(len(xs), dtype=bool)
    mask[outliers] = False

    x_new = xs[mask]
    y_new = ys[mask]

    return x_new, y_new

def reg_slope(xs, ys):
    return np.corrcoef(xs, ys)[0, 1]

def reg_fun_1d(xs, ys):

    slope, intercept = np.polyfit(xs, ys, 1)

    reg_x = np.linspace(xs.min(), xs.max(), 100)
    reg_y = slope * reg_x + intercept

    return reg_x, reg_y

def reg_fun(xs, ys, deg=2):
    x = np.linspace(min(xs), max(xs), len(xs))

    coefs = np.polyfit(xs, ys, deg)

    thef = np.poly1d(coefs)
    y = thef(x)

    return x, y

def get_params_from_level(level):

    mergeon = ["Volilna_Enota", "Volilni_Okraj"]
    if level == "volisca":
        mergeon.append("ID_Volisca")

    return mergeon


def remove_farthest(xs, ys, fraction=0.05):
    xs = np.asarray(xs)
    ys = np.asarray(ys)

    mx = xs.mean()
    my = ys.mean()
    sx = xs.std()
    sy = ys.std()
    # mx = np.median(xs)
    # my = np.median(ys)
    print(f"{mx} - {my}")

    # dist = (np.abs((xs - mx) / sx) +
    #         np.abs((ys - my) / sy)
    #)                                                       # N1
    dist = np.sqrt(
        ((xs - mx) / sx) ** 2 +
        ((ys - my) / sy) ** 2
    )                                                      # N2
    # dist = np.maximum(
    #     np.abs((xs - mx) / sx),
    #     np.abs((ys - my) / sy)
    # )                                                      # N∞

    threshold = np.percentile(dist, 100 * (1 - fraction))
    mask = dist <= threshold

    return xs[mask], ys[mask]

def get_the_points(election1, election2, parties, remfar: float, level="volisca"):

    pall = pd.DataFrame()
    mergeon = get_params_from_level(level)

    df1 = pd.read_csv(f"volitve_{election1}/{level}.csv", on_bad_lines='skip', lineterminator='\n')
    df2 = pd.read_csv(f"volitve_{election2}/{level}.csv", on_bad_lines='skip', lineterminator='\n')

    for party in parties:
        p1_old = get_data_1(df1, party, level).dropna()
        p1_new = get_data_1(df2, party, level).dropna()

        p1 = p1_old.merge(
            p1_new,
            on=mergeon,
            how="inner",
            suffixes=("_before", "_after")
        )

        if level == "volisca":
            p1 = throw_out_bad_matches(p1)

        if pall.empty:
            pall = p1
        else:
            pall = pall.merge(
                p1,
                on=mergeon,
                how="inner"
            )
            # print(pall.head())

    # print(parties)
    # print(pall.columns)

    if len(parties) == 1:
        # xs = (pall.iloc[:, -3]).to_numpy()
        # ys = (pall.iloc[:, -1]).to_numpy()
        xs = (pall[[f"{dodaj_odstotek(parties[0])}_before"]]).to_numpy()
        ys = (pall[[f"{dodaj_odstotek(parties[0])}_after"]]).to_numpy()
    elif len(parties) == 2:
        # xs = (pall.iloc[:, -5] - pall.iloc[:, -7]).to_numpy()
        # ys = (pall.iloc[:, -1] - pall.iloc[:, -3]).to_numpy()
        xs = (pall[f"{dodaj_odstotek(parties[0])}_after"] - pall[f"{dodaj_odstotek(parties[0])}_before"]).to_numpy()
        ys = (pall[f"{dodaj_odstotek(parties[1])}_after"] - pall[f"{dodaj_odstotek(parties[1])}_before"]).to_numpy()
        # print(f"{dodaj_odstotek(parties[1])}_before")


    xs = np.array(xs)
    ys = np.array(ys)

    if remfar > 0:
        xs, ys = remove_farthest(xs, ys, remfar)

    return xs, ys

def plot_party_shift(election1, election2, party1, party2, level="volisca", remfar=0.0, regression=True):

    xs, ys = get_the_points(election1, election2, [party1, party2], remfar, level)

    xy = np.vstack([xs, ys])
    # z = gaussian_kde(xy)(xy)
    # idx = z.argsort()

    plt.figure(figsize=(8, 8))

    plt.scatter(
        xs,
        ys,
        s=dot_size(level),
        alpha=0.6
    )

    # plt.hexbin(xs, ys, gridsize=100, cmap="viridis")

    plt.axhline(0)
    plt.axvline(0)

    if regression:
        reg_x, reg_y = reg_fun(xs, ys, 1)
        plt.plot(reg_x, reg_y, color="red")

    plt.xlabel(f"Sprememba podpore: {party1}")
    plt.ylabel(f"Sprememba podpore: {party2}")

    plt.title(f"Sprememba podpore po okrajih - R={round(reg_slope(xs, ys), 3)}")

    plt.show()




def plot_change_histogram(election1, election2, party, level="okraji"):
    # =========================
    # TUKAJ NALOŽI PODATKE
    # =========================

    df1 = pd.read_csv(f"volitve_{election1}/{level}.csv", on_bad_lines='skip', lineterminator='\n')
    df2 = pd.read_csv(f"volitve_{election2}/{level}.csv", on_bad_lines='skip', lineterminator='\n')

    before = get_data(df1, party).dropna()
    after = get_data(df2, party).dropna()

    # =========================
    # ZDRUŽI PODATKE
    # =========================

    df = before.merge(
        after,
        on=vo,
        how="outer",
        suffixes=("_before", "_after")
    ).fillna(0)

    # =========================
    # SPREMEMBA
    # =========================

    delta = (
        df[f"{dodaj_odstotek(party)}_after"]
        - df[f"{dodaj_odstotek(party)}_before"]
    )

    # =========================
    # HISTOGRAM
    # =========================

    plt.figure(figsize=(8, 5))

    plt.hist(delta, bins=30)

    plt.xlabel("Sprememba podpore (%)")
    plt.ylabel("Število okrajev")

    plt.title("Histogram spremembe podpore")

    plt.axvline(0)

    plt.show()



def plot_change_scatter(election1, election2, party, level="okraji"):

    x, y = get_the_points(election1, election2, [party], 0.0, level)

    # =========================
    # GRAF
    # =========================

    plt.figure(figsize=(8, 8))

    plt.scatter(x, y, s=dot_size(level), alpha=0.7)

    # diagonala brez spremembe
    mn = min(x.min(), y.min())
    mx = max(x.max(), y.max())

    plt.plot([mn, mx], [mn, mx], linestyle=":")

    # reg_x, reg_y = reg_fun(x, y)
    # plt.plot(reg_x, reg_y, color="red")
    # reg_x, reg_y = reg_fun(x, y, 1)
    # plt.plot(reg_x, reg_y, color="orange")

    plt.xlabel("Podpora prej (%)")
    plt.ylabel("Podpora zdaj (%)")

    plt.title(f"Sprememba podpore po okrajih - {party}")

    plt.axis("equal")

    plt.show()

def plot_change_scatter_1(election1, election2, party, level="volisca"):
    # =========================
    # TUKAJ NALOŽI PODATKE
    # =========================

    df1 = pd.read_csv(f"volitve_{election1}/{level}.csv", on_bad_lines='skip', lineterminator='\n')
    df2 = pd.read_csv(f"volitve_{election2}/{level}.csv", on_bad_lines='skip', lineterminator='\n')

    before = get_data_1(df1, party).dropna()
    after = get_data_1(df2, party).dropna()

    # print(before.head())

    df = before.merge(
        after,
        on=["Volilni_Okraj", "ID_Volisca"],
        how="inner",
        suffixes=("_before", "_after")
    ).fillna(0)

    # print(df.head())

    x = df[f"{dodaj_odstotek(party)}_before"]
    y = df[f"{dodaj_odstotek(party)}_after"]

    plt.figure(figsize=(8, 8))

    plt.scatter(x, y, s=1, alpha=0.7)

    # diagonala brez spremembe
    mn = min(x.min(), y.min())
    mx = max(x.max(), y.max())

    plt.plot([mn, mx], [mn, mx], linestyle=":")

    plt.xlabel("Podpora prej (%)")
    plt.ylabel("Podpora zdaj (%)")

    plt.title(f"Sprememba podpore po okrajih - {party}")

    plt.axis("equal")

    plt.show()




def interactive_change_scatter(election1, election2, parties, level="okraji"):
    fig = go.Figure()
    trace_count = 0
    party_traces = []

    # Podatki za vsako stranko
    for party in parties:
        x, y = get_the_points(
            election1, election2, [party], 0.0, level
        )
        print(len(x))

        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float)

        # Odstrani manjkajoče in neveljavne vrednosti
        valid = np.isfinite(x) & np.isfinite(y)
        x, y = x[valid], y[valid]
        print(f"Get the points  {len(x)} - {len(y)}")

        party_traces.append(trace_count)

        fig.add_trace(go.Scatter(
            x=x,
            y=y,
            mode="markers",
            name=party,
            visible=(len(party_traces) == 1),
            marker=dict(size=8, opacity=0.7),
            text=[party] * len(x),
            hovertemplate=(
                "Podpora prej: %{x:.2f}%<br>"
                "Podpora zdaj: %{y:.2f}%"
                "<extra>%{text}</extra>"
            ),
        ))

        trace_count += 1

    # Diagonala: podpora se ni spremenila
    fig.add_trace(go.Scatter(
        x=[0, 1],
        y=[0, 1],
        mode="lines",
        name="Brez spremembe",
        line=dict(dash="dot", color="gray"),
        visible=True,
        hoverinfo="skip",
    ))

    # Spustni seznam za izbiro stranke
    buttons = []

    for selected_index, party in enumerate(parties):
        visibility = [
            i == selected_index for i in range(len(parties))
        ]
        visibility.append(True)  # Diagonala ostane vidna

        # Podatki iz sledi izbrane stranke
        x = np.asarray(fig.data[selected_index].x, dtype=float)
        y = np.asarray(fig.data[selected_index].y, dtype=float)

        max_value = max(
            np.max(x) if len(x) else 0,
            np.max(y) if len(y) else 0,
        )

        axis_max = max_value * 1.05

        buttons.append(dict(
            label=party,
            method="update",
            args=[
                {"visible": visibility},
                {
                    "title": f"Sprememba podpore – {party}",
                    "xaxis.range": [0, axis_max],
                    "yaxis.range": [0, axis_max],
                },
            ],
        ))

    fig.update_layout(
        title="Sprememba podpore",
        xaxis_title="Podpora prej (%)",
        yaxis_title="Podpora zdaj (%)",
        updatemenus=[dict(
            buttons=buttons,
            direction="down",
            x=0,
            y=1.15,
            xanchor="left",
            yanchor="top",
        )],
        template="plotly_white",
        width=850,
        height=750,
    )

    # fig.update_xaxes(range=[0, 1], constrain="domain")
    # fig.update_yaxes(range=[0, 1], scaleanchor="x", scaleratio=1)

    # Največja vrednost med vsemi podatki na obeh oseh
    all_values = []

    for party in parties:
        x, y = get_the_points(
            election1, election2, [party], 0.0, level
        )

        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float)

        all_values.extend(x[np.isfinite(x)].tolist())
        all_values.extend(y[np.isfinite(y)].tolist())

    max_value = max(all_values, default=0)

    # Zaokroži zgornjo mejo navzgor na naslednjih 5 odstotnih točk
    axis_max = max_value * 1.05

    fig.update_xaxes(range=[0, axis_max], constrain="domain")
    fig.update_yaxes(range=[0, axis_max], scaleanchor="x", scaleratio=1)

    # Diagonala naj se konča pri novi zgornji meji
    fig.data[-1].x = [0, axis_max]
    fig.data[-1].y = [0, axis_max]

    fig.show()





# =========================
# IZVRŠLJIVA KODA
# =========================

interactive_change_scatter(
    "2022_dz",
    "2026_dz",
    ["SVOBODA", "SDS", "SD", "NSI", "RESNICA", "LEVICA"],
    level="okraji"
)

# plot_change_histogram(
#     "2022_dz",
#     "2026_dz",
#     "LEVICA",
#     "volisca"
# )

# plot_change_scatter(
#     "2022_dz",
#     "2026_dz",
#     "SD",
#     "okraji"
# )

# plot_party_shift("2022_dz", "2026_dz", "SVOBODA", "DEMOKRATI", "volisca", 0.01, True)

# def create_csvs_from_odts():
#     for volitve in ("2018_dz", "2019_e", "2022_dz", "2022_p", "2024_e", "2025_r", "2026_dz"):
#         for level in ("okraji", "volisca"):
#             print(f"{volitve} - {level}")
#             sheet_to_csv(volitve, shname=level)
# create_csvs_from_odts()

# sheet_to_csv("2026_dz", shname="volisca")

# check_pairing(
#     "2026_dz",
#     "2022_dz"
# )

