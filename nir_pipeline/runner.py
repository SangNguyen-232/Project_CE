"""Explicit orchestration. Never overwrite raw or an earlier run directory."""
import json
import logging
from pathlib import Path
from . import __version__
from .config import load_config
from .core import process_records
from .references import compute_absorbance
from .schema import read_csv
from .provenance import sha256,write_json,write_csv,environment,code_identity,utc_now

LOG=logging.getLogger(__name__)


def run(input_path,config_path,output_dir,data_source="simulation",allow_provisional=False,plots=False):
    input_path=Path(input_path);config_path=Path(config_path);out=Path(output_dir)
    config=load_config(config_path);profile_path=config_path.parent/config["calibration"]["noise_profile"]
    if data_source not in {"simulation","real"}: raise ValueError("Explicit simulation/real source required")
    if config["status"]=="CALIBRATED":
        if not config["hardware"]["verified"] or not profile_path.is_file():
            raise ValueError("Calibrated runs require verified hardware and empirical noise profile")
        profile=json.loads(profile_path.read_text())
        if profile.get("status")!="EMPIRICAL" or profile.get("config_version")!=config["config_version"]:
            raise ValueError("Empirical profile/config mismatch")
    if data_source=="real" and config["status"]!="CALIBRATED" and not allow_provisional:
        raise ValueError("Real pilot requires --allow-provisional until calibrated; outputs stay provisional")
    original_hash=sha256(input_path)
    records,invalid=read_csv(input_path,2)
    if out.exists() and any(out.iterdir()): raise FileExistsError("Output directory must be empty/new")
    out.mkdir(parents=True,exist_ok=True)
    frames,groups,comparisons=process_records(records,config,invalid)
    references,absorbance=compute_absorbance(groups,config)
    tables={"invalid_records.csv":invalid,"frame_qc.csv":frames,"sample_summary.csv":groups,
        "reference_summary.csv":references,"absorbance_summary.csv":absorbance,"comparator_points.csv":comparisons,
        "clean_dataset.csv":[r for r in frames if r["accepted_for_analysis"] and r["sample_type"]!="AIR"],
        "rejected_log.csv":[r for r in frames if r["frame_decision"]=="REJECT"]}
    for name,rows in tables.items():
        columns=list(dict.fromkeys(k for row in rows for k in row)) or {
            "invalid_records.csv":["source_line","reason","raw_record"],"reference_summary.csv":["group_id","reference_flags"],
            "absorbance_summary.csv":["group_id","calculation_flags"],
            "comparator_points.csv":["group_id","run_order","channel","P0_mv","P1_ma_mv","P2_sg_mv"],
        }.get(name,["status"])
        write_csv(out/name,rows,columns)
    write_json(out/"config_used.json",config)
    if plots: plot_qc(frames,groups,out,data_source,config["status"])
    assert sha256(input_path)==original_hash,"Raw input changed"
    manifest={"pipeline_version":__version__,"created_at_utc":utc_now(),"data_source":data_source,
        "run_status":"COMPLETE" if records else "FAILED_NO_VALID_RECORDS",
        "parameter_status":config["status"],"scientifically_validated":False,
        "validation_note":"Acceptance is algorithmic; no clinical/hardware validation inferred.",
        "input_path":str(input_path.resolve()),"input_sha256":original_hash,"config_sha256":sha256(config_path),
        "noise_profile_sha256":sha256(profile_path) if profile_path.is_file() else None,
        "counts":{"valid_records":len(records),"invalid_records":len(invalid),
            "frames_kept":sum(r["frame_decision"]=="KEEP" for r in frames),
            "frames_rejected":sum(r["frame_decision"]=="REJECT" for r in frames),"groups":len(groups),
            "groups_accepted":sum(g["group_decision"]=="ACCEPTED" for g in groups),
            "groups_remeasure":sum(g["group_decision"]=="REMEASURE" for g in groups),
            "absorbance_calculated":sum(a["calculation_decision"]=="CALCULATED" for a in absorbance)},
        "hardware_declared":config["hardware"],"environment":environment(),**code_identity(),
        "output_sha256":{p.name:sha256(p) for p in sorted(out.iterdir()) if p.is_file()}}
    write_json(out/"manifest.json",manifest);LOG.info("P0 %s: %s",manifest["run_status"],manifest["counts"])
    if not records: raise ValueError("No valid v2 observations; quarantine and failure manifest written")
    return frames,groups,references,absorbance,manifest


def plot_qc(frames,groups,out,data_source,status):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,1,figsize=(12,8),layout="constrained")
    for group in groups:
        rows=[r for r in frames if r["group_id"]==group["group_id"]]
        t=[(r["dev_ts_ms"]-rows[0]["dev_ts_ms"])/1000 for r in rows]
        axes[0].plot(t,[r["I940_mv"] for r in rows],".-",label=group["sample_id"])
        bad=[i for i,r in enumerate(rows) if r["frame_decision"]=="REJECT"]
        axes[0].scatter([t[i] for i in bad],[rows[i]["I940_mv"] for i in bad],marker="x",color="red")
    axes[0].set(title="S940 after dark correction; x = rejected",xlabel="Time within group (s)",ylabel="I940 (mV)")
    axes[0].legend(fontsize=6,ncol=3)
    axes[1].bar(range(len(groups)),[g["n_valid"] for g in groups])
    axes[1].set(xticks=range(len(groups)),xticklabels=[g["sample_id"] for g in groups],
        xlabel="Acquisition group",ylabel="Original valid frames (count)",title="Retention before smoothing")
    axes[1].tick_params(axis="x",rotation=65,labelsize=7)
    fig.suptitle(f"NIR P0 v2 | source={data_source} | parameters={status} | NOT empirically validated")
    fig.savefig(out/"pipeline_qc.png",dpi=140);plt.close(fig)
