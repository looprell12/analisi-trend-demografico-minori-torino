"""
PASSO 1 - Pulizia: un CSV per anno, pronto per Power Query.

Legge (data/raw, mai modificati):
  - pop_eta_circ_2018.pdf        PDF ufficiale 2018 (il CSV 2018 è errato: vedi log_decisioni.md)
  - pop_eta_circ_2020.csv        CSV 2020
  - pop_eta_circ_2023.pdf        PDF ufficiale 2023
  - stranieri_eta_circ_2023.csv  CSV stranieri 2023

Scrive (data/clean), tutti con lo stesso formato:
  - residenti_eta_circ_2018.csv, residenti_eta_circ_2020.csv, residenti_eta_circ_2023.csv
        colonne: anno;circoscrizione;eta;residenti
  - stranieri_eta_circ_2023.csv
        colonne: anno;circoscrizione;eta;residenti_stranieri

Formato: separatore ';', codifica UTF-8 con BOM, numeri interi, nessuna riga di totale.
Ogni file ha tutte le età da 0 all'età massima di quell'anno, per tutte le 8 circoscrizioni:
dove non ci sono residenti il valore è 0 (scritto, non omesso).

Uso (dalla cartella del progetto, ambiente conda 'torino'):
    python src/01_pulizia.py
Se un controllo fallisce, lo script si ferma prima di scrivere i file.
"""

import pandas as pd

from lettura_pdf import CIRC, CLEAN, RAW, leggi_tabella_pdf

# Totali ufficiali: riga finale dei PDF del Comune
TOTALI_UFFICIALI = {2018: 879_004, 2023: 860_973}
TOTALE_STRANIERI_2023 = 135_753   # somma del CSV grezzo

# Opzioni comuni di scrittura (utf-8-sig = UTF-8 con BOM)
OPZIONI_CSV = {"sep": ";", "index": False, "encoding": "utf-8-sig"}


# ---------------------------------------------------------------------------
# Lettura delle fonti: ognuna restituisce una tabella larga (eta, 1..8)
# ---------------------------------------------------------------------------

def leggi_pdf(nome_file, anno):
    """Tabella di un PDF ufficiale, con controllo del totale ufficiale dell'anno."""
    tabella, riga_totale = leggi_tabella_pdf(nome_file)
    assert riga_totale[-1] == TOTALI_UFFICIALI[anno], \
        f"{anno}: totale del PDF {riga_totale[-1]} diverso dal totale ufficiale {TOTALI_UFFICIALI[anno]}"
    return tabella[["eta"] + CIRC]


def leggi_csv_2020():
    """CSV 2020: separatore virgola, colonne 'Eta_annuale', 1..8."""
    tabella = pd.read_csv(RAW / "pop_eta_circ_2020.csv")
    return tabella.rename(columns={"Eta_annuale": "eta"})[["eta"] + CIRC]


def leggi_csv_stranieri_2023():
    """CSV stranieri 2023: separatore punto e virgola, colonne 'eta_annuale', circ_1..circ_8, celle vuote = 0."""
    tabella = pd.read_csv(RAW / "stranieri_eta_circ_2023.csv", sep=";")
    tabella = tabella.rename(columns={"eta_annuale": "eta"})
    tabella.columns = [c.replace("circ_", "") for c in tabella.columns]
    return tabella[["eta"] + CIRC].fillna(0)


# ---------------------------------------------------------------------------
# Trasformazione nel formato comune
# ---------------------------------------------------------------------------

def formato_lungo(tabella, anno, nome_valore):
    """
    Da tabella larga a formato lungo: una riga per circoscrizione ed età.
    Completa la griglia: tutte le età da 0 al massimo, con 0 dove il file grezzo
    non ha la riga (cella vuota o età saltata).
    """
    eta_max = int(tabella["eta"].max())
    tabella = tabella.set_index("eta").reindex(range(eta_max + 1), fill_value=0).reset_index()
    lungo = tabella.melt(id_vars="eta", var_name="circoscrizione", value_name=nome_valore)
    lungo["anno"] = anno
    lungo = lungo.astype({"anno": int, "circoscrizione": int, "eta": int, nome_valore: int})
    lungo = lungo[["anno", "circoscrizione", "eta", nome_valore]]
    return lungo.sort_values(["circoscrizione", "eta"]).reset_index(drop=True)


def controlla_formato(df, nome_valore):
    """Controlli di struttura comuni a tutti i file."""
    assert list(df.columns) == ["anno", "circoscrizione", "eta", nome_valore], "Colonne sbagliate"
    assert (df.dtypes == "int64").all(), "Non tutte le colonne sono numeri interi"
    assert not df.duplicated(["anno", "circoscrizione", "eta"]).any(), "Righe doppie"
    assert (df[nome_valore] >= 0).all(), "Valori negativi"
    assert sorted(df["circoscrizione"].unique()) == list(range(1, 9)), "Circoscrizioni mancanti"
    n_eta = df["eta"].max() + 1
    assert len(df) == 8 * n_eta, "Griglia età x circoscrizione incompleta"


# ---------------------------------------------------------------------------
# Programma principale
# ---------------------------------------------------------------------------

def main():
    # Lettura e trasformazione
    residenti = {
        2018: formato_lungo(leggi_pdf("pop_eta_circ_2018.pdf", 2018), 2018, "residenti"),
        2020: formato_lungo(leggi_csv_2020(), 2020, "residenti"),
        2023: formato_lungo(leggi_pdf("pop_eta_circ_2023.pdf", 2023), 2023, "residenti"),
    }
    stranieri = formato_lungo(leggi_csv_stranieri_2023(), 2023, "residenti_stranieri")

    # --- Controlli: tutti prima di scrivere qualunque file ---
    print("\nControlli:")
    for anno, df in residenti.items():
        controlla_formato(df, "residenti")
        totale = df["residenti"].sum()
        if anno in TOTALI_UFFICIALI:
            assert totale == TOTALI_UFFICIALI[anno], f"{anno}: {totale} invece di {TOTALI_UFFICIALI[anno]}"
            nota = "= totale ufficiale"
        else:
            # 2020: il file non ha un totale ufficiale con cui confrontarsi
            totale_grezzo = int(pd.read_csv(RAW / "pop_eta_circ_2020.csv").iloc[:, 1:].sum().sum())
            assert totale == totale_grezzo, f"2020: {totale} invece di {totale_grezzo}"
            nota = "= somma del file grezzo (nessun totale ufficiale disponibile)"
        minori = df.loc[df["eta"] <= 17, "residenti"].sum()
        print(f"  {anno}: {totale:>9,} residenti {nota}; minori 0-17: {minori:,}".replace(",", "."))

    controlla_formato(stranieri, "residenti_stranieri")
    assert stranieri["residenti_stranieri"].sum() == TOTALE_STRANIERI_2023, "Totale stranieri diverso dal file grezzo"
    # Gli stranieri non possono superare i residenti della stessa età e circoscrizione
    confronto = stranieri.merge(residenti[2023], on=["anno", "circoscrizione", "eta"], how="left").fillna(0)
    eccessi = confronto[confronto["residenti_stranieri"] > confronto["residenti"]]
    assert eccessi.empty, f"Stranieri superiori ai residenti:\n{eccessi}"
    print(f"  stranieri 2023: {TOTALE_STRANIERI_2023:,} = somma del file grezzo; "
          f"mai superiori ai residenti".replace(",", "."))

    # --- Scrittura ---
    CLEAN.mkdir(parents=True, exist_ok=True)
    for anno, df in residenti.items():
        df.to_csv(CLEAN / f"residenti_eta_circ_{anno}.csv", **OPZIONI_CSV)
    stranieri.to_csv(CLEAN / "stranieri_eta_circ_2023.csv", **OPZIONI_CSV)

    print("\nFile scritti in data/clean:")
    for anno, df in residenti.items():
        print(f"  residenti_eta_circ_{anno}.csv: {len(df)} righe (età 0-{df['eta'].max()})")
    print(f"  stranieri_eta_circ_2023.csv: {len(stranieri)} righe (età 0-{stranieri['eta'].max()})")


if __name__ == "__main__":
    main()
