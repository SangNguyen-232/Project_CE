"""Time/configuration-matched water brackets; concentration is never a selector."""
import math
from .schema import CHANNELS

MATCH_KEYS=("session_id","boot_id","pga_mv","config_version","fw_version","tsl2591_gain","tsl2591_integration_ms")


def compute_absorbance(groups,config):
    water=[g for g in groups if g["sample_type"]=="WATER_BRACKET"]
    references=[]; results=[]
    for sample in groups:
        if sample["sample_type"]!="STANDARD": continue
        base={k:sample[k] for k in ("group_id","sample_id","session_id","boot_id","batch_id","concentration")}
        flags=[]
        candidates=[g for g in water if all(g[k]==sample[k] for k in MATCH_KEYS)]
        before=[g for g in candidates if g["end_ms"]<sample["start_ms"]]
        after=[g for g in candidates if g["start_ms"]>sample["end_ms"]]
        left=max(before,key=lambda g:g["end_ms"]) if before else None
        right=min(after,key=lambda g:g["start_ms"]) if after else None
        ref={**base,"reference_flags":flags,"left_reference_id":left["group_id"] if left else None,
             "right_reference_id":right["group_id"] if right else None,"method":"BRACKET_LINEAR"}
        if sample["group_decision"]!="ACCEPTED": flags.append("GROUP_REMEASURE")
        if left is None or right is None: flags.append("REFERENCE_MISSING")
        elif left["group_decision"]!="ACCEPTED" or right["group_decision"]!="ACCEPTED": flags.append("REFERENCE_UNSTABLE")
        elif right["time_ms"]-left["time_ms"]>config["reference"]["max_gap_ms"]: flags.append("REFERENCE_UNSTABLE")
        elif not config["reference"]["interpolation_enabled"]: flags.append("INTERPOLATION_NOT_ENABLED")
        if not flags:
            w=(sample["time_ms"]-left["time_ms"])/(right["time_ms"]-left["time_ms"])
            ref["right_weight"]=w
            for ch in CHANNELS:
                l=left[f"I{ch}_mean_mv"];r=right[f"I{ch}_mean_mv"]
                if l is None or r is None or min(l,r)<=0 or abs(r-l)/((l+r)/2)>config["reference"]["max_drift_fraction"]:
                    flags.append("REFERENCE_UNSTABLE");break
                i0=(1-w)*l+w*r;ref[f"I0_{ch}_mv"]=i0
                ul=left[f"I{ch}_u_repeat_conditional_mv"];ur=right[f"I{ch}_u_repeat_conditional_mv"]
                model_u=i0*config["reference"]["interpolation_uncertainty_fraction"]
                ref[f"u_I0_{ch}_conditional_mv"]=math.sqrt(((1-w)*ul)**2+(w*ur)**2+model_u**2) if ul is not None and ur is not None else None
        a={**base,"calculation_flags":list(flags),"parameter_status":config["status"],
           "uncertainty_scope":"CONDITIONAL_REPEAT_AND_REFERENCE_ONLY; refill/session/covariance not established"}
        for ch in CHANNELS: a[f"A{ch}_au"]=None;a[f"u_A{ch}_conditional_au"]=None
        if not flags:
            for ch in CHANNELS:
                intensity=sample[f"I{ch}_mean_mv"];i0=ref[f"I0_{ch}_mv"]
                if intensity is None or intensity<=0 or i0<=0:
                    a["calculation_flags"].append("A_INVALID");break
                a[f"A{ch}_au"]=-math.log10(intensity/i0)
                ui=sample[f"I{ch}_u_repeat_conditional_mv"];u0=ref[f"u_I0_{ch}_conditional_mv"]
                if ui is not None and u0 is not None:
                    a[f"u_A{ch}_conditional_au"]=math.sqrt((ui/intensity)**2+(u0/i0)**2)/math.log(10)
            if "A_INVALID" in a["calculation_flags"]:
                for ch in CHANNELS: a[f"A{ch}_au"]=None;a[f"u_A{ch}_conditional_au"]=None
        a["reference_ids"]=[ref["left_reference_id"],ref["right_reference_id"]]
        a["calculation_decision"]="REMEASURE" if a["calculation_flags"] else "CALCULATED"
        references.append(ref);results.append(a)
    return references,results
