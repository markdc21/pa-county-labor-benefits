"""Download the raw BLS data used in this project into data/raw/.

Sources (all public, no API key needed):
  * QCEW open-data CSV API     https://data.bls.gov/cew/data/api/{year}/a/...
  * LAUS via BLS Public API v1 https://api.bls.gov/publicAPI/v1/timeseries/data/
  * ECEC news-release tables   https://www.bls.gov/news.release/ecec.t04.htm (and t01, t07)

BLS blocks requests without a descriptive User-Agent, so set one with your contact
email first:   export BLS_USER_AGENT="pa-county-atlas (you@example.com)"

The repository already ships with the snapshot pulled in December 2026, so you only
need this script to refresh the data.
"""
import csv
import io
import json
import os
import time
from pathlib import Path
from urllib.request import Request, urlopen

import pandas as pd

RAW = Path(__file__).resolve().parents[1] / "data/raw"
UA = os.environ.get("BLS_USER_AGENT", "pa-county-atlas (set BLS_USER_AGENT)")
QCEW = "https://data.bls.gov/cew/data/api"
PA_COUNTIES = [f"42{i:03d}" for i in range(1, 134, 2)]  # 67 counties, odd FIPS 001-133


def get(url, data=None, headers=None):
    req = Request(url, data=data, headers={"User-Agent": UA, **(headers or {})})
    for attempt in range(4):
        try:
            with urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8")
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def read_qcew(url):
    return pd.read_csv(io.StringIO(get(url)), dtype={"area_fips": str, "own_code": str,
                                                    "industry_code": str, "agglvl_code": str})


def fetch_qcew_totals(years=range(2014, 2025)):
    """All-ownership county totals (industry 10) for every PA county plus the state."""
    rows = []
    for y in years:
        df = read_qcew(f"{QCEW}/{y}/a/industry/10.csv")
        pa = df[df["area_fips"].str.startswith("42") & (df["own_code"] == "0")
                & ~df["area_fips"].str.endswith("999")]
        rows.append(pa[["area_fips", "year", "annual_avg_estabs", "annual_avg_emplvl", "avg_annual_pay"]])
    pd.concat(rows).to_csv(RAW / "qcew_county_totals_2014_2024.csv", index=False)


def fetch_qcew_county_files(base_year=2019, year=2024):
    """Private-sector NAICS sectors (agglvl 74) and ownership totals (agglvl 71)."""
    sectors, owners = {}, []
    for y in (base_year, year):
        for fips in PA_COUNTIES:
            df = read_qcew(f"{QCEW}/{y}/a/area/{fips}.csv")
            sec = df[(df["own_code"] == "5") & (df["agglvl_code"] == "74")
                     & (df["disclosure_code"] != "N") & (df["annual_avg_emplvl"] > 0)]
            for _, r in sec.iterrows():
                key = (fips, r["industry_code"][:2])
                d = sectors.setdefault(key, {})
                if y == year:
                    d.update(emp_2024=r["annual_avg_emplvl"], avg_annual_pay_2024=r["avg_annual_pay"],
                             lq_emp_2024=r["lq_annual_avg_emplvl"])
                else:
                    d["emp_2019"] = r["annual_avg_emplvl"]
            if y == year:
                o = df[df["agglvl_code"] == "71"]
                owners.append(o[["area_fips", "own_code", "annual_avg_emplvl", "avg_annual_pay"]])
            time.sleep(0.2)
    out = pd.DataFrame([{"area_fips": k[0], "naics_sector": k[1], **v} for k, v in sorted(sectors.items())])
    out = out[["area_fips", "naics_sector", "emp_2024", "avg_annual_pay_2024", "lq_emp_2024", "emp_2019"]]
    out.to_csv(RAW / "qcew_county_private_sector_2019_2024.csv", index=False)
    pd.concat(owners).to_csv(RAW / "qcew_county_ownership_2024.csv", index=False)


def fetch_county_names():
    df = pd.read_csv(io.StringIO(get("https://data.bls.gov/cew/doc/titles/area/area_titles.csv")), dtype=str)
    df = df[df["area_fips"].isin(PA_COUNTIES)].drop_duplicates("area_fips")
    df["county"] = df["area_title"].str.replace(" County, Pennsylvania", "", regex=False)
    df[["area_fips", "county"]].to_csv(RAW / "pa_counties.csv", index=False)


def fetch_laus(year=2024):
    """Unemployment rate (measure 03) for each county: annual average of the 12 months + latest month."""
    rows = []
    for i in range(0, len(PA_COUNTIES), 25):  # v1 API: 25 series per request
        ids = [f"LAUCN{f}0000000003" for f in PA_COUNTIES[i:i + 25]]
        body = json.dumps({"seriesid": ids, "startyear": str(year), "endyear": str(year + 2)}).encode()
        res = json.loads(get("https://api.bls.gov/publicAPI/v1/timeseries/data/", body,
                             {"Content-Type": "application/json"}))
        for s in res["Results"]["series"]:
            months = [float(d["value"]) for d in s["data"] if d["year"] == str(year) and d["period"] < "M13"]
            latest = s["data"][0]
            rows.append({"area_fips": s["seriesID"][5:10], "unemp_rate_2024_avg": round(sum(months) / len(months), 2),
                         "months_2024": len(months), "latest_period": latest["year"] + latest["period"],
                         "unemp_rate_latest": latest["value"]})
    pd.DataFrame(rows).to_csv(RAW / "laus_county_unemployment.csv", index=False)


def fetch_ecec():
    """ECEC tables are HTML. pandas.read_html pulls them; cost columns are every other column."""
    t4 = pd.read_html(io.StringIO(get("https://www.bls.gov/news.release/ecec.t04.htm")))[0]
    t7 = pd.read_html(io.StringIO(get("https://www.bls.gov/news.release/ecec.t07.htm")))[0]
    cols = ["total_comp", "wages", "total_benefits", "paid_leave", "supplemental_pay",
            "insurance", "retirement", "legally_required"]

    def tidy(t, keep):
        t = t.iloc[:, [0] + list(range(1, 17, 2))]
        t.columns = ["series"] + cols
        t["series"] = t["series"].str.replace(r"\(\d\)", "", regex=True).str.strip()
        t = t[t["series"].isin(keep)].drop_duplicates("series")
        for c in cols:
            t[c] = pd.to_numeric(t[c].astype(str).str.replace(r"\(\d\)", "", regex=True), errors="coerce")
        return t

    industries = [l.strip() for l in open(RAW / "ecec_private_industry_2026q2.csv").read().splitlines()[1:]]
    keep = [next(csv.reader([l]))[0] for l in industries]
    tidy(t4, keep).rename(columns={"series": "industry"}).to_csv(RAW / "ecec_private_industry_latest.csv", index=False)
    tidy(t7, ["Northeast", "New England", "Middle Atlantic", "South", "Midwest", "West"]) \
        .rename(columns={"series": "area"}).to_csv(RAW / "ecec_region_latest.csv", index=False)


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    fetch_county_names()
    fetch_qcew_totals()
    fetch_qcew_county_files()
    fetch_laus()
    fetch_ecec()
    print("Raw data refreshed in", RAW)
