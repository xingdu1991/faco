import csv
import json
import tempfile
import unittest
from pathlib import Path

from provenance.staging_refresh import (
    ASSET_MAP, HISTORY_MAP, NOTE_FIELDS, BASE_TABLES, GRAPH, REPLAY_RULES, check_replay, derive, digest, forecast,
    forecast_totals, graph_with_capacity, stage, update_assets, update_history,
    update_models, model_projection_changes,
)
from provenance.refresh_audit import load_csv

ROOT=Path(__file__).resolve().parents[1]


def asset(name="A", current="10"):
    return dict(asset_id="a",name=name,country="United States of America",
                owner_raw="Lab #confident",users_raw="Lab #confident",
                current_h100e=current,current_power_mw="2",snapshot_id="old")


def history(dt, value, **kw):
    return dict(asset_id="a",name="A",valid_time=dt,h100e=value,it_power_mw="1",
                power_mw="2",buildings_operational="1",construction_status="estimate",
                snapshot_id="old",observation_time="2026-12-14 00:00:00+00:00",
                as_of_date="2026-12-14",
                temporal_status="future_dated" if dt>"2026-12-14" else "historical_dated",**kw)


def observation(name="A"):
    return dict(date="2022-12-01",lab="Lab",region="Unknown",metric="training_compute",
                value="1e24",unit="FLOP",status="published",evidence="dataset_reported",
                source="https://epoch.ai/data/ai-models",asset_id=f"model:Lab:{name}:2022-12-01",
                notes=json.dumps({"model":name}))


def source_model(name="A",dt="2022-12-01",value="1e24",lab="Lab"):
    return {"Model":name,"Organization":lab,"Publication date":dt,"Training compute (FLOP)":value,
            "Reference":"","Link":"","Training compute notes":"","Finetune compute notes":"",
            "Post-training compute notes":""}


class StagingRefreshTests(unittest.TestCase):
    def test_complete_legacy_derived_replay(self):
        base={n:load_csv(ROOT/"data"/(n+".csv"))[2] for n in BASE_TABLES}
        dates=sorted({r["date"] for r in base["datacenter_forecast"]})
        replay=derive(base,base["datacenter_assets"],base["datacenter_history_classified"],
                      base["datacenter_relationships"],dates,dates[0])
        for n in REPLAY_RULES:
            self.assertEqual(check_replay(base[n],replay[n],*REPLAY_RULES[n]),len(base[n]))
        graph_with_capacity((ROOT/"data"/GRAPH).read_bytes(),base["datacenter_assets"],verify=True)

    def test_forecast_uses_only_future_known_milestones(self):
        h=[history("2026-12-10","99"),history("2027-01-15","20"),history("2027-02-10","")]
        site=forecast([asset()],h,["2026-12-14","2027-01-31","2027-02-28"],"2026-12-14")
        self.assertEqual([r["h100e"] for r in site],["10","20","20"])
        self.assertEqual([r["capacity_date"] for r in site],["2026-12-14","2027-01-15","2027-01-15"])
        country,global_=forecast_totals(site)
        self.assertEqual([r["h100e"] for r in country],["10","20","20"])
        self.assertEqual(global_[-1]["projected_sites"],"1")
        self.assertEqual(global_[-1]["growth_multiple"],"2")

    def test_model_reconstruct_exact_cohort_and_reject_ambiguity(self):
        base=[observation()]
        src=[source_model(),source_model("B","2026-12-17","2e24"),
             source_model("Unknown","2026-12-18",""),source_model("No lab","2026-12-19","1e24","")]
        out,added=update_models(base,src,"2022-12-01","2026-12-22")
        self.assertEqual(added,1)
        self.assertEqual(model_projection_changes(base,out),
                         {"matched":1,"changed_compute":0,"changed_notes":0,"changed_other_metadata":0})
        with self.assertRaises(ValueError):
            update_models(base,src+[source_model("A",value="")],"2022-12-01","2026-12-22")
        with self.assertRaises(ValueError):
            update_models(base,src+[source_model("Forgotten","2022-12-01")],"2022-12-01","2026-12-22")

    def test_history_requires_retained_keys_and_reclassifies_by_cutoff(self):
        def point(dt):
            return {"Data center":"A","Date":dt,"H100 equivalents":"10","IT power (MW)":"1",
                    "Power (MW)":"2","Buildings operational":"1","Construction status":"estimate"}
        old=[history("2026-12-22","10")]
        result,added=update_history(old,[point("2026-12-22"),point("2027-01-01")],
                                    [asset()],"new","2026-12-22 01:00:00+00:00","2026-12-22")
        self.assertEqual(added,1)
        self.assertEqual([r["temporal_status"] for r in result],["historical_dated","future_dated"])
        with self.assertRaises(ValueError):
            update_history(old,[point("2027-01-01")],[asset()],"new","utc","2026-12-22")

    def test_asset_cohort_cannot_change(self):
        with self.assertRaises(ValueError):
            update_assets([asset()],[{"Name":"Different"}],"new")

    def test_stage_refuses_existing_checkout_and_unpinned_sources(self):
        plan=json.loads((ROOT/"provenance/staging_plan_2026-12-21.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp) / "raw"
            folder.mkdir()
            with self.assertRaisesRegex(ValueError,"new private directory"):
                stage(ROOT/"data",folder,plan,ROOT/"data"/"never")
            with self.assertRaisesRegex(ValueError,"new private directory"):
                stage(ROOT/"data",folder,plan,folder)
            for name in plan["source_sha256"]:
                (folder/name).write_text("not a candidate")
            destination=Path(tmp)/"must-not-exist-faco-stage"
            with self.assertRaisesRegex(ValueError,"SHA-256 mismatch"):
                stage(ROOT/"data",folder,plan,destination)
            self.assertFalse(destination.exists())

    def test_full_private_stage_with_reconstructed_synthetic_projection(self):
        base_dir=ROOT/"data"
        assets=load_csv(base_dir/"datacenter_assets.csv")[2]
        hist=load_csv(base_dir/"datacenter_history_classified.csv")[2]
        obs=load_csv(base_dir/"observations.csv")[2]
        cutoff=hist[0]["as_of_date"]
        from datetime import date,timedelta
        observed=(date.fromisoformat(cutoff)+timedelta(days=1)).isoformat()+"T00:00:00+00:00"
        def write(path,rows):
            with path.open("w",encoding="utf-8",newline="") as f:
                w=csv.DictWriter(f,fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            raw=root/"raw"
            raw.mkdir()
            write(raw/"data_centers.csv",[{"Name":a["name"],**{v:a[k] for k,v in ASSET_MAP.items()}}
                                          for a in assets])
            write(raw/"data_center_timelines.csv",[{"Data center":h["name"],"Date":h["valid_time"],
                                                   **{v:h[k] for k,v in HISTORY_MAP.items()}} for h in hist])
            model_rows=[]
            for r in obs:
                note=json.loads(r["notes"])
                model_rows.append({"Model":note["model"],"Organization":r["lab"],"Publication date":r["date"],
                                   "Training compute (FLOP)":r["value"],
                                   **{k:note.get(k,"") for k in NOTE_FIELDS}})
            write(raw/"all_ai_models.csv",model_rows)
            for name in ("gpu_clusters","data_centers_chip_quantities"):
                write(raw/(name+".csv"),[{"synthetic":"fixture"}])
            base_hashes={n:digest(base_dir/n) for n in [n+".csv" for n in BASE_TABLES]+[GRAPH]}
            source_hashes={p.name:digest(p) for p in raw.iterdir()}
            plan=dict(baseline_sha256=base_hashes,source_sha256=source_hashes,baseline_cutoff=cutoff,
                      source_observed_utc=observed,model_start_date=min(r["date"] for r in obs),
                      gpu_clusters_unchanged=True,previous_gpu_sha256=source_hashes["gpu_clusters.csv"])
            first,second=root/"first",root/"second"
            report=stage(base_dir,raw,plan,first)
            stage(base_dir,raw,plan,second)
            self.assertEqual(report["publication_status"],"blocked")
            self.assertEqual(report["source_only_timeline_keys"],0)
            self.assertEqual(report["additional_model_records"],0)
            self.assertEqual(report["candidate_rows"]["observations"],len(obs))
            self.assertEqual(report["model_projection_comparison"]["changed_notes"],0)
            for f in first.rglob("*"):
                if f.is_file():
                    self.assertEqual(f.read_bytes(),(second/f.relative_to(first)).read_bytes())
            with self.assertRaises(ValueError):
                stage(base_dir,raw,plan,first)
            self.assertEqual({n:digest(base_dir/n) for n in base_hashes},base_hashes)

    def test_baseline_replay_rejects_changed_numeric_value(self):
        with self.assertRaisesRegex(ValueError,"Baseline replay mismatch"):
            check_replay([{"id":"a","value":"1"}],[{"id":"a","value":"2"}],("id",),("value",))
