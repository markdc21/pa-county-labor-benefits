"""Generate a packaged Tableau workbook (tableau/PA_Atlas.twbx) from tableau/county_metrics.csv.

Open it in Tableau Public (desktop) and use File > Save to Tableau Public to publish.
The workbook has three sheets (filled county map, county ranking, pay vs benefits) and a
dashboard where clicking a county on the map highlights it everywhere.
"""
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "tableau/county_metrics.csv"
OUT = ROOT / "tableau/PA_Atlas.twbx"
DS = "federated.pa_atlas"
CONN = "textscan.pa_atlas"


def tableau_type(dtype):
    if pd.api.types.is_integer_dtype(dtype):
        return "integer"
    if pd.api.types.is_float_dtype(dtype):
        return "real"
    return "string"


def ci(field, agg):
    """Column-instance name and XML for a field: agg 'none' (dimension) or 'sum'/'avg' (measure)."""
    if agg == "none":
        return f"[none:{field}:nk]", (f"<column-instance column='[{field}]' derivation='None' "
                                      f"name='[none:{field}:nk]' pivot='key' type='nominal' />")
    return f"[{agg}:{field}:qk]", (f"<column-instance column='[{field}]' derivation='{agg.capitalize()}' "
                                   f"name='[{agg}:{field}:qk]' pivot='key' type='quantitative' />")


def column_decl(name, dtype):
    t = tableau_type(dtype)
    role, kind = ("measure", "quantitative") if t in ("integer", "real") else ("dimension", "nominal")
    extra = ""
    if name == "county":
        extra = " semantic-role='[County].[Name]'"
    elif name == "state":
        extra = " semantic-role='[State].[Name]'"
    caption = name.replace("_", " ").capitalize()
    return (f"<column caption='{escape(caption)}' datatype='{t}' name='[{name}]' role='{role}' "
            f"type='{kind}'{extra} />")


def worksheet(name, df, fields, rows, cols, mark, encodings, sort=None):
    cols_xml = "\n".join(column_decl(f, df[f].dtype) for f in fields if f in df)
    gen = ""
    if "Latitude (generated)" in rows:
        gen = ("<column caption='Latitude (generated)' datatype='real' name='[Latitude (generated)]' role='measure' "
               "type='quantitative' />\n<column caption='Longitude (generated)' datatype='real' "
               "name='[Longitude (generated)]' role='measure' type='quantitative' />")
    instances = "\n".join(x for _, x in encodings.get("_instances", []))
    enc = "\n".join(f"<{k} column='[{DS}].{v}' />" for k, v in encodings["list"])
    sort_xml = (f"<computed-sort column='[{DS}].{sort[0]}' direction='DESC' using='[{DS}].{sort[1]}' />"
                if sort else "")
    return f"""
    <worksheet name='{escape(name)}'>
      <table>
        <view>
          <datasources><datasource caption='PA county metrics' name='{DS}' /></datasources>
          <datasource-dependencies datasource='{DS}'>
            {cols_xml}
            {gen}
            {instances}
          </datasource-dependencies>
          {sort_xml}
          <aggregation value='true' />
        </view>
        <style />
        <panes>
          <pane selection-relaxation-option='selection-relaxation-allow'>
            <view><breakdown value='auto' /></view>
            <mark class='{mark}' />
            <encodings>
              {enc}
            </encodings>
          </pane>
        </panes>
        <rows>{rows}</rows>
        <cols>{cols}</cols>
      </table>
      <simple-id uuid='{{{abs(hash(name)) % 10**8:08d}-0000-4000-8000-000000000000}}' />
    </worksheet>"""


def main():
    df = pd.read_csv(CSV, dtype={"area_fips": str})
    relation_cols = "\n".join(
        f"<column datatype='{tableau_type(df[c].dtype)}' name='{escape(c)}' ordinal='{i}' />"
        for i, c in enumerate(df.columns))
    ds_cols = "\n".join(column_decl(c, df[c].dtype) for c in df.columns)

    county, county_x = ci("county", "none")
    state, state_x = ci("state", "none")
    arche, arche_x = ci("archetype", "none")
    vit, vit_x = ci("vitality_index", "sum")
    pay, pay_x = ci("avg_annual_pay_2024", "sum")
    ben, ben_x = ci("est_total_benefits_hr", "sum")
    emp, emp_x = ci("employment_2024", "sum")
    rank, rank_x = ci("vitality_rank", "sum")
    unemp, unemp_x = ci("unemp_rate_2024_avg", "sum")
    growth, growth_x = ci("job_growth_2019_2024", "sum")

    map_sheet = worksheet(
        "Vitality map", df,
        ["county", "state", "vitality_index", "vitality_rank", "archetype", "avg_annual_pay_2024",
         "est_total_benefits_hr", "unemp_rate_2024_avg", "job_growth_2019_2024"],
        f"[{DS}].[Latitude (generated)]", f"[{DS}].[Longitude (generated)]", "Multipolygon",
        {"_instances": [(county, county_x), (state, state_x), (vit, vit_x), (rank, rank_x), (arche, arche_x),
                        (pay, pay_x), (ben, ben_x), (unemp, unemp_x), (growth, growth_x)],
         "list": [("color", vit), ("lod", county), ("lod", state), ("tooltip", rank), ("tooltip", arche),
                  ("tooltip", pay), ("tooltip", ben), ("tooltip", unemp), ("tooltip", growth)]})
    rank_sheet = worksheet(
        "County ranking", df, ["county", "vitality_index", "archetype"],
        f"[{DS}].{county}", f"[{DS}].{vit}", "Bar",
        {"_instances": [(county, county_x), (vit, vit_x), (arche, arche_x)],
         "list": [("color", arche), ("text", vit)]}, sort=(county, vit))
    scatter = worksheet(
        "Pay vs benefits", df, ["county", "avg_annual_pay_2024", "est_total_benefits_hr", "archetype",
                                "employment_2024"],
        f"[{DS}].{ben}", f"[{DS}].{pay}", "Circle",
        {"_instances": [(county, county_x), (pay, pay_x), (ben, ben_x), (arche, arche_x), (emp, emp_x)],
         "list": [("color", arche), ("size", emp), ("lod", county)]})

    title = "Pennsylvania Jobs, Pay &amp; Benefits Atlas · 67 counties · BLS QCEW, LAUS, ECEC"
    xml = f"""<?xml version='1.0' encoding='utf-8' ?>
<workbook source-build='2024.2.0 (20242.24.0807.0327)' source-platform='win' version='18.1'
          xmlns:user='http://www.tableausoftware.com/xml/user'>
  <preferences />
  <datasources>
    <datasource caption='PA county metrics' inline='true' name='{DS}' version='18.1'>
      <connection class='federated'>
        <named-connections>
          <named-connection caption='county_metrics' name='{CONN}'>
            <connection class='textscan' directory='Data/tableau' filename='county_metrics.csv' password='' server='' />
          </named-connection>
        </named-connections>
        <relation connection='{CONN}' name='county_metrics.csv' table='[county_metrics#csv]' type='table'>
          <columns character-set='UTF-8' header='yes' locale='en_US' separator=','>
            {relation_cols}
          </columns>
        </relation>
      </connection>
      {ds_cols}
    </datasource>
  </datasources>
  <worksheets>
    {map_sheet}
    {rank_sheet}
    {scatter}
  </worksheets>
  <dashboards>
    <dashboard name='PA Atlas'>
      <style />
      <size maxheight='900' maxwidth='1300' minheight='900' minwidth='1300' />
      <zones>
        <zone h='100000' id='1' type-v2='layout-basic' w='100000' x='0' y='0'>
          <zone h='7000' id='2' type-v2='text' w='100000' x='0' y='0'>
            <formatted-text><run fontsize='18' bold='true'>{title}</run></formatted-text>
          </zone>
          <zone h='55000' id='3' name='Vitality map' w='62000' x='0' y='7000' />
          <zone h='93000' id='4' name='County ranking' w='38000' x='62000' y='7000' />
          <zone h='38000' id='5' name='Pay vs benefits' w='62000' x='0' y='62000' />
        </zone>
      </zones>
    </dashboard>
  </dashboards>
  <actions>
    <action caption='Highlight county' name='[Action1_highlight]'>
      <activation auto-clear='true' type='on-select' />
      <source dashboard='PA Atlas' type='sheet' worksheet='Vitality map' />
      <command command='tsc:brush'>
        <param name='field-captions' value='County' />
        <param name='target' value='PA Atlas' />
      </command>
    </action>
  </actions>
  <windows>
    <window class='dashboard' maximized='true' name='PA Atlas' />
    <window class='worksheet' name='Vitality map' />
    <window class='worksheet' name='County ranking' />
    <window class='worksheet' name='Pay vs benefits' />
  </windows>
</workbook>
"""
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("PA_Atlas.twb", xml)
        z.write(CSV, "Data/tableau/county_metrics.csv")
    (ROOT / "tableau/PA_Atlas.twb.xml").write_text(xml)  # readable copy for review on GitHub
    print("wrote", OUT)


if __name__ == "__main__":
    main()
