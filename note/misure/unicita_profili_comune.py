import glob, sys, pandas as pd
fr = []
for p in sorted(glob.glob(sys.argv[1] + "/*/pop.parquet")):
    d = pd.read_parquet(p, columns=["sesso","eta_anni","stato_civile","cittadinanza","istruzione","condizione"]); d["comune"] = p.split("/")[-2]; fr.append(d)
p = pd.concat(fr, ignore_index=True)
N = p.groupby("comune").size(); p["N"] = p.comune.map(N)
print("comuni:", len(N), " min", N.min(), " <500:", (N<500).sum(), " <1000:", (N<1000).sum(), " <2000:", (N<2000).sum(), " <5000:", (N<5000).sum())
print(N.sort_values().head(8).to_string())
b = pd.cut(p.N, [0,1000,2000,5000,15000,50000,1e9], labels=["<1000","1-2k","2-5k","5-15k","15-50k",">50k"])
for nome, k in {"C1 sesso+eta_anni+stato_civile": ["sesso","eta_anni","stato_civile"],
                "C1+cittadinanza+istruzione+condizione": ["sesso","eta_anni","stato_civile","cittadinanza","istruzione","condizione"]}.items():
    c = p.groupby(["comune"]+k, observed=True)[k[0]].transform("size")
    u = (c == 1)
    print(nome, "unici nel comune:", int(u.sum()), f"({u.mean():.1%})")
    print(pd.DataFrame({"comuni": p.groupby(b, observed=True).comune.nunique(), "individui": u.groupby(b, observed=True).size(), "unici": u.groupby(b, observed=True).sum(), "quota": u.groupby(b, observed=True).mean().round(3)}).to_string())
