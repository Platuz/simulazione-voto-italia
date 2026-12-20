# Simulatore voto Italia con aggiornamento automatico

- `index.html` è il sito. All'apertura legge `sondaggi.json`, calcola percentuali (media 14 giorni) e trend (retta sulle ultime 8 settimane) e fa partire la simulazione.
- `scripts/update.py` scarica la tabella dei sondaggi e riscrive `sondaggi.json`.
- `.github/workflows/aggiorna-sondaggi.yml` lo lancia ogni giorno e salva il risultato nel repository.

## Passi
1. Crea un repository su github.com (per esempio `simulatore-voto`) e carica tutti i file di questa cartella, compresa la cartella nascosta `.github`.
2. Nel repository: Settings, Pages, Source "Deploy from a branch", branch `main`, cartella `/ (root)`. Dopo un minuto il sito è su `https://TUONOME.github.io/simulatore-voto/`.
3. Settings, Actions, General, "Workflow permissions": scegli "Read and write permissions" e salva.
4. Scheda Actions, "Aggiorna sondaggi", "Run workflow". Se il lavoro è verde, `sondaggi.json` si è aggiornato. Se è rosso, apri il log: dice quale colonna o riga non ha letto.

## Se la fonte cambia
Lo script cerca le colonne per nome (FdI, PD, M5S, AVS, FI, Lega, IV, +E, NM, A, FN...). Se una colonna non viene riconosciuta, il log elenca "Colonne ignorate": aggiungi il nome in `COLS` dentro `update.py`. Per usare un'altra pagina, imposta `POLLS_URL`.
Se i dati non si leggono, lo script non tocca `sondaggi.json` e il sito continua con l'ultimo file buono.

## Prova in locale
    pip install -r scripts/requirements.txt
    python scripts/update.py
    python -m http.server 8000   # poi apri http://localhost:8000
