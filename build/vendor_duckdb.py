#!/usr/bin/env python3
"""
vendor_duckdb.py — Animarium
============================

Prepara `vendor/duckdb/`: DuckDB-WASM servito dal sito stesso invece che da
jsDelivr. `deploy.py` copia la cartella in `<sito>/duckdb/`.

Perche'
-------
Fino all'11/12/2026 il pannello importava DuckDB da cdn.jsdelivr.net: ogni
visitatore contattava un terzo, che ne vedeva l'indirizzo IP, senza che la
pagina lo dicesse. Con la copia locale il visitatore parla solo col sito.

Cosa produce
------------
    vendor/duckdb/
        duckdb.mjs                      modulo ESM, apache-arrow incluso
        duckdb-browser-eh.worker.js     worker, browser con eccezioni wasm
        duckdb-browser-mvp.worker.js    worker, ripiego
        duckdb-eh.wasm.gz               il motore, gzip
        duckdb-mvp.wasm.gz              il motore di ripiego, gzip
        LICENSE                         MIT, DuckDB-WASM
        PROVENIENZA.json                versioni e sha256 di ogni file

Due scelte non ovvie
--------------------
1. **I .wasm sono gzippati a mano.** Pesano 36 e 41 MB, e Cloudflare Pages
   rifiuta i file oltre 25 MiB. Compressi sono 7 e 8 MB; il pannello li
   decomprime nel browser con DecompressionStream prima di passarli a
   DuckDB (funzione `avviaDuckDB`).

2. **`duckdb.mjs` e' un bundle fatto qui con esbuild.** Il modulo del
   pacchetto importa `apache-arrow` per nome, che un browser non sa
   risolvere: era jsDelivr a farlo con `+esm`. Le versioni sono fissate
   sotto; npm verifica l'integrita' dei pacchetti contro il registro.

Serve `npm` (lo stesso Node che serve a wrangler) e la rete, una volta sola:
la cartella non cambia finche' non si cambia versione.

Uso
---
    python build/vendor_duckdb.py           # salta se gia' presente
    python build/vendor_duckdb.py --forza
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.path.dirname(QUI)
OUT = os.path.join(RADICE, "vendor", "duckdb")

VERSIONI = {
    "@duckdb/duckdb-wasm": "1.29.0",
    "apache-arrow": "17.0.0",
    "esbuild": "0.25.0",
}
COPIA = ["duckdb-browser-eh.worker.js", "duckdb-browser-mvp.worker.js"]
WASM = ["duckdb-eh.wasm", "duckdb-mvp.wasm"]
ATTESI = (["duckdb.mjs", "LICENSE", "PROVENIENZA.json"] + COPIA
          + [w + ".gz" for w in WASM])


def completo():
    if not all(os.path.exists(os.path.join(OUT, f)) for f in ATTESI):
        return False
    try:
        p = json.load(open(os.path.join(OUT, "PROVENIENZA.json")))
    except Exception:
        return False
    return p.get("versioni") == VERSIONI


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--forza", action="store_true")
    args = ap.parse_args()

    if completo() and not args.forza:
        print(f"[duckdb] vendor/duckdb gia' presente "
              f"(duckdb-wasm {VERSIONI['@duckdb/duckdb-wasm']})")
        return
    if not shutil.which("npm"):
        sys.exit("errore: serve npm per scaricare DuckDB-WASM")

    with tempfile.TemporaryDirectory() as tmp:
        json.dump({"name": "vendor-duckdb", "private": True},
                  open(os.path.join(tmp, "package.json"), "w"))
        pacchetti = [f"{n}@{v}" for n, v in VERSIONI.items()]
        r = subprocess.run(["npm", "install", "--no-audit", "--no-fund",
                            "--save-exact", *pacchetti], cwd=tmp,
                           capture_output=True, text=True)
        if r.returncode:
            sys.exit(f"errore: npm install\n{r.stderr[-2000:]}")
        dist = os.path.join(tmp, "node_modules", "@duckdb", "duckdb-wasm", "dist")

        if os.path.isdir(OUT):
            shutil.rmtree(OUT)
        os.makedirs(OUT)

        r = subprocess.run(
            [os.path.join(tmp, "node_modules", ".bin", "esbuild"),
             os.path.join(dist, "duckdb-browser.mjs"), "--bundle",
             "--format=esm", "--minify", "--target=es2020",
             "--legal-comments=none",
             "--outfile=" + os.path.join(OUT, "duckdb.mjs")],
            cwd=tmp, capture_output=True, text=True)
        if r.returncode:
            sys.exit(f"errore: esbuild\n{r.stderr[-2000:]}")

        for f in COPIA:
            shutil.copy(os.path.join(dist, f), os.path.join(OUT, f))
        for f in WASM:
            # mtime=0: il gzip esce identico a ogni esecuzione
            with open(os.path.join(dist, f), "rb") as src, \
                 open(os.path.join(OUT, f + ".gz"), "wb") as dst, \
                 gzip.GzipFile(fileobj=dst, mode="wb", compresslevel=9,
                               mtime=0, filename="") as gz:
                shutil.copyfileobj(src, gz, 1 << 20)
        # Il pacchetto npm di DuckDB-WASM non porta il file di licenza (MIT):
        # si prende dal repository, alla stessa versione. apache-arrow
        # (Apache-2.0) finisce dentro duckdb.mjs, quindi viaggia anche la sua.
        import urllib.request
        url = ("https://raw.githubusercontent.com/duckdb/duckdb-wasm/v"
               + VERSIONI["@duckdb/duckdb-wasm"] + "/LICENSE")
        with urllib.request.urlopen(url, timeout=60) as r:
            mit = r.read().decode("utf-8")
        if "Permission is hereby granted" not in mit:
            sys.exit(f"errore: {url} non sembra una licenza MIT")
        arrow = os.path.join(tmp, "node_modules", "apache-arrow")
        with open(os.path.join(OUT, "LICENSE"), "w", encoding="utf-8") as f:
            f.write("DuckDB-WASM " + VERSIONI["@duckdb/duckdb-wasm"]
                    + " (duckdb.mjs, worker, wasm)\n" + "=" * 60 + "\n\n" + mit)
            for nome in ("LICENSE.txt", "NOTICE.txt"):
                p = os.path.join(arrow, nome)
                if os.path.exists(p):
                    f.write("\n\n" + "=" * 60 + "\napache-arrow "
                            + VERSIONI["apache-arrow"] + " (dentro duckdb.mjs), "
                            + nome + "\n" + "=" * 60 + "\n\n"
                            + open(p, encoding="utf-8").read())

        prov = {"versioni": VERSIONI,
                "fonte": "registry.npmjs.org, integrita' verificata da npm",
                "sha256": {f: sha(os.path.join(OUT, f))
                           for f in sorted(os.listdir(OUT))},
                "sha256_wasm_non_compressi": {
                    f: sha(os.path.join(dist, f)) for f in WASM}}
        json.dump(prov, open(os.path.join(OUT, "PROVENIENZA.json"), "w"),
                  indent=2)

    tot = 0
    for f in sorted(os.listdir(OUT)):
        n = os.path.getsize(os.path.join(OUT, f))
        tot += n
        print(f"  {f:<34}{n / 1024 / 1024:8.2f} MB")
    print(f"[duckdb] vendor/duckdb pronto, {tot / 1024 / 1024:.1f} MB")


if __name__ == "__main__":
    main()
