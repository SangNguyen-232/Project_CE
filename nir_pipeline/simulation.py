"""Independent signal/error simulator, not evidence of glucose sensitivity."""
from datetime import datetime,timedelta,timezone
import numpy as np
from .schema import CHANNELS

SCENARIOS=("stable","spike_one","spike_three","common_mode","ratio_change","step_motion",
           "led_drift","ambient_constant","dark_drift","weak","saturation","temp_trend","ambient_light","temperature_high","sensor_stale",
           "bubble_step","bubble_transient","dirty_cuvette","temperature_shift")
ALPHA_TRIAL={"850":0.003,"940":0.004,"1050":0.005}  # Synthetic fixture, not measured device coefficients.


def simulate(config,seed=42,n=30,scenarios=SCENARIOS,session="SIM_01",noise_scale=1.0,correlation=0.3,fixed_optics=False):
    if type(n) is not int or n<3 or not np.isfinite(noise_scale) or noise_scale<=0 or not 0<=correlation<1: raise ValueError("Invalid simulation settings")
    if not scenarios or len(set(scenarios)) != len(scenarios) or any(s not in SCENARIOS for s in scenarios):
        raise ValueError("Choose distinct known scenarios")
    rng=np.random.default_rng(seed);rows=[];truth=[];order=0
    cadence=config["group_qc"]["cadence_ms"];pga=config["hardware"]["pga_mv"]
    lsb=pga/32768; clock=datetime(2026,10,17,tzinfo=timezone.utc)
    levels=np.array([300.0,310.0,320.0])
    groups = [(f"S_{i:02d}_{s}","STANDARD",s,levels.copy() if fixed_optics else levels*rng.uniform(0.65,1.1)) for i,s in enumerate(scenarios)]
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
               "concentration":0.0,"repetition_id":rep+1,
               "timestamp":dt.isoformat(),"tmp117_temp_c":25+rng.normal(0,0.01),
               "tmp117_status":"OK","tmp117_age_ms":100,"tsl2591_ch0_raw":12,"tsl2591_ch1_raw":4,
               "tsl2591_lux":0.0025,"tsl2591_gain":config["hardware"]["tsl_gain"],
               "tsl2591_integration_ms":config["hardware"]["tsl_integration_ms"],"tsl2591_status":"OK",
               "schema_version":"2","config_version":config["config_version"],"fw_version":"sim-v2",
               "sample_type":kind,"cuvette_id":"SIM_CUVETTE","run_order":order,"pga_mv":pga,
               "dev_ts_ms":ts,"boot_id":f"BOOT_{session}","host_received_at_utc":dt.isoformat()}
            injected=False
            if scenario=="temp_trend":r['tmp117_temp_c']=25+0.08*(rep-(n-1)/2)*cadence/1000
            if scenario=="temperature_shift":r['tmp117_temp_c']=25.6
            for j,ch in enumerate(CHANNELS):
                c=config["channels"][ch]
                sigma=np.hypot(c["noise_sigma0_mv"],c["noise_rho"]*group_level[j])*noise_scale
                noise=sigma*(np.sqrt(correlation)*shared+np.sqrt(1-correlation)*rng.normal())
                dark=c["dark_baseline_mv"]+rng.normal(0,0.015)
                pre=dark+rng.normal(0,0.015);post=dark+rng.normal(0,0.015)
                intensity=group_level[j]+noise
                if scenario in ('temp_trend','temperature_shift'):
                    intensity=group_level[j]*(1+ALPHA_TRIAL[ch]*(r['tmp117_temp_c']-25))+noise;injected=True
                if scenario in ("spike_one","spike_three") and rep==n//2 and (j==1 or scenario=="spike_three"):
                    intensity+=30;injected=True
                if scenario=="common_mode" and rep==n//2: intensity*=1.1;injected=True
                if scenario=="ratio_change" and rep==n//2 and j==0: intensity*=1.1;injected=True
                if scenario in ("step_motion","bubble_step") and rep>=n//2: intensity*=0.90;injected=True
                if scenario=="bubble_transient" and n//2-1<=rep<=n//2+2: intensity*=0.75;injected=True
                if scenario=="dirty_cuvette":intensity*=0.85;injected=True
                if scenario=="led_drift": intensity*=1-0.08*rep/(n-1);injected=True
                if scenario=="ambient_constant": pre+=8;post+=8;injected=True
                if scenario=="dark_drift": post+=5;injected=True
                if scenario=="weak": intensity=1;injected=True
                on=intensity+(pre+post)/2
                if scenario=="saturation" and j==0: on=2000;injected=True
                for phase,value in (("on",on),("dark_pre",pre),("dark_post",post)):
                    r[f"S{ch}_{phase}"]=float(np.round(np.clip(value,-pga,pga-lsb)/lsb)*lsb)
            if scenario=="ambient_light": r["tsl2591_ch0_raw"]=200; r["tsl2591_lux"]=1.0; injected=True
            if scenario=="temperature_high": r["tmp117_temp_c"]=28.0; injected=True
            if scenario=="sensor_stale": r["tmp117_age_ms"]=2000; injected=True
            rows.append(r)
            affected=[]
            if injected and scenario in {"spike_one","ratio_change","saturation"}:
                affected=["940" if scenario=="spike_one" else "850"]
            elif injected and scenario in {"spike_three","common_mode","step_motion","led_drift","ambient_constant","dark_drift","weak","bubble_step","bubble_transient","dirty_cuvette","temperature_shift","temp_trend"}:
                affected=list(CHANNELS)
            truth.append({"session_id":session,"boot_id":r["boot_id"],"run_order":order,"sample_id":sample,
                "scenario":scenario,"injected_error":injected,
                "affected_channels":affected,
                "expected_frame_fault":injected and scenario not in {"step_motion","led_drift","temp_trend","bubble_step","bubble_transient","dirty_cuvette","temperature_shift"},
                "group_unstable":scenario in {"step_motion","led_drift","temp_trend","ambient_constant","dark_drift","weak","saturation","ambient_light","temperature_high","sensor_stale","bubble_step","bubble_transient"},
                "requires_optical_reference":scenario=='dirty_cuvette',
                **{f"I{ch}_true_mv":float(group_level[j]) for j,ch in enumerate(CHANNELS)},
                **{f"I{ch}_nominal_mv":float(true_level[j]) for j,ch in enumerate(CHANNELS)}})
    return rows,truth


def simulate_temperature_calibration(config,seed=42,n=30):
    """Fixed optics at five stable temperatures; truth is separate from fitting input."""
    rng=np.random.default_rng(seed);rows=[];truth=[]
    for group,temp in enumerate((24.2,24.6,25.0,25.4,25.8)):
        rr,_=simulate(config,seed+group,n,scenarios=('stable',),session='SIM_TCAL',fixed_optics=True)
        for row in rr:
            order=len(rows)+1
            row.update(sample_id=f'TCAL_{group}',tmp117_temp_c=temp,run_order=order,
                       dev_ts_ms=order*config['group_qc']['cadence_ms'])
            for ch,level in zip(CHANNELS,(300.,310.,320.)):
                dark=(row[f'S{ch}_dark_pre']+row[f'S{ch}_dark_post'])/2
                row[f'S{ch}_on']=dark+level*(1+ALPHA_TRIAL[ch]*(temp-25))+rng.normal(0,.1)
            rows.append(row);truth.append({'run_order':order,'temperature_c':temp,'scenario':'temperature_calibration',
                **{f'I{ch}_true_mv':level for ch,level in zip(CHANNELS,(300.,310.,320.))},
                **{f'alpha_{ch}_per_c':ALPHA_TRIAL[ch] for ch in CHANNELS}})
    return rows,truth
