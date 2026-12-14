"""
PASSO 2 - Confronto tra le due fonti del 2018, per documentare l'errore del CSV.

Legge (data/raw):
  - pop_eta_circ_2018.pdf            PDF ufficiale (residenti per età e circoscrizione)
  - popolaz_eta_sesso_circ_2018.csv  CSV open data (maschi e femmine separati), risultato errato
  - pop_eta_circ_2020.csv            per il controllo di coerenza delle coorti

Non scrive file: stampa i controlli e le tabelle di confronto riportate in log_decisioni.md.

Uso (dalla cartella del progetto, ambiente conda 'torino'):
    python src/02_confronto_2018.py
"""

import pandas as pd

from lettura_pdf import RAW, leggi_tabella_pdf

TOTALE_UFFICIALE_2018 = 879_004
CIRC = [str(c) for c in range(1, 9)]


def main():
    # 1-2. Estrazione del PDF con i controlli interni (totali di riga e riga 'Totale complessivo')
    pdf, riga_totale = leggi_tabella_pdf("pop_eta_circ_2018.pdf")
    assert riga_totale[-1] == TOTALE_UFFICIALE_2018, f"Totale complessivo {riga_totale[-1]} invece di {TOTALE_UFFICIALE_2018}"
    print(f"Totale complessivo = {TOTALE_UFFICIALE_2018:,} (ufficiale): OK")
    print("Totali per circoscrizione dalla riga 'Totale complessivo':",
          dict(zip(CIRC, riga_totale[:-1])))

    # Il PDF in formato lungo: una riga per età e circoscrizione
    pdf_lungo = pdf.drop(columns="totale").melt(id_vars="eta", var_name="circ", value_name="pdf")
    pdf_lungo["circ"] = pdf_lungo["circ"].astype(int)

    # CSV 2018: residenti = maschi + femmine
    csv = pd.read_csv(RAW / "popolaz_eta_sesso_circ_2018.csv")
    csv = pd.DataFrame({"eta": csv["ETA"], "circ": csv["CIRCOSCRIZIONE"],
                        "maschi": csv["N_MASCHI"], "femmine": csv["N_FEMMINE"],
                        "csv": csv["N_MASCHI"] + csv["N_FEMMINE"]})

    # Unione delle due fonti; le età assenti in una fonte valgono 0
    conf = pdf_lungo.merge(csv, on=["eta", "circ"], how="outer").fillna(0)
    conf["diff"] = conf["csv"] - conf["pdf"]
    # Controllo dopo l'unione: i totali non devono cambiare
    assert conf["pdf"].sum() == TOTALE_UFFICIALE_2018
    assert conf["csv"].sum() == csv["csv"].sum()

    # 3. Tabellina per circoscrizione
    minori = conf[conf["eta"] <= 17]
    tab = pd.DataFrame({
        "residenti_pdf": conf.groupby("circ")["pdf"].sum(),
        "residenti_csv": conf.groupby("circ")["csv"].sum(),
        "minori_pdf": minori.groupby("circ")["pdf"].sum(),
        "minori_csv": minori.groupby("circ")["csv"].sum(),
        "eta_diverse": conf[conf["diff"] != 0].groupby("circ")["eta"].count(),
        "eta_diverse_minori": minori[minori["diff"] != 0].groupby("circ")["eta"].count(),
    }).fillna(0).astype(int)
    tab.insert(2, "diff_residenti", tab["residenti_csv"] - tab["residenti_pdf"])
    tab.insert(5, "diff_minori", tab["minori_csv"] - tab["minori_pdf"])
    tab.loc["Città"] = tab.sum()
    print("\nConfronto per circoscrizione (diff = CSV - PDF):")
    print(tab.to_string())
    print(f"\nCelle età x circoscrizione confrontate: {len(conf)}, diverse: {(conf['diff'] != 0).sum()}")

    # Differenze sull'intera città, per età: da dove vengono le persone in più del CSV?
    per_eta = conf.groupby("eta")[["pdf", "csv", "diff"]].sum()
    diverse = per_eta[per_eta["diff"] != 0]
    print(f"\nEtà con totale cittadino diverso: {len(diverse)} su {len(per_eta)}")
    print(diverse.assign(diff_pct=(diverse["diff"] / diverse["pdf"] * 100).round(2)).to_string())

    # I maschi del CSV sono plausibili? In ogni cella non devono superare i residenti del PDF
    oltre = conf[conf["maschi"] > conf["pdf"]]
    print(f"\nCelle in cui i maschi del CSV superano i residenti del PDF: {len(oltre)}")

    # Coerenza con il 2020: età a nel 2018 -> età a+2 nel 2020, stessa circoscrizione (minori 0-15)
    p20 = pd.read_csv(RAW / "pop_eta_circ_2020.csv").rename(columns={"Eta_annuale": "eta"})
    p20 = p20.melt(id_vars="eta", var_name="circ", value_name="p20")
    p20["circ"] = p20["circ"].astype(int)
    p20["eta"] = p20["eta"] - 2   # riporto all'età che avevano nel 2018
    coorte = conf[conf["eta"] <= 15].merge(p20, on=["eta", "circ"])
    for fonte in ["pdf", "csv"]:
        scarto = ((coorte["p20"] / coorte[fonte] - 1).abs() * 100)
        print(f"Coorte 2018 -> 2020, minori, fonte {fonte.upper()}: scarto medio {scarto.mean():.1f}%, "
              f"celle oltre il 15%: {(scarto > 15).sum()} su {len(scarto)}")


if __name__ == "__main__":
    main()
