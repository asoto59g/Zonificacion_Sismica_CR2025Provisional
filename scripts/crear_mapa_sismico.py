import unicodedata
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Polygon
from openpyxl import load_workbook
from rapidfuzz.fuzz import ratio


BASE = Path(__file__).resolve().parent
DISTRICTS_FILE = BASE / "Distritos2025.geojson"
TABLE_FILE = BASE / "Tabla_203_1_1_Zonificacion_Sismica_Costa_Rica.xlsx"

ZONES = ["Z1", "Z2", "Z3", "Z4", "Z5"]
COLORS = {
    "Z1": "#55B948",
    "Z2": "#FFF200",
    "Z3": "#F7941D",
    "Z4": "#EF4136",
    "Z5": "#8B1A1A",
    "Sin dato": "#BDBDBD",
}


def skeleton(value):
    value = "" if value is None else str(value).replace("\ufffd", "")
    value = unicodedata.normalize("NFD", value)
    value = "".join(ch for ch in value if unicodedata.category(ch) != "Mn")
    return "".join(ch.lower() for ch in value if ch.isalnum())


def best_match(query, candidates):
    query_key = skeleton(query)
    matches = [(ratio(query_key, skeleton(candidate)), candidate) for candidate in candidates]
    return max(matches, default=(0, None))


def load_zone_assignments():
    districts = gpd.read_file(DISTRICTS_FILE)
    names = districts[["Nomb_ugep", "Nomb_ugec", "Nomb_uged"]].drop_duplicates()
    district_names = set(map(tuple, names.itertuples(index=False, name=None)))

    provinces = sorted({province for province, _, _ in district_names})
    cantons = {
        province: sorted({canton for p, canton, _ in district_names if p == province})
        for province in provinces
    }

    workbook = load_workbook(TABLE_FILE, data_only=True)
    sheet = workbook["Tabla 203.1.1"]
    assignments = {}
    unmatched = []

    for row in sheet.iter_rows(min_row=2, values_only=True):
        province_text, canton_text, district_text, zone = row
        canton_text = str(canton_text).split("(", 1)[0].strip()

        # The 2025 district layer represents Puerto Jiménez as its own canton,
        # while the source table still places Puerto Jiménez under Golfito.
        if (skeleton(province_text) == "puntarenas"
                and skeleton(canton_text) == "golfito"
                and skeleton(district_text) in ("puertojimenez", "jimenez")):
            canton_text = "Puerto Jiménez"
            district_text = "Puerto Jiménez"

        province_score, province = best_match(province_text, provinces)
        if province_score < 70:
            unmatched.append(("provincia", province_text, canton_text, district_text, province_score))
            continue

        canton_score, canton = best_match(canton_text, cantons[province])
        if canton_score < 70:
            unmatched.append(("cantón", province_text, canton_text, district_text, canton_score))
            continue

        district_options = sorted(
            district for p, c, district in district_names if p == province and c == canton
        )
        if str(district_text).strip().lower() == "todos":
            for district in district_options:
                assignments[(province, canton, district)] = str(zone).strip()
        else:
            district_score, district = best_match(district_text, district_options)
            if district_score < 70:
                unmatched.append(("distrito", province_text, canton_text, district_text, district_score))
            else:
                assignments[(province, canton, district)] = str(zone).strip()

    codes = districts[["Cod_uged", "Nomb_ugep", "Nomb_ugec", "Nomb_uged"]].drop_duplicates()
    code_to_zone = {}
    for province, canton, district, code in (
        (row.Nomb_ugep, row.Nomb_ugec, row.Nomb_uged, row.Cod_uged)
        for row in codes.itertuples(index=False)
    ):
        code_to_zone[str(code)] = assignments.get((province, canton, district), "Sin dato")

    return districts, code_to_zone, unmatched, len(district_names)


def add_north_arrow(ax, x, y, size):
    ax.add_patch(Polygon([[x, y], [x - size * 0.32, y - size], [x, y - size * 0.72],
                          [x + size * 0.32, y - size]], closed=True,
                         facecolor="#111111", edgecolor="white", linewidth=0.8,
                         transform=ax.transData))
    ax.text(x, y + size * 0.12, "N", ha="center", va="bottom",
            fontsize=20, fontweight="bold", color="#111111")


def add_scale_bar(ax, x1, y, length_m=100000):
    segments = [0, length_m / 2, length_m]
    labels = ["0", "50", "100 km"]
    ax.plot([x1, x1 + length_m], [y, y], color="black", linewidth=3)
    for position in segments:
        ax.plot([x1 + position, x1 + position], [y - 8000, y + 8000], color="black", linewidth=1)
    for position, label in zip(segments, labels):
        ax.text(x1 + position, y - 18000, label, ha="center", va="top",
                fontsize=9, color="black")


def main():
    districts, code_to_zone, unmatched, district_name_count = load_zone_assignments()

    dissolved = districts.dissolve(by="Cod_uged", as_index=False)
    dissolved["Zona_sismica"] = dissolved["Cod_uged"].astype(str).map(code_to_zone).fillna("Sin dato")
    dissolved["Provisional"] = "Sí"
    dissolved["Nota"] = "Consultar el Código Sísmico oficial antes de diseñar o construir"

    assigned = int((dissolved["Zona_sismica"] != "Sin dato").sum())
    print(f"Distritos administrativos: {district_name_count}")
    print(f"Distritos con zona asignada: {assigned}")
    print(f"Distritos sin dato: {len(dissolved) - assigned}")
    if unmatched:
        print("Coincidencias no resueltas:")
        for item in unmatched:
            print(item)

    dissolved.to_file(BASE / "Zonificacion_Sismica_Distritos_2025_PROVISIONAL.gpkg",
                      layer="distritos", driver="GPKG")
    dissolved.to_file(BASE / "Zonificacion_Sismica_Distritos_2025_PROVISIONAL.geojson",
                      driver="GeoJSON")

    fig, ax = plt.subplots(figsize=(16, 11), dpi=180)
    fig.patch.set_facecolor("#EEF4F8")
    ax.set_facecolor("#EEF4F8")

    dissolved.plot(
        ax=ax,
        color=dissolved["Zona_sismica"].map(COLORS).fillna(COLORS["Sin dato"]),
        edgecolor="#3A3A3A",
        linewidth=0.12,
    )

    bounds = dissolved.total_bounds
    ax.set_xlim(bounds[0] - 18000, bounds[2] + 18000)
    ax.set_ylim(bounds[1] - 18000, bounds[3] + 18000)
    ax.set_aspect("equal")
    ax.axis("off")

    fig.suptitle("ZONIFICACIÓN SÍSMICA POR DISTRITO — COSTA RICA (2025)",
                 x=0.5, y=0.955, fontsize=21, fontweight="bold", color="#12304A")
    ax.text(0.5, 1.015,
            "Mapa de trabajo elaborado a partir de la tabla 203.1.1; información PROVISIONAL",
            transform=ax.transAxes, ha="center", va="bottom",
            fontsize=12, color="#12304A")

    legend_handles = [Patch(facecolor=COLORS[zone], edgecolor="#444444", label=zone)
                      for zone in ZONES]
    legend_handles.append(Patch(facecolor=COLORS["Sin dato"], edgecolor="#444444",
                                label="Sin dato"))
    legend = ax.legend(handles=legend_handles, title="Zonas sísmicas",
                       loc="upper right", frameon=True, fancybox=True,
                       framealpha=0.96, borderpad=0.8)
    legend.get_frame().set_edgecolor("#777777")
    legend.get_title().set_fontweight("bold")

    ax.text(0.014, 0.055,
            "INFORMACIÓN PROVISIONAL\n"
            "Debe consultarse el Código Sísmico oficial vigente y confirmado\n"
            "para verificar esta zonificación antes de diseñar o construir.",
            transform=ax.transAxes, ha="left", va="bottom", fontsize=10,
            fontweight="bold", color="#7A1F1F",
            bbox=dict(boxstyle="round,pad=0.65", facecolor="#FFF2A8",
                      edgecolor="#C79A00", linewidth=1.2))

    ax.text(0.014, 0.012,
            "Base distrital: Distritos2025.geojson · Tabla: 203.1.1 · "
            "No constituye cartografía oficial ni reemplaza el Código Sísmico.",
            transform=ax.transAxes, ha="left", va="bottom", fontsize=8,
            color="#555555")

    add_north_arrow(ax, bounds[0] + 30000, bounds[3] - 18000, 70000)
    add_scale_bar(ax, bounds[2] - 250000, bounds[1] + 30000)

    output_png = BASE / "Mapa_Zonificacion_Sismica_Distritos_2025_PROVISIONAL.png"
    output_pdf = BASE / "Mapa_Zonificacion_Sismica_Distritos_2025_PROVISIONAL.pdf"
    fig.savefig(output_png, bbox_inches="tight", facecolor=fig.get_facecolor())
    fig.savefig(output_pdf, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"Mapas creados:\n- {output_png.name}\n- {output_pdf.name}")


if __name__ == "__main__":
    main()
