"""Scarica la tabella dei sondaggi e aggiorna sondaggi.json.

Fonte predefinita: tabella dei sondaggi su Wikipedia. Cambia POLLS_URL per usarne un'altra.
Se la tabella non si legge o ha meno di 5 righe valide, il file NON viene toccato
e lo script esce con errore, cosi' il problema si vede su GitHub.
"""
import datetime as dt
import json
import os
import re
import sys
from io import StringIO
from pathlib import Path

import pandas as pd
import requests

URL = os.environ.get(
    "POLLS_URL",
    "https://en.wikipedia.org/wiki/Opinion_polling_for_the_next_Italian_general_election",
)
SRC_FILE = os.environ.get("POLLS_SOURCE_FILE")  # per i test in locale
OUT = Path(os.environ.get("POLLS_OUT", Path(__file__).resolve().parent.parent / "sondaggi.json"))
KEEP_DAYS = 150

# id usato dalla pagina -> espressione regolare sul nome della colonna (minuscolo)
COLS = {
    "fdi": r"^(fdi|fratelli.*)$",
    "fi": r"^(fi|forza.*)$",
    "lega": r"^(lega.*)$",
    "nm": r"^(nm|noi moderati.*)$",
    "sind": r"^(sind.*|sindaci.*)$",
    "pd": r"^(pd|partito democratico.*)$",
    "m5s": r"^(m5s|movimento 5.*|five star.*)$",
    "avs": r"^(avs|greens.*|verdi.*)$",
    "iv": r"^(iv|italia viva.*)$",
    "piueuropa": r"^(\+e|\+europa|piu europa|più europa)$",
    "azione": r"^(a|az|azione.*|ac|il centro.*)$",
    "fn": r"^(fn|futuro nazionale.*|vannacci.*)$",
    "altre": r"^(oth.*|altri.*|others?)$",
}
MONTHS = {m: i + 1 for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
MONTHS_IT = {"gen": 1, "mag": 5, "giu": 6, "lug": 7, "ago": 8, "set": 9, "ott": 10, "dic": 12}


def flat(col):
    parts = col if isinstance(col, tuple) else (col,)
    parts = [str(p).strip() for p in parts if not str(p).startswith("Unnamed")]
    return (parts[-1] if parts else "").lower()


def parse_date(text, default_year=None):
    text = str(text).lower()
    year = re.findall(r"(20\d\d)", text)
    year = int(year[-1]) if year else default_year
    text = re.sub(r"20\d\d", " ", text)
    days = re.findall(r"\b(\d{1,2})\b", text)
    months = [m for m in re.findall(r"[a-z]{3}", text)
              if m in MONTHS or m in MONTHS_IT]
    if not (days and months and year):
        return None
    m = months[-1]
    month = MONTHS.get(m) or MONTHS_IT[m]
    try:
        return dt.date(year, month, int(days[-1]))
    except ValueError:
        return None


def num(x):
    m = re.search(r"\d+(?:[.,]\d+)?", str(x))
    return float(m.group(0).replace(",", ".")) if m else None


def load_tables():
    if SRC_FILE:
        html = Path(SRC_FILE).read_text(encoding="utf-8")
    else:
        r = requests.get(URL, timeout=60, headers={"User-Agent": "sondaggi-auto/1.0 (aggiornamento sondaggi personale)"})
        r.raise_for_status()
        html = r.text
    return pd.read_html(StringIO(html))


def extract(tables):
    for t in tables:
        names = {c: flat(c) for c in t.columns}
        mapping = {}
        for c, n in names.items():
            for pid, rx in COLS.items():
                if pid not in mapping and re.match(rx, n):
                    mapping[pid] = c
        date_col = next((c for c, n in names.items() if "date" in n or "fieldwork" in n), None)
        pol_col = next((c for c, n in names.items() if "poll" in n), None)
        if "fdi" not in mapping or "pd" not in mapping or date_col is None:
            continue
        print("Colonne usate:", {k: flat(v) for k, v in mapping.items()})
        print("Colonne ignorate:", [n for c, n in names.items() if c not in mapping.values() and c not in (date_col, pol_col)])
        rows, year = [], dt.date.today().year
        for _, r in t.iterrows():
            d = parse_date(r[date_col], year)
            if not d:
                continue
            year = d.year
            rec = {"date": d.isoformat(), "pollster": str(r[pol_col]).strip() if pol_col is not None else "n/d"}
            for pid, c in mapping.items():
                v = num(r[c])
                if v is not None and 0 <= v <= 60:
                    rec[pid] = v
            if 10 <= rec.get("fdi", 0) <= 50 and 8 <= rec.get("pd", 0) <= 40:
                rows.append(rec)
        return rows
    return []


def main():
    rows = extract(load_tables())
    if len(rows) < 5:
        sys.exit(f"Solo {len(rows)} righe valide: non aggiorno sondaggi.json. Controlla la fonte o la mappa delle colonne.")
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"polls": []}
    keep = [p for p in old.get("polls", []) if "(seed)" not in p.get("pollster", "")]
    by_key = {(p["date"], p["pollster"]): p for p in keep}
    for r in rows:
        by_key[(r["date"], r["pollster"])] = r
    polls = sorted(by_key.values(), key=lambda p: (p["date"], p["pollster"]))
    cutoff = (dt.date.fromisoformat(polls[-1]["date"]) - dt.timedelta(days=KEEP_DAYS)).isoformat()
    polls = [p for p in polls if p["date"] >= cutoff]
    out = {"updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "source": URL, "polls": polls}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Scritte {len(polls)} rilevazioni, ultima del {polls[-1]['date']}.")


if __name__ == "__main__":
    main()
