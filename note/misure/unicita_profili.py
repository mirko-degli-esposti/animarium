import glob, sys, pandas as pd, numpy as np
base = sys.argv[1]
cols = ["sezione","sesso","eta","eta_anni","quinq","stato_civile","cittadinanza","paese","istruzione","condizione"]
fr = []
for p in sorted(glob.glob(base + "/*/pop.parquet")):
    d = pd.read_parquet(p, columns=cols); d["comune"] = p.split("/")[-2]; fr.append(d)
p = pd.concat(fr, ignore_index=True)
print("comuni", p.comune.nunique(), "individui", len(p))
print("sezione nulla:", p.sezione.isna().sum(), " comuni con una sola 'sezione':",
      (p.groupby("comune").sezione.nunique(dropna=False) == 1).sum())
p["sez"] = p.comune + "|" + p.sezione.astype(str)
n = p.groupby("sez").size()
print("sezioni", len(n), " mediana abitanti", n.median())
for s in (10, 20, 50, 100):
    print(f"  sezioni con <{s} abitanti: {(n < s).sum()} ({(n < s).mean():.1%}), individui {n[n < s].sum()}")
p["n_sez"] = p.sez.map(n)
chiavi = {
 "A sesso+quinquennio": ["sesso","quinq"],
 "B sesso+eta_anni": ["sesso","eta_anni"],
 "C B+stato_civile": ["sesso","eta_anni","stato_civile"],
 "D C+cittadinanza": ["sesso","eta_anni","stato_civile","cittadinanza"],
 "E D+istruzione+condizione (scheda intera)": ["sesso","eta_anni","stato_civile","cittadinanza","istruzione","condizione"],
 "F sesso+paese (solo stranieri)": ["sesso","paese"],
}
for nome, k in chiavi.items():
    q = p[p.cittadinanza != "ITL"] if nome.startswith("F") else p
    c = q.groupby(["sez"] + k, dropna=False).size().rename("c").reset_index()
    u = c[c.c == 1]
    sez_u = u.sez.nunique()
    print(f"{nome}: individui unici {len(u)} ({len(u)/len(p):.1%} del totale), "
          f"sezioni con almeno uno {sez_u} ({sez_u/len(n):.1%})")
    if nome[0] in "BE":
        m = q.merge(c, on=["sez"] + k); m["u"] = m.c == 1
        b = pd.cut(m.n_sez, [0,20,50,100,200,500,1e9], labels=["<=20","21-50","51-100","101-200","201-500",">500"])
        print(m.groupby(b, observed=True).u.agg(["size","mean"]).rename(columns={"size":"individui","mean":"quota unici"}).to_string())
