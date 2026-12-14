"""
Confini delle 8 circoscrizioni di Torino per la visual "Mappa forme" di Power BI.

Fonte: Comune di Torino, geoportale, "Azzonamenti Statistici - Circoscrizioni"
       http://geoportale.comune.torino.it/geodati/zip/circoscrizioni_geo.zip
       (salvato in data/raw/confini_circoscrizioni/, mai modificato)

Cosa fa:
1. legge lo shapefile direttamente dallo zip (Monte Mario / Italy zone 1, EPSG:3003);
2. controlla 8 aree, codici 1-8 unici, geometrie valide, superficie totale del comune;
3. controlla che i codici coincidano con quelli dei CSV in data/clean;
4. converte in WGS84 (EPSG:4326) e controlla che le coordinate cadano su Torino;
5. scrive data/clean/circoscrizioni_torino.topojson con i campi
   circoscrizione (1-8), circoscrizione_nome ("Circ. 1"...) e denominazione;
6. scrive data/clean/circoscrizioni_nomi.csv (stessi campi, senza geometria),
   la tabella dei nomi dei quartieri da usare in Power BI.

Si lancia, con l'ambiente attivato (conda activate torino), con: python src/03_confini.py
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd
import topojson as tp

CARTELLA_PROGETTO = Path(__file__).resolve().parent.parent
ZIP_CONFINI = CARTELLA_PROGETTO / "data" / "raw" / "confini_circoscrizioni" / "circoscrizioni_geo.zip"
CSV_RIFERIMENTO = CARTELLA_PROGETTO / "data" / "clean" / "residenti_eta_circ_2023.csv"
FILE_USCITA = CARTELLA_PROGETTO / "data" / "clean" / "circoscrizioni_torino.topojson"
FILE_NOMI = CARTELLA_PROGETTO / "data" / "clean" / "circoscrizioni_nomi.csv"

# Superficie ufficiale del Comune di Torino: circa 130 km².
# Accetto uno scarto del 2% (i confini digitalizzati non sono identici al dato catastale).
SUPERFICIE_ATTESA_KM2 = 130.0
TOLLERANZA = 0.02

# Riquadro di Torino in gradi (longitudine, latitudine), largo apposta.
LON_MIN, LON_MAX = 7.5, 7.8
LAT_MIN, LAT_MAX = 44.95, 45.2


def leggi_confini():
    """Legge lo shapefile dallo zip, senza estrarlo (così data/raw resta intatto)."""
    confini = gpd.read_file(f"zip://{ZIP_CONFINI}!circoscrizioni_geo.shp")
    print(f"Lette {len(confini)} aree, sistema di coordinate: {confini.crs.to_string()}")
    return confini


def controlla_originale(confini):
    """Controlli sul file così com'è, prima di qualsiasi conversione."""
    # Il .prj dichiara Monte Mario / Italy zone 1: se cambiasse, la conversione andrebbe rivista
    assert confini.crs.to_epsg() == 3003, "Sistema di coordinate diverso da EPSG:3003"

    codici = sorted(confini["NCIRCO"].astype(int))
    assert codici == list(range(1, 9)), f"Codici attesi 1-8, trovati {codici}"
    assert confini.geometry.is_valid.all(), "Ci sono geometrie non valide"

    # EPSG:3003 è in metri: l'area si calcola direttamente
    superficie_km2 = confini.geometry.area.sum() / 1_000_000
    scarto = abs(superficie_km2 - SUPERFICIE_ATTESA_KM2) / SUPERFICIE_ATTESA_KM2
    print(f"Superficie totale: {superficie_km2:.2f} km² (attesa circa {SUPERFICIE_ATTESA_KM2:.0f})")
    assert scarto <= TOLLERANZA, "La superficie totale non torna: forme incomplete?"

    # Le aree non devono sovrapporsi: la somma delle aree deve essere uguale all'area dell'unione
    area_unione_km2 = confini.geometry.union_all().area / 1_000_000
    assert abs(area_unione_km2 - superficie_km2) < 0.01, "Le circoscrizioni si sovrappongono"
    print("Controlli sul file originale: OK")


def controlla_codici_dati(confini):
    """I codici della mappa devono essere gli stessi della tabella usata in Power BI."""
    dati = pd.read_csv(CSV_RIFERIMENTO, sep=";", encoding="utf-8-sig")
    codici_dati = set(dati["circoscrizione"].unique())
    codici_mappa = set(confini["NCIRCO"].astype(int))
    assert codici_dati == codici_mappa, f"Dati {codici_dati} diversi dalla mappa {codici_mappa}"
    print("Codici mappa = codici dei CSV: OK")


def converti_wgs84(confini):
    """Da Monte Mario (metri) a WGS84 (gradi), il sistema richiesto da Power BI."""
    convertiti = confini.to_crs(epsg=4326)
    lon_min, lat_min, lon_max, lat_max = convertiti.total_bounds
    print(f"Riquadro WGS84: lon {lon_min:.4f}-{lon_max:.4f}, lat {lat_min:.4f}-{lat_max:.4f}")
    assert LON_MIN < lon_min and lon_max < LON_MAX, "Longitudini fuori da Torino"
    assert LAT_MIN < lat_min and lat_max < LAT_MAX, "Latitudini fuori da Torino"
    print("Coordinate dentro Torino: OK")
    return convertiti


def prepara_campi(convertiti):
    """Tiene solo i campi utili, con gli stessi nomi e valori della tabella Residenti."""
    uscita = gpd.GeoDataFrame(
        {
            "circoscrizione": convertiti["NCIRCO"].astype(int),
            "circoscrizione_nome": "Circ. " + convertiti["NCIRCO"].astype(int).astype(str),
            "denominazione": convertiti["DENOM"].str.strip(),
        },
        geometry=convertiti.geometry,
        crs=convertiti.crs,
    )
    return uscita.sort_values("circoscrizione").reset_index(drop=True)


def scrivi_topojson(uscita):
    """TopoJSON: i confini in comune tra due circoscrizioni sono salvati una volta sola.
    Nessuna semplificazione: il file è già piccolo e le forme restano fedeli."""
    topologia = tp.Topology(uscita, object_name="circoscrizioni")
    FILE_USCITA.write_text(topologia.to_json(), encoding="utf-8")
    print(f"Scritto {FILE_USCITA.name} ({FILE_USCITA.stat().st_size / 1024:.0f} KB)")


def scrivi_nomi(uscita):
    """Tabella dei nomi: una riga per circoscrizione, stesso formato degli altri CSV
    (separatore ;, UTF-8 con BOM perché Power BI legga bene gli accenti)."""
    nomi = pd.DataFrame(uscita.drop(columns="geometry"))
    assert len(nomi) == 8 and nomi["circoscrizione"].is_unique
    nomi.to_csv(FILE_NOMI, sep=";", index=False, encoding="utf-8-sig")
    print(f"Scritto {FILE_NOMI.name} ({len(nomi)} righe)")


def controlla_uscita(uscita):
    """Rilegge il TopoJSON e controlla che campi e forme siano quelli attesi."""
    riletto = gpd.read_file(FILE_USCITA)
    assert len(riletto) == 8, "Il TopoJSON non ha 8 aree"
    assert sorted(riletto["circoscrizione"].astype(int)) == list(range(1, 9))

    # Confronto delle aree (in metri, tornando a EPSG:3003) prima e dopo l'esportazione
    aree_prima = uscita.to_crs(epsg=3003).set_index("circoscrizione").area
    aree_dopo = riletto.set_crs(epsg=4326, allow_override=True).to_crs(epsg=3003)
    aree_dopo = aree_dopo.set_index(aree_dopo["circoscrizione"].astype(int)).area
    scarto_max = ((aree_dopo - aree_prima).abs() / aree_prima).max()
    print(f"Scarto massimo di area dopo l'esportazione: {scarto_max:.4%}")
    assert scarto_max < 0.001, "Le forme sono cambiate troppo nell'esportazione"
    print("Controllo del TopoJSON: OK")


if __name__ == "__main__":
    confini = leggi_confini()
    controlla_originale(confini)
    controlla_codici_dati(confini)
    convertiti = converti_wgs84(confini)
    uscita = prepara_campi(convertiti)
    print(uscita.drop(columns="geometry").to_string(index=False))
    scrivi_topojson(uscita)
    controlla_uscita(uscita)
    scrivi_nomi(uscita)
