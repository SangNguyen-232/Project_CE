"""Independent signal/error simulator, not evidence of glucose sensitivity."""
import copy
from datetime import datetime,timedelta,timezone
import numpy as np
from .schema import CHANNELS

SCENARIOS=("stable","spike_one","spike_three","common_mode","ratio_change","step_motion",
           "led_drift","ambient_constant","dark_drift","weak","saturation","temp_trend")


def simulate(config,seed=42,n=30,scenarios=SCENARIOS,session="SIM_01",noise_scale=1.0,correlation=0.3):
    if n<3 or noise_scale<=0 or not 0<=correlation<1: raise ValueError("Invalid simulation settings")
    rng=np.random.default_rng(seed);rows=[];truth=[];order=0
    cadence=config["group_qc"]["cadence_ms"];pga=config["hardware"]["pga_mv"]
    lsb=pga/32768; clock=datetime(2026,10,17,tzinfo=timezone.utc)
    levels=np.array([300.0,310.0,320.0])
    groups=[("WATER_PRE","WATER_BRACKET","reference",levels)]
    groups += [(f"S_{i:02d}_{s}","STANDARD",s,levels*rng.uniform(0.65,1.1)) for i,s in enumerate(scenarios)]
    groups += [("WATER_POST","WATER_BRACKET","reference",levels)]
    for sample,kind,scenario,true_level in groups:
        sample=f"{session}_{sample}"
        # Independent refill variability is fixed within a group; instrument target
        # includes this factor. Separate truth records retain the nominal value.
        refill=rng.normal(0,0.0005)
        group_level=true_level*(1+refill)
        for rep in range(n):
            order+=1;ts=order*cadence;dt=clock+timedelta(milliseconds=ts)
            shared=rng.normal()
            r={"session_id":session,"batch_id":f"B_{session}","sample_id":sample,
               "concentration":float((len(rows)//n)%4*50),"repetition_id":rep+1,
               "timestamp":dt.isoformat(),"tmp117_temp_c":25+rng.normal(0,0.01),
               "tmp117_status":"OK","tmp117_age_ms":100,"tsl2591_ch0_raw":12,"tsl2591_ch1_raw":4,
               "tsl2591_lux":0.0025,"tsl2591_gain":config["hardware"]["tsl_gain"],
               "tsl2591_integration_ms":config["hardware"]["tsl_integration_ms"],"tsl2591_status":"OK",
               "schema_version":"2","config_version":config["config_version"],"fw_version":"sim-v2",
               "sample_type":kind,"cuvette_id":"SIM_CUVETTE","run_order":order,"pga_mv":pga,
               "dev_ts_ms":ts,"boot_id":f"BOOT_{session}","host_received_at_utc":dt.isoformat()}
            injected=False
            for j,ch in enumerate(CHANNELS):
                c=config["channels"][ch]
                sigma=np.hypot(c["noise_sigma0_mv"],c["noise_rho"]*group_level[j])*noise_scale
                noise=sigma*(np.sqrt(correlation)*shared+np.sqrt(1-correlation)*rng.normal())
                dark=c["dark_baseline_mv"]+rng.normal(0,0.015)
                pre=dark+rng.normal(0,0.015);post=dark+rng.normal(0,0.015)
                intensity=group_level[j]+noise
                if scenario in ("spike_one","spike_three") and rep==n//2 and (j==1 or scenario=="spike_three"):
                    intensity+=30;injected=True
                if scenario=="common_mode" and rep==n//2: intensity*=1.1;injected=True
                if scenario=="ratio_change" and rep==n//2 and j==0: intensity*=1.1;injected=True
                if scenario=="step_motion" and rep>=n//2: intensity*=0.90;injected=True
                if scenario=="led_drift": intensity*=1-0.08*rep/(n-1);injected=True
                if scenario=="ambient_constant": pre+=8;post+=8;injected=True
                if scenario=="dark_drift": post+=5;injected=True
                if scenario=="weak": intensity=1;injected=True
                on=intensity+(pre+post)/2
                if scenario=="saturation" and j==0: on=2000;injected=True
                for phase,value in (("on",on),("dark_pre",pre),("dark_post",post)):
                    r[f"S{ch}_{phase}"]=float(np.round(np.clip(value,-pga,pga-lsb)/lsb)*lsb)
            if scenario=="temp_trend": r["tmp117_temp_c"]=24.6+0.8*rep/(n-1);injected=True
            rows.append(r)
            affected=[]
            if injected and scenario in {"spike_one","ratio_change","saturation"}:
                affected=["940" if scenario=="spike_one" else "850"]
            elif injected and scenario!="temp_trend": affected=list(CHANNELS)
            truth.append({"session_id":session,"boot_id":r["boot_id"],"run_order":order,"sample_id":sample,
                "scenario":scenario,"injected_error":injected,
                "affected_channels":affected,
                "expected_frame_fault":injected and scenario not in {"step_motion","led_drift","temp_trend"},
                "group_unstable":scenario in {"step_motion","led_drift","temp_trend","ambient_constant","dark_drift","weak","saturation"},
                **{f"I{ch}_true_mv":float(group_level[j]) for j,ch in enumerate(CHANNELS)},
                **{f"I{ch}_nominal_mv":float(true_level[j]) for j,ch in enumerate(CHANNELS)}})
    return rows,truth
