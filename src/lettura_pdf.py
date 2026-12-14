"""
Funzioni comuni per leggere i PDF del Comune di Torino
"Popolazione per età annuale e circoscrizione" (usati per il 2018 e il 2023).

Non si lancia da solo: lo usano 01_pulizia.py e 02_confronto_2018.py.
"""

from pathlib import Path

import pandas as pd
import pdfplumber

# Cartelle del progetto, ricavate dalla posizione di questo file (src/)
CARTELLA_PROGETTO = Path(__file__).resolve().parent.parent
RAW = CARTELLA_PROGETTO / "data" / "raw"
CLEAN = CARTELLA_PROGETTO / "data" / "clean"

CIRC = [str(c) for c in range(1, 9)]   # nomi delle colonne delle 8 circoscrizioni


def numero_da_pdf(testo):
    """Converte un numero del PDF ('1.028', '', None) in intero. Cella vuota = 0."""
    if testo is None or testo.strip() == "":
        return 0
    return int(testo.replace(".", ""))  # il punto è il separatore delle migliaia


def leggi_tabella_pdf(nome_file):
    """
    Legge la tabella di un PDF del Comune che sta in data/raw.

    Il PDF ha la tabella su più pagine, con l'intestazione ripetuta su ogni pagina,
    una colonna 'Totale' e una riga finale di totale
    ('Totale complessivo' nel 2018, 'Totale generale' nel 2023).

    Restituisce:
      - la tabella larga: colonne eta, 1..8, totale (una riga per età)
      - la riga finale di totale: [circ 1, ..., circ 8, totale]

    Si ferma con un errore se i totali interni del PDF non tornano.
    """
    righe = []
    riga_totale = None
    with pdfplumber.open(RAW / nome_file) as pdf:
        for pagina in pdf.pages:
            for tabella in pagina.extract_tables():
                for riga in tabella:
                    prima_cella = (riga[0] or "").strip()
                    if prima_cella.startswith("Totale"):
                        riga_totale = [numero_da_pdf(x) for x in riga[1:]]
                    elif prima_cella.isdigit():   # righe di dati: iniziano con l'età
                        righe.append([int(prima_cella)] + [numero_da_pdf(x) for x in riga[1:]])
                    # tutte le altre righe sono intestazioni e vengono ignorate

    df = pd.DataFrame(righe, columns=["eta"] + CIRC + ["totale"])

    # Controllo 1: in ogni riga la colonna 'Totale' è la somma delle 8 circoscrizioni
    righe_errate = df[df[CIRC].sum(axis=1) != df["totale"]]
    assert righe_errate.empty, f"{nome_file}: righe con totale sbagliato:\n{righe_errate}"
    # Controllo 2: le somme di ogni colonna coincidono con la riga finale di totale
    assert riga_totale is not None, f"{nome_file}: riga finale di totale non trovata"
    somme = df[CIRC + ["totale"]].sum().tolist()
    assert somme == riga_totale, f"{nome_file}: somme {somme} diverse dalla riga di totale {riga_totale}"
    # Controllo 3: ogni età compare una sola volta
    assert df["eta"].is_unique, f"{nome_file}: età ripetute"

    totale = f"{riga_totale[-1]:,}".replace(",", ".")   # separatore delle migliaia all'italiana
    print(f"{nome_file}: {len(df)} età lette, totali interni del PDF verificati ({totale} residenti)")
    return df, riga_totale
