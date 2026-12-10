#!/usr/bin/env python3
"""
deploy.py — Animarium
======================

Assembla la cartella pubblicabile e, opzionalmente, la pubblica.

Due bersagli
------------
`--cloudflare` (canonico): consegna `deploy/` a Cloudflare Pages via
`npx wrangler`. E' la via della release: il sito vive su animarium.it,
i file restano statici, git non c'entra.

`--gh-pages` (storico, di riserva): pubblica su un ramo `gh-pages`
**usa-e-getta**. Nato prima di Cloudflare e tenuto come ripiego.

Perche' il bundle non si committa su `main`
-------------------------------------------
I Parquet non si comprimono in delta: ogni rigenerazione aggiungerebbe
~16 MB alla storia di git, per sempre. Dopo cinque cicli il repo pesa
100 MB e non si torna indietro senza riscrivere la storia. Con
`--cloudflare` il problema non si pone (i file non passano da git); con
`--gh-pages` la cartella `deploy/` viene inizializzata come repo a se'
stante, spinta con `--force`, e il suo `.git` buttato via: ogni
pubblicazione e' un commit solo che sostituisce il precedente, quindi la
storia non cresce mai e `main` resta pulito con codice e note.

Cosa finisce online
-------------------
    index.html          il pannello (rinominato)
    en/index.html       lo stesso pannello in inglese (dizionario build/i18n/en.json
                        inlined, <html lang="en">; vedi build/i18n_check.py)
    preprint.pdf        il preprint, anche in en/ perche' il link e' relativo
    smoke.html          lo smoke test, per verificare che l'host supporti
                        le richieste Range: senza, DuckDB scaricherebbe i
                        file interi e l'app sarebbe lenta senza dire perche'
    bundle/             Parquet, manifest, riferimenti, indice
    .nojekyll           serve solo a GitHub Pages (ignora i file che
                        iniziano con _); su Cloudflare e' inerte

Il pannello cerca il bundle prima in `bundle/` e poi in `../bundle/`, quindi
lo stesso file funziona sia in locale sia pubblicato.

Uso
---
    python build/deploy.py                 # assembla soltanto
    python build/deploy.py --cloudflare    # assembla e pubblica (canonico)
    python build/deploy.py --gh-pages      # assembla e pubblica sul ramo
"""

from __future__ import annotations

import argparse
import os
import shutil
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import i18n_check   # build/i18n_check.py

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def mb(n):
    return f"{n / 1024 / 1024:.2f} MB"


def peso(percorso):
    t = 0
    for r, _, f in os.walk(percorso):
        for x in f:
            t += os.path.getsize(os.path.join(r, x))
    return t


def esegui(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if p.returncode:
        print(p.stdout)
        print(p.stderr, file=sys.stderr)
        sys.exit(f"errore: {' '.join(cmd)}")
    return p.stdout.strip()


PRIVACY = [("build/privacy.html", "privacy.html"),
           ("build/privacy_en.html", os.path.join("en", "privacy.html"))]
BLOCCO_PRIVACY = re.compile(r"<!-- @privacy.*?<!-- /@privacy -->\n", re.S)


def informativa_pronta():
    """L'informativa si pubblica solo quando e' compilata: finche' una delle
    due lingue ha un segnaposto [[...]] (titolare, contatto) non viaggia, e
    con lei non viaggia il link dal pannello."""
    for src, _ in PRIVACY:
        if not os.path.exists(src):
            print(f"[avviso] manca {src}: informativa privacy NON pubblicata")
            return False
        vuoti = sorted(set(re.findall(r"\[\[[A-Z_]+\]\]",
                                      open(src, encoding="utf-8").read())))
        if vuoti:
            print(f"[avviso] {src} ha ancora {', '.join(vuoti)}: "
                  f"informativa privacy NON pubblicata")
            return False
    return True


def applica_privacy(out, pronta):
    for nome in ("index.html", os.path.join("en", "index.html")):
        p = os.path.join(out, nome)
        s = open(p, encoding="utf-8").read()
        assert len(BLOCCO_PRIVACY.findall(s)) == 1, f"blocco @privacy in {nome}"
        if not pronta:
            s = BLOCCO_PRIVACY.sub("", s)
            open(p, "w", encoding="utf-8").write(s)
    if pronta:
        for src, dst in PRIVACY:
            shutil.copy(src, os.path.join(out, dst))


def genera_en(out):
    """deploy/en/index.html: stesso pannello, <html lang="en"> e dizionario
    inlined al posto della riga @i18n. Il bundle viene trovato in ../bundle."""
    src = open("build/pannello_marginali.html", encoding="utf-8").read()
    assert src.count('<html lang="it">') == 1, "atteso un solo <html lang=\"it\">"
    riga = 'const I18N = {};   // @i18n'
    assert src.count(riga) == 1, "manca la riga @i18n nel sorgente"
    import json
    diz = json.load(open("build/i18n/en.json", encoding="utf-8"))
    src = src.replace('<html lang="it">', '<html lang="en">')
    src = src.replace(riga, "const I18N = " + json.dumps(diz, ensure_ascii=False)
                      + ";   // @i18n (generato da deploy.py)")
    os.makedirs(os.path.join(out, "en"), exist_ok=True)
    with open(os.path.join(out, "en", "index.html"), "w", encoding="utf-8") as f:
        f.write(src)


def main():
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cloudflare", action="store_true",
                    help="pubblica su Cloudflare Pages (via wrangler): la via canonica")
    ap.add_argument("--progetto", default="animarium",
                    help="nome del progetto Cloudflare Pages")
    ap.add_argument("--gh-pages", dest="push", action="store_true",
                    help="pubblica sul ramo gh-pages (via storica, non canonica)")
    ap.add_argument("--repo", default=None,
                    help="repo di destinazione per --gh-pages")
    ap.add_argument("--branch", default="gh-pages")
    ap.add_argument("--out", default="deploy")
    args = ap.parse_args()

    os.chdir(RADICE)
    bundle = "bundle"
    if not os.path.isdir(bundle):
        sys.exit("errore: manca bundle/. Rigeneralo prima di pubblicare.")
    if not os.path.exists(os.path.join(bundle, "comuni.json")):
        sys.exit("errore: manca bundle/comuni.json. "
                 "Esegui build/build_indice.py")

    out = args.out
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)

    shutil.copy("build/pannello_marginali.html", os.path.join(out, "index.html"))
    privacy = informativa_pronta()
    # versione inglese per i referee: stesso sorgente, dizionario build/i18n/en.json
    _, mancanti, _ = i18n_check.verifica()
    if mancanti:
        print(f"[avviso] {len(mancanti)} stringhe senza traduzione: nel sito inglese "
              f"compaiono in italiano (build/i18n/pending_en.json)")
    genera_en(out)
    applica_privacy(out, privacy)
    if os.path.exists("build/smoke_duckdb.html"):
        shutil.copy("build/smoke_duckdb.html", os.path.join(out, "smoke.html"))
    # il tarball del dataset (>25 MiB) e' materiale d'archivio, non di viewer:
    # Pages rifiuta file oltre 25 MiB, e i Parquet sono gia' serviti singolarmente.
    # Casa canonica del pacchetto completo: Zenodo (DOI).
    shutil.copytree(bundle, os.path.join(out, "bundle"),
                    ignore=shutil.ignore_patterns("*.tar.gz"))

    # DuckDB-WASM servito dal sito stesso, non da un CDN: il visitatore non
    # contatta terzi. La cartella la prepara build/vendor_duckdb.py.
    import vendor_duckdb
    if not vendor_duckdb.completo():
        sys.exit("errore: manca vendor/duckdb. Esegui build/vendor_duckdb.py")
    shutil.copytree(vendor_duckdb.OUT, os.path.join(out, "duckdb"))
    # Il preprint sta accanto a index.html. Il link nel pannello e' relativo
    # (href="preprint.pdf"), quindi dalla pagina inglese viene cercato in
    # en/: duplicare 380 KB e' piu' semplice che gestire due href diversi.
    f_pdf = os.path.join("build", "preprint.pdf")
    if os.path.exists(f_pdf):
        shutil.copy(f_pdf, os.path.join(out, "preprint.pdf"))
        shutil.copy(f_pdf, os.path.join(out, "en", "preprint.pdf"))
    else:
        print("[avviso] manca build/preprint.pdf: il link al preprint dara' 404")
    open(os.path.join(out, ".nojekyll"), "w").close()

    # --- inventario -------------------------------------------------------
    print(f"assemblata {out}/")
    print()
    tot = 0
    for d in sorted(os.listdir(os.path.join(out, "bundle", "comuni"))):
        p = os.path.join(out, "bundle", "comuni", d)
        if os.path.isdir(p):
            n = peso(p)
            tot += n
            print(f"  {d:<10} {mb(n):>10}")
    print(f"  {'totale':<10} {mb(peso(out)):>10}")
    print()
    print("  Ogni visitatore ne scarica ~2,5 MB: i blocchi non toccati")
    print("  non vengono mai letti (modello di costo, §7.2 del design).")

    LIMITE_PAGES = 25 * 1024 * 1024   # Cloudflare Pages: file singoli max 25 MiB
    grossi = [(os.path.join(r, f), os.path.getsize(os.path.join(r, f)))
              for r, _, fs in os.walk(out) for f in fs
              if os.path.getsize(os.path.join(r, f)) > LIMITE_PAGES]
    if grossi:
        print("\n[avviso] file oltre 25 MiB: Cloudflare Pages li rifiuta")
        for p, n in grossi:
            print(f"  {p} {mb(n)}")

    if args.cloudflare:
        import subprocess
        r = subprocess.run(["npx", "wrangler", "pages", "deploy", out,
                            "--project-name", args.progetto], cwd=RADICE)
        print("\nVerifica le richieste Range sul sito pubblicato:")
        print("  <dominio>/smoke.html   — Q5 deve costare ~0,9 MB e non 3")
        if r.returncode:
            raise SystemExit("wrangler ha fallito")
        return
    
    if not args.push:
        print(f"\nPer provare in locale:")
        print(f"  python build/serve_range.py --dir {out}")
        print(f"  http://localhost:8000/index.html")
        print(f"  http://localhost:8000/en/index.html   (inglese)")
        print(f"\nPer pubblicare: python build/deploy.py --cloudflare")
        return

    # --- pubblicazione ----------------------------------------------------
    repo = args.repo or esegui(["git", "remote", "get-url", "origin"], RADICE)
    print(f"\npubblico su {repo} ramo {args.branch}")

    esegui(["git", "init", "-q", "-b", "main"], out)
    esegui(["git", "add", "-A"], out)
    esegui(["git", "-c", "user.name=animarium",
            "-c", "user.email=animarium@local",
            "commit", "-qm", "deploy"], out)
    esegui(["git", "push", "-f", repo, f"main:{args.branch}"], out)
    shutil.rmtree(os.path.join(out, ".git"))

    nome = repo.split(":")[-1].replace(".git", "")
    utente, prog = nome.split("/")
    print(f"\nfatto (via storica gh-pages). Per servirlo, in Settings → Pages:")
    print(f"  Source: Deploy from a branch · Branch: {args.branch} · / (root)")
    print(f"  indirizzo: https://{utente.lower()}.github.io/{prog}/")
    print(f"\nVerifica che l'host supporti le richieste Range, altrimenti")
    print(f"DuckDB scarichera' i file interi:")
    print(f"  https://{utente.lower()}.github.io/{prog}/smoke.html")
    print(f"Nel pannello di rete del browser, Q5 deve costare ~0,7 MB e non 3.")
    print(f"\nLa via canonica e' invece: python build/deploy.py --cloudflare")


if __name__ == "__main__":
    main()
