"""Rebuild a pinned fixed-cohort FACO candidate; never publish or overwrite data."""
import argparse
import csv
import hashlib
import json
import os
import shutil
import tempfile
from collections import defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from xml.etree import ElementTree as ET

from provenance.refresh_audit import load_csv
from provenance.snapshot import build_manifest

BASE_TABLES = (
    "datacenter_assets", "datacenter_history_classified", "datacenter_lifecycle",
    "datacenter_relationships", "datacenter_forecast", "country_compute_forecast",
    "global_compute_forecast", "lab_infrastructure_details", "lab_infrastructure_summary",
    "observations", "asset_match_candidates_v2",
)
GRAPH = "faco_dependency.graphml"
SOURCE_FILES = ("data_centers", "data_center_timelines", "data_centers_chip_quantities",
                "gpu_clusters", "all_ai_models")
ASSET_MAP = {
    "current_h100e": "Current H100 equivalents",
    "current_power_mw": "Current power (MW)",
    "owner_raw": "Owner", "users_raw": "Users", "sources": "Selected Sources",
    "calculation_source": "Calculations sheet", "country": "Country",
    "Current total capital cost (2025 USD billions)": "Current total capital cost (2025 USD billions)",
    **{k: k for k in ("Project", "Current chip types", "All chip types", "Investors",
                       "Construction companies", "Energy companies", "Address")},
}
HISTORY_MAP = {"h100e": "H100 equivalents", "it_power_mw": "IT power (MW)",
               "power_mw": "Power (MW)", "buildings_operational": "Buildings operational",
               "construction_status": "Construction status"}
SCENARIOS = {"confident_only": {"confident"}, "confident_and_likely": {"confident", "likely"},
             "all_reported": {"confident", "likely", "speculative", "unknown"}}
NOTE_FIELDS = ("Reference", "Link", "Training compute notes", "Finetune compute notes",
               "Post-training compute notes")
TOL = Decimal("1e-9")
NS = "http://graphml.graphdrawing.org/xmlns"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def num(value):
    if value == "":
        return None
    try:
        v = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError("Invalid numeric field") from exc
    require(v.is_finite() and v >= 0, "Invalid nonnegative numeric field")
    return v


def same_number(a, b):
    x, y = num(a), num(b)
    if x is None or y is None:
        return x is None and y is None
    return abs(x-y) <= max(Decimal("0.000001"), max(x,y)*TOL)


def index(rows, keys):
    result = {}
    for row in rows:
        k = tuple(row[col] for col in keys)
        require(all(v.strip() for v in k) and k not in result, "Missing/duplicate key")
        result[k] = row
    return result


def day(s):
    require(date.fromisoformat(s).isoformat() == s, "Invalid canonical date")
    return s


def rows_by_site(history):
    by_site = defaultdict(list)
    for r in history:
        by_site[r["asset_id"]].append(r)
    for rows in by_site.values():
        rows.sort(key=lambda r: r["valid_time"])
    return by_site


def lifecycle(assets, history):
    hist = rows_by_site(history)
    out = []
    for a in assets:
        rows = hist[a["asset_id"]]
        past = [r for r in rows if r["temporal_status"] == "historical_dated"]
        future = [r for r in rows if r["temporal_status"] == "future_dated"]
        first = next((r for r in future if (num(r["h100e"]) or 0) > 0), {})
        last = future[-1] if future else {}
        prev = past[-1] if past else {}
        current = num(a["current_h100e"])
        status = ("unknown" if current is None else "positive_capacity" if current > 0 else
                  "pre_operational_estimate" if first else "zero_capacity_unresolved")
        out.append(dict(asset_id=a["asset_id"], name=a["name"], country=a["country"],
                        capacity_status=status, current_h100e=a["current_h100e"],
                        current_power_mw=a["current_power_mw"],
                        latest_historical_date=prev.get("valid_time", ""),
                        latest_construction_status=prev.get("construction_status", ""),
                        first_positive_projection_date=first.get("valid_time", ""),
                        first_projected_h100e=first.get("h100e", ""),
                        first_projected_power_mw=first.get("power_mw", ""),
                        projection_evidence=first.get("construction_status", ""),
                        last_projection_date=last.get("valid_time", ""),
                        last_projected_h100e=last.get("h100e", ""), snapshot_id=a["snapshot_id"]))
    return out


def forecast(assets, history, dates, cutoff):
    require(dates and dates[0] == cutoff and dates == sorted(set(dates)), "Invalid forecast grid")
    hist = rows_by_site(history)
    out = []
    for a in assets:
        require(num(a["current_h100e"]) is not None, "Unknown baseline capacity")
        future = [r for r in hist[a["asset_id"]] if r["temporal_status"] == "future_dated"
                  and num(r["h100e"]) is not None]
        for dt in dates:
            candidates = [r for r in future if r["valid_time"] <= dt]
            last = candidates[-1] if candidates else None
            out.append(dict(asset_id=a["asset_id"], name=a["name"], country=a["country"],
                            date=dt, h100e=last["h100e"] if last else a["current_h100e"],
                            capacity_basis="source_projection" if last else "snapshot_baseline",
                            capacity_date=last["valid_time"] if last else cutoff,
                            snapshot_id=a["snapshot_id"]))
    return out


def forecast_totals(site_rows):
    country_groups, global_groups = defaultdict(list), defaultdict(list)
    for row in site_rows:
        country_groups[(row["date"],row["country"])].append(row)
        global_groups[row["date"]].append(row)
    def stats(rows):
        values = [num(r["h100e"]) for r in rows]
        known = [v for v in values if v is not None]
        require(len({r["asset_id"] for r in rows}) == len(rows), "Duplicate forecast site")
        return dict(h100e=str(sum(known)) if known else "", sites=str(len(rows)),
                    known_capacity_sites=str(len(known)))
    country = [dict(date=dt,country=c,**stats(rs)) for (dt,c),rs in sorted(country_groups.items())]
    total = []
    baseline = num(stats(global_groups[min(global_groups)])["h100e"])
    require(baseline is not None and baseline > 0, "Invalid global baseline")
    for dt, rs in sorted(global_groups.items()):
        s = stats(rs)
        total.append(dict(date=dt, **s,
                          positive_capacity_sites=str(sum(num(r["h100e"]) > 0 for r in rs)),
                          projected_sites=str(sum(r["capacity_basis"] == "source_projection" for r in rs)),
                          growth_multiple=str(num(s["h100e"])/baseline)))
    return country, total


def lab_tables(assets, relationships, summary_template):
    by_id = index(assets, ("asset_id",))
    index(relationships, ("asset_id","organization","role"))
    details = []
    for r in relationships:
        a = by_id[(r["asset_id"],)]
        require(r["asset_name"] == a["name"] and r["role"] in {"owner","user"}
                and r["source_confidence"] in SCENARIOS["all_reported"], "Invalid relationship")
        details.append(dict(r, country=a["country"], current_h100e=a["current_h100e"]))
    summary = []
    for row in summary_template:
        require(row["allocated_h100e"] == "", "Cannot infer allocated capacity")
        matches = {r["asset_id"]:r for r in details if r["organization"] == row["lab"]
                   and r["role"] == row["role"] and r["source_confidence"] in SCENARIOS[row["scenario"]]}
        known = [num(r["current_h100e"]) for r in matches.values()]
        values = [v for v in known if v is not None]
        summary.append(dict(row, site_count=str(len(matches)),
                            country_count=str(len({r["country"] for r in matches.values()})),
                            capacity_known_sites=str(len(values)),
                            associated_h100e=str(sum(values)) if values else ""))
    return details, summary


def matches_with_capacity(assets, matches):
    by_id = index(assets, ("asset_id",))
    result = []
    for r in matches:
        a = by_id[(r["site_id"],)]
        require(r["site_name"] == a["name"] and r["site_country"] == a["country"]
                and r["site_owner"] == a["owner_raw"], "Site match topology changed")
        result.append(dict(r, site_h100e=a["current_h100e"]))
    return result


def graph_with_capacity(data, assets, *, verify=False):
    root = ET.fromstring(data)
    keys = {k.attrib["attr.name"]:k.attrib["id"] for k in root.findall(f"{{{NS}}}key")
            if k.attrib.get("for") == "node"}
    graph = root.find(f"{{{NS}}}graph")
    by_id = index(assets, ("asset_id",))
    seen = set()
    for node in graph.findall(f"{{{NS}}}node"):
        elements = {e.attrib["key"]:e for e in node.findall(f"{{{NS}}}data")}
        if elements[keys["node_type"]].text != "data_center":
            continue
        aid = node.attrib["id"]
        a = by_id[(aid,)]
        require(aid not in seen and node.attrib["id"] == a["asset_id"]
                and elements[keys["label"]].text == a["name"], "Graph site mismatch")
        seen.add(aid)
        if verify:
            require(same_number(elements[keys["h100e"]].text,a["current_h100e"]),
                    "Graph baseline capacity mismatch")
        else:
            elements[keys["h100e"]].text = a["current_h100e"]
    require(seen == {a["asset_id"] for a in assets}, "Graph site cohort mismatch")
    ET.register_namespace("",NS)
    return ET.tostring(root,encoding="utf-8",xml_declaration=True)


def check_replay(actual, expected, keys, numeric=()):
    a, b = index(actual,keys), index(expected,keys)
    require(a.keys() == b.keys(), "Baseline replay key mismatch")
    for k, row in a.items():
        require(row.keys() == b[k].keys(), "Baseline replay schema mismatch")
        for col in row:
            require(same_number(row[col],b[k][col]) if col in numeric else row[col] == b[k][col],
                    f"Baseline replay mismatch in {col}")
    return len(a)


def derive(base, assets, history, relationships, dates, cutoff):
    life = lifecycle(assets,history)
    site = forecast(assets,history,dates,cutoff)
    country,total = forecast_totals(site)
    details,summary = lab_tables(assets,relationships,base["lab_infrastructure_summary"])
    matches = matches_with_capacity(assets,base["asset_match_candidates_v2"])
    return dict(datacenter_lifecycle=life,datacenter_forecast=site,country_compute_forecast=country,
                global_compute_forecast=total,lab_infrastructure_details=details,
                lab_infrastructure_summary=summary,asset_match_candidates_v2=matches)


REPLAY_RULES = {
    "datacenter_lifecycle": (("asset_id",), ("current_h100e","current_power_mw","first_projected_h100e",
                                           "first_projected_power_mw","last_projected_h100e")),
    "datacenter_forecast": (("asset_id","date"),("h100e",)),
    "country_compute_forecast": (("country","date"),("h100e",)),
    "global_compute_forecast": (("date",),("h100e","growth_multiple")),
    "lab_infrastructure_details": (("asset_id","organization","role"),("current_h100e",)),
    "lab_infrastructure_summary": (("lab","scenario","role"),("associated_h100e",)),
    "asset_match_candidates_v2": (("cluster_name","site_id"),("site_h100e",)),
}


def update_assets(base, source, snapshot):
    src = index(source,("Name",))
    require(set(src) == set(index(base,("name",))), "Site cohort changed; full rebuild required")
    result=[]
    for r in base:
        row=src[(r["name"],)]
        changes={k:row[v] for k,v in ASSET_MAP.items()}
        changes["country"]={"United States":"United States of America"}.get(changes["country"],changes["country"])
        for c in ("country","owner_raw","users_raw"):
            require(changes[c] == r[c], "Site topology changed; full rebuild required")
        for c in ("current_h100e","current_power_mw"):
            require(num(changes[c]) is not None,"Unknown current capacity/power")
        num(changes["Current total capital cost (2025 USD billions)"])
        result.append(dict(r,**changes,snapshot_id=snapshot))
    return result


def update_history(base, source, assets, snapshot, observed, cutoff):
    site=index(assets,("name",))
    src=index(source,("Data center","Date"))
    old=index(base,("name","valid_time"))
    require(old.keys() <= src.keys(),"Existing history key missing; review required")
    result=[]
    for (name,dt),r in src.items():
        day(dt)
        a=site[(name,)]
        values={k:r[v] for k,v in HISTORY_MAP.items()}
        for k in ("h100e","it_power_mw","power_mw","buildings_operational"):
            num(values[k])
        result.append(dict(asset_id=a["asset_id"],name=name,valid_time=dt,**values,
                           snapshot_id=snapshot,observation_time=observed,as_of_date=cutoff,
                           temporal_status="historical_dated" if dt<=cutoff else "future_dated"))
    return result, len(src.keys()-old.keys())


def model_key(row):
    return (json.loads(row["notes"])["model"],row["lab"],row["date"])


def update_models(base, source, start, cutoff):
    keys = [model_key(r) for r in base]
    require(len(set(keys)) == len(keys) and keys and min(k[2] for k in keys)==start,
            "Model baseline identity/window mismatch")
    latest=max(k[2] for k in keys)
    eligible={}
    complete_counts=defaultdict(int)
    for r in source:
        k=(r["Model"],r["Organization"],r["Publication date"])
        if not all(s.strip() for s in k):
            continue
        dt=day(k[2])
        if not start<=dt<=cutoff:
            continue
        complete_counts[k]+=1
        v=num(r["Training compute (FLOP)"])
        if v is None or v<=0:
            continue
        require(k not in eligible,"Ambiguous eligible model identity")
        eligible[k]=r
    require(all(complete_counts[k]==1 for k in eligible),"Ambiguous source identity for eligible model")
    require({k for k in eligible if k[2]<=latest}==set(keys),
            "Reconstructed historical model cohort differs; review inclusion rules")
    out=[]
    for k,r in sorted(eligible.items(),key=lambda x:(x[0][2],x[0][0],x[0][1]),reverse=True):
        model,lab,dt=k
        notes={"model":model,**{c:r[c] for c in NOTE_FIELDS if r[c]}}
        out.append(dict(date=dt,lab=lab,region="Unknown",metric="training_compute",
                        value=r["Training compute (FLOP)"],unit="FLOP",status="published",
                        evidence="dataset_reported",source="https://epoch.ai/data/ai-models",
                        asset_id=f"model:{lab}:{model}:{dt}",notes=json.dumps(notes,ensure_ascii=True)))
    require(len({r["asset_id"] for r in out})==len(out),"Ambiguous generated model asset ID")
    return out, len(eligible)-len(keys)


def model_projection_changes(base, candidate):
    old = index(base, ("asset_id",))
    new = index(candidate, ("asset_id",))
    require(old.keys() <= new.keys(), "Baseline model asset ID changed")
    return {"matched":len(old), "changed_compute":sum(
        not same_number(r["value"],new[k]["value"]) for k,r in old.items()),
        "changed_notes":sum(json.loads(r["notes"])!=json.loads(new[k]["notes"]) for k,r in old.items()),
        "changed_other_metadata":sum(any(r[c]!=new[k][c] for c in r if c not in {"value","notes"})
                                     for k,r in old.items())}


def write_csv(path, rows, columns):
    with path.open("x",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=columns,lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def stage(baseline_dir, raw_dir, plan, output):
    baseline_dir,raw_dir,output=(Path(p).resolve() for p in (baseline_dir,raw_dir,output))
    repo=Path(__file__).resolve().parents[1]
    require(not output.exists() and not any(output==p or p in output.parents
                                           for p in (repo,baseline_dir,raw_dir)),
            "Output must be a new private directory outside checkout and inputs")
    require(output.parent.is_dir(),"Output parent must exist")
    require(set(plan["baseline_sha256"])=={n+".csv" for n in BASE_TABLES}|{GRAPH},
            "Incomplete baseline pin")
    require(set(plan["source_sha256"])=={n+".csv" for n in SOURCE_FILES},"Incomplete source pin")
    for folder,hashes in ((baseline_dir,plan["baseline_sha256"]),(raw_dir,plan["source_sha256"])):
        for name,expected in hashes.items():
            require(digest(folder/name)==expected,f"SHA-256 mismatch: {name}")
    require(plan["gpu_clusters_unchanged"] is True,"GPU change requires match review")
    require(plan["source_sha256"]["gpu_clusters.csv"]==plan["previous_gpu_sha256"],
            "GPU clusters not byte-identical to prior audit")

    base, headers={},{}
    for n in BASE_TABLES:
        _,headers[n],base[n]=load_csv(baseline_dir/(n+".csv"))
    raw={n:load_csv(raw_dir/(n+".csv"))[2] for n in SOURCE_FILES}
    cutoff=day(plan["baseline_cutoff"])
    observed_dt=datetime.fromisoformat(plan["source_observed_utc"])
    require(observed_dt.utcoffset()==timezone.utc.utcoffset(observed_dt),"Timestamp must be UTC")
    next_cutoff=observed_dt.date().isoformat()
    require(next_cutoff>cutoff,"Candidate cutoff must follow baseline")
    snapshot=observed_dt.strftime("%Y%m%dT%H%M%S%fZ")
    observed=observed_dt.isoformat(sep=" ")
    dates=sorted({r["date"] for r in base["datacenter_forecast"]})
    require(dates[0]==cutoff and next_cutoff<dates[-1],"Unexpected forecast window")
    for r in base["datacenter_history_classified"]:
        require(r["as_of_date"]==cutoff and r["temporal_status"]==
                ("historical_dated" if day(r["valid_time"])<=cutoff else "future_dated"),
                "Baseline history temporal mismatch")
    graph=(baseline_dir/GRAPH).read_bytes()
    replay=derive(base,base["datacenter_assets"],base["datacenter_history_classified"],
                  base["datacenter_relationships"],dates,cutoff)
    replay_counts={n:check_replay(base[n],replay[n],*REPLAY_RULES[n]) for n in REPLAY_RULES}
    graph_with_capacity(graph,base["datacenter_assets"],verify=True)

    assets=update_assets(base["datacenter_assets"],raw["data_centers"],snapshot)
    history,added=update_history(base["datacenter_history_classified"],raw["data_center_timelines"],
                                 assets,snapshot,observed,next_cutoff)
    relationships=[dict(r,snapshot_id=snapshot) for r in base["datacenter_relationships"]]
    models,added_models=update_models(base["observations"],raw["all_ai_models"],
                                      plan["model_start_date"],next_cutoff)
    candidate=derive(base,assets,history,relationships,[next_cutoff]+[d for d in dates if d>next_cutoff],
                     next_cutoff)
    candidate.update(datacenter_assets=assets,datacenter_history_classified=history,
                     datacenter_relationships=relationships,observations=models)
    # Hash verification is repeated before output in case an input changed during processing.
    for folder,hashes in ((baseline_dir,plan["baseline_sha256"]),(raw_dir,plan["source_sha256"])):
        for name,expected in hashes.items():
            require(digest(folder/name)==expected,f"Input changed during staging: {name}")
    # Exclusive creation, no partial output if generation fails.
    temp=Path(tempfile.mkdtemp(prefix=".faco-stage-",dir=output.parent))
    try:
        data=temp/"data"
        data.mkdir(mode=0o700)
        for n in BASE_TABLES:
            write_csv(data/(n+".csv"),candidate[n],headers[n])
        (data/GRAPH).write_bytes(graph_with_capacity(graph,assets))
        manifest=build_manifest(data)
        report=dict(kind="private_reconstructed_projection", publication_status="blocked",
                    snapshot_id=snapshot, cutoff=next_cutoff,
                    baseline_replay_rows=replay_counts, input_pins=plan,
                    source_only_timeline_keys=added, additional_model_records=added_models,
                    model_projection_comparison=model_projection_changes(base["observations"],models),
                    candidate_rows={n:len(rs) for n,rs in candidate.items()},
                    candidate_manifest=manifest,
                    baseline_global_h100e=base["global_compute_forecast"][0]["h100e"],
                    candidate_global_h100e=candidate["global_compute_forecast"][0]["h100e"])
        (temp/"STAGING_REPORT.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
        # Reserve destination exclusively. No existing directory can be replaced.
        output.mkdir(mode=0o700)
        try:
            for child in temp.iterdir():
                os.rename(child,output/child.name)
        except Exception:
            shutil.rmtree(output)
            raise
        return report
    finally:
        shutil.rmtree(temp)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--raw",type=Path,required=True)
    p.add_argument("--plan",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    report=stage(a.baseline,a.raw,json.loads(a.plan.read_text(encoding="utf-8")),a.output)
    print(json.dumps({k:report[k] for k in ("publication_status","snapshot_id","baseline_replay_rows",
                                          "source_only_timeline_keys","additional_model_records",
                                          "candidate_rows","baseline_global_h100e","candidate_global_h100e")},indent=2))

if __name__=="__main__":
    main()
