# Minori a Torino per circoscrizione, 2018–2023

**Domanda:** come è cambiata la presenza di minori (0–17 anni) nelle 8 circoscrizioni di Torino tra il 2018, il 2020 e il 2023?

![Report Power BI](output/report.png)

![Mappa della variazione dei minori per circoscrizione](output/report_mappa.png)

## Fonti
Comune di Torino, [AperTO – open data](https://aperto.comune.torino.it). Residenti al 31/12 per età annuale e circoscrizione:
- 2018: [PDF ufficiale](https://risorse.comune.torino.it/statistica/dati/2018/pdf/B12018.pdf)
- 2020: [CSV](https://risorse.comune.torino.it/statistica/dati/2020/csv/B1%20Pop%20per%20eta%20annuale%20e%20circoscrizione.csv)
- 2023: [PDF ufficiale](https://risorse.comune.torino.it/statistica/dati/2023/pdf/B1%20Pop%20per%20eta%20annuale%20e%20circoscrizione.pdf)
- Stranieri 2023: [CSV](https://risorse.comune.torino.it/statistica/dati/2023/csv/E4%20Pop%20straniera%20per%20eta%20annuale%20e%20circoscrizione.csv)
- Confini delle circoscrizioni: [shapefile](http://geoportale.comune.torino.it/geodati/zip/circoscrizioni_geo.zip) (geoportale del Comune, "Azzonamenti Statistici – Circoscrizioni")

## Risultati
- I minori calano del **7,8%**, da 127.192 a 117.287 (−9.905).
- Il calo si concentra nei più piccoli: **0–5 anni −16%**, mentre i **14–17 anni crescono del 4,7%**.
- La **circoscrizione 6** perde meno di tutte (−3,3%) e ha la quota più alta di minori stranieri (39%, contro il 23% della città). Le **circoscrizioni 3 e 7** perdono l'11%.

## Problema nel CSV 2018
Il [CSV 2018 per età, sesso e circoscrizione](https://risorse.comune.torino.it/opendata/statistica/residenti/popolaz_eta_sesso_circ18.csv) assegnava le femmine alle circoscrizioni sbagliate: confrontato con il PDF ufficiale, 434 celle su 880 non coincidono, con scarti fino a ±16.000 residenti per circoscrizione. Ho scartato il CSV e usato il PDF ufficiale, che corrisponde al totale di 879.004 e supera il controllo per coorti (scarto medio 2,5% contro l'8,3% del CSV).

## Limiti
- Il 2020 non ha un totale ufficiale da confrontare.
- I dati sugli stranieri ci sono solo per il 2023: la quota è una fotografia, non un andamento.
- I dati sono stock al 31/12: non distinguono nascite, morti e trasferimenti.
