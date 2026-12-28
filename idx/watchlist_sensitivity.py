"""Skor sensitivitas watch list terhadap jadwal pasar (BI/The Fed, rupiah, arus asing/MSCI).

Tiap faktor 0-3 (3 = paling sensitif/berisiko). Total 0-12. Bukan saran investasi.
Faktor kurs adalah penilaian manual (FX), faktor lain dihitung dari data/latest.csv.
"""
import os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WATCH = sorted(f[:-5] for f in os.listdir(f"{ROOT}/business-canvas") if f.endswith(".html"))

# Dampak rupiah melemah: 3 = rugi besar, 2 = rugi, 1 = netral, 0 = untung. Penilaian manual.
FX = {
    "CPIN": (3, "bahan baku pakan impor"), "JPFA": (3, "bahan baku pakan impor"),
    "UNVR": (2, "bahan baku & royalti impor"), "AUTO": (2, "komponen impor"),
    "GJTL": (3, "karet sintetis/minyak, beban dolar"), "ACES": (2, "barang dagangan impor"),
    "SMSM": (2, "bahan baku impor"), "CNMA": (2, "lisensi film dalam dolar"),
    "SCMA": (1, "biaya konten, iklan domestik"), "MARK": (2, "bahan baku impor"),
    "TOTL": (1, "konstruksi domestik"), "DMAS": (1, "properti domestik"),
    "SIDO": (1, "bahan baku mayoritas lokal"), "ULTJ": (2, "kemasan & susu impor"),
    "TLKM": (2, "belanja modal & utang valas"), "AKRA": (1, "campuran"),
    "PGAS": (1, "laporan USD, pendapatan USD"), "POWR": (1, "laporan USD"),
    "DKFT": (1, "ekspor nikel, utang tinggi"),
    "ADRO": (0, "pendapatan USD"), "ESSA": (0, "pendapatan USD"), "ELSA": (0, "harga minyak USD"),
    "PSAB": (0, "emas/ekspor USD"), "ANTM": (0, "ekspor komoditas"), "TAPG": (0, "ekspor CPO"),
    "AVIA": (1, "bahan baku sebagian impor"),
    "NCKL": (0, "penjualan nikel berbasis USD"), "AADI": (0, "pendapatan USD"),
    "BSSR": (0, "pendapatan USD"), "KKGI": (0, "pendapatan USD"),
    "ASGR": (2, "perangkat & barang TI impor"), "MPMX": (1, "beli motor dari AHM, domestik"),
}

def bucket(x, cuts, ascending=True):
    """Skor 0-3 dari tiga batas. NaN -> 1 (tidak diketahui)."""
    if pd.isna(x):
        return 1
    n = sum(x >= c for c in cuts) if ascending else sum(x <= c for c in cuts)
    return n

def compute():
    d = pd.read_csv(f"{ROOT}/data/latest.csv").set_index("Code")
    d = d.loc[[t for t in WATCH if t in d.index]]
    out = pd.DataFrame(index=d.index)
    out["Sektor"] = d["SubSectorName"]
    out["MCap_T"] = (d["Capitalization"] / 1e12).round(1)
    out["FreeFloat%"] = d["FreeFloatPct"].round(1)
    out["Beta"] = d["BetaOneYear"].round(2)
    out["DE%"] = d["Debt to Equity Calc"].round(0)
    out["1M%"] = (d["OneMonth"] * 100).round(1)
    rate = d["Debt to Equity Calc"].map(lambda x: bucket(x, (10, 30, 50)))
    rate = (rate + (d["Interest Coverage"] < 3).fillna(False).astype(int)).clip(upper=3)
    flow = d["FreeFloatPct"].map(lambda x: bucket(x, (30, 16, 10), ascending=False))
    flow = (flow + (d["Capitalization"] >= 5e13).astype(int)).clip(upper=3)
    out["S_Suku_bunga"] = rate
    out["S_Rupiah"] = [FX.get(t, (1, "?"))[0] for t in d.index]
    out["S_Arus_asing_MSCI"] = flow
    out["S_Beta_pasar"] = d["BetaOneYear"].map(lambda x: bucket(x, (0.6, 0.9, 1.2)))
    out["TOTAL_0_12"] = out[["S_Suku_bunga", "S_Rupiah", "S_Arus_asing_MSCI", "S_Beta_pasar"]].sum(axis=1)
    out["Catatan_FX"] = [FX.get(t, (1, "?"))[1] for t in d.index]
    return out.sort_values("TOTAL_0_12", ascending=False)


MARK_START, MARK_END = "<!--sensitivity-start-->", "<!--sensitivity-end-->"
SCORE_COLS = ["S_Suku_bunga", "S_Rupiah", "S_Arus_asing_MSCI", "S_Beta_pasar"]
HEAD = ["Emiten", "Sektor", "MCap (T)", "Free float %", "Beta", "D/E %", "1M %",
        "Suku bunga", "Rupiah", "Arus asing / MSCI", "Beta pasar", "Total", "Catatan kurs"]
HEAT = ["#f3f2ee", "#fbe9c6", "#f6c58a", "#e8896b"]  # skor 0..3


def section_html(out=None):
    out = compute() if out is None else out
    rows = []
    for code, r in out.iterrows():
        cells = [f"<b>{code}</b>", r["Sektor"], r["MCap_T"], r["FreeFloat%"], r["Beta"], r["DE%"], r["1M%"]]
        tds = "".join(f"<td>{'' if pd.isna(c) else c}</td>" for c in cells)
        tds += "".join(f'<td class="s" style="background:{HEAT[int(r[c])]}">{int(r[c])}</td>' for c in SCORE_COLS)
        tds += f'<td class="s"><b>{int(r["TOTAL_0_12"])}</b></td><td>{r["Catatan_FX"]}</td>'
        rows.append(f"<tr>{tds}</tr>")
    th = "".join(f"<th>{h}</th>" for h in HEAD)
    return (f'{MARK_START}<section><h2>Sensitivitas watch list terhadap jadwal pasar</h2>'
            '<p class="n">Skor 0-3 per faktor (3 = paling sensitif), total 0-12. Suku bunga: D/E dan interest coverage. '
            'Rupiah: penilaian manual. Arus asing/MSCI: free float kecil dan market cap besar. '
            'Sumber: data/latest.csv. Bukan saran investasi.</p>'
            f'<div style="overflow-x:auto"><table class="sens"><thead><tr>{th}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div></section>{MARK_END}')


STYLE = ('<style>h2{font-size:18px;margin:0 0 8px}.n{font-size:12px;color:#52514e;margin:0 0 12px}'
         '.sens{border-collapse:collapse;font-size:12px;width:100%}.sens th,.sens td{padding:4px 6px;'
         'border-bottom:1px solid #e8e7e3;text-align:right;white-space:nowrap}'
         '.sens th:first-child,.sens td:first-child,.sens th:nth-child(2),.sens td:nth-child(2),'
         '.sens th:last-child,.sens td:last-child{text-align:left}.sens td.s{text-align:center}</style>')


def inject(path):
    """Tambahkan/ganti bagian sensitivitas di laporan HTML (idempoten)."""
    import re
    html = open(path, encoding="utf-8").read()
    html = re.sub(re.escape(MARK_START) + ".*?" + re.escape(MARK_END), "", html, flags=re.S)
    if STYLE not in html:
        html = html.replace("</head>", STYLE + "</head>", 1)
    html = html.replace("</main>", section_html() + "</main>", 1)
    open(path, "w", encoding="utf-8").write(html)


def main():
    out = compute()
    os.makedirs(f"{ROOT}/reports", exist_ok=True)
    out.to_csv(f"{ROOT}/reports/watchlist_sensitivity.csv")
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    report = f"{ROOT}/reports/idx_report.html"
    if os.path.exists(report):
        inject(report)
    print(out.drop(columns=["Sektor"]).to_string())

if __name__ == "__main__":
    main()
