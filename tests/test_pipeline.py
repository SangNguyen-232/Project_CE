import copy
import csv
import importlib
import io
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from nir_pipeline.config import DEFAULT_CONFIG,validate_config,load_config
from nir_pipeline.schema import V1_COLUMNS,V2_COLUMNS,WIRE_COLUMNS,RecordValidator,SchemaError,parse_record,read_csv
from nir_pipeline.core import physical_gate,process_records
from nir_pipeline.signals import hampel_mask,compare_segments
from nir_pipeline.references import compute_absorbance
from nir_pipeline.provenance import write_csv,write_json,sha256
from nir_pipeline.runner import run
from nir_pipeline.simulation import simulate

ROOT=Path(__file__).resolve().parents[1]


def config(): return copy.deepcopy(DEFAULT_CONFIG)


def records(n=30,level=100.0,sample='S',kind='STANDARD',start=1,session='SESSION',boot='BOOT'):
    c=config();out=[]
    for i in range(n):
        r={'session_id':session,'batch_id':'B','sample_id':sample,'concentration':100.0,'repetition_id':i+1,
           'timestamp':'2026-10-17T00:00:00','tmp117_temp_c':25.0,'tmp117_status':'OK','tmp117_age_ms':100,
           'tsl2591_ch0_raw':12,'tsl2591_ch1_raw':4,'tsl2591_lux':0.0025,'tsl2591_gain':'25X_MED',
           'tsl2591_integration_ms':100,'tsl2591_status':'OK','schema_version':'2',
           'config_version':c['config_version'],'fw_version':'test-v2','sample_type':kind,'cuvette_id':'C',
           'run_order':start+i,'pga_mv':2048,'dev_ts_ms':(start+i)*500,'boot_id':boot,
           'host_received_at_utc':'2026-10-17T00:00:00+00:00'}
        for ch in ('850','940','1050'):
            r[f'S{ch}_on']=level+7.5;r[f'S{ch}_dark_pre']=7.5;r[f'S{ch}_dark_post']=7.5
        out.append(r)
    return out


def values(row): return [str(row[k]) for k in V2_COLUMNS]


class SchemaTests(unittest.TestCase):
    def test_exact_versions(self):
        v=values(records(1)[0]);self.assertEqual(len(v),34)
        self.assertEqual(len(parse_record(v[:24],1)),24)
        for bad in (v[:24],v[:33],v+['extra']):
            with self.subTest(n=len(bad)), self.assertRaises(SchemaError): parse_record(bad,2)
        with self.assertRaises(SchemaError): parse_record(v,1)

    def test_nonfinite_and_bad_types(self):
        for field,val in [('S850_on','nan'),('tmp117_temp_c','inf'),('run_order','1.0'),('dev_ts_ms','-1'),
                          ('pga_mv','2.048'),('sample_type','WATER'),('sample_id',''),('schema_version','1'),
                          ('host_received_at_utc','2026-10-17T00:00:00'),('timestamp','invalid')]:
            r=records(1)[0];r[field]=val
            with self.subTest(field=field,val=val),self.assertRaises(SchemaError):parse_record(values(r))

    def test_signed_optical_remains_for_gate(self):
        r=records(1)[0];r['S850_on']=-1
        parsed=parse_record(values(r));self.assertEqual(parsed['S850_on'],-1)
        self.assertIn('WEAK_SIGNAL:850',physical_gate(parsed,config())['frame_reject_reasons'])

    def test_duplicate_and_reverse_clock(self):
        rr=records(3);v=RecordValidator();v.validate(values(rr[0]))
        with self.assertRaisesRegex(SchemaError,'DUPLICATE'):v.validate(values(rr[0]))
        rr[1]['dev_ts_ms']=10
        with self.assertRaisesRegex(SchemaError,'CLOCK'):v.validate(values(rr[1]))
        self.assertEqual(v.validate(values(rr[2]))['run_order'],3)

    def test_reset_requires_new_boot(self):
        v=RecordValidator();v.validate(values(records(1,sample='A')[0]))
        v.validate(values(records(1,sample='B',boot='B2')[0]))
        with self.assertRaisesRegex(SchemaError,'boot ID reused'):
            v.validate(values(records(1,sample='C',start=2)[0]))

    def test_same_timestamp_host_allowed(self):
        v=RecordValidator()
        for r in records(3):v.validate(values(r))

    def test_sample_metadata_reuse_rejected(self):
        v=RecordValidator();v.validate(values(records(1)[0]))
        r=records(1,start=2)[0];r['sample_type']='AIR'
        with self.assertRaisesRegex(SchemaError,'sample_id reused'):v.validate(values(r))

    def test_bad_header_and_quarantine(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'raw.csv';rr=records(2)
            write_csv(p,rr,V2_COLUMNS);p.write_text(p.read_text()+'not,a,frame\n')
            before=p.read_bytes();good,bad=read_csv(p)
            self.assertEqual((len(good),len(bad)),(2,1));self.assertEqual(before,p.read_bytes())
            p.write_text('a,b\n1,2\n')
            with self.assertRaises(SchemaError):read_csv(p)


class ConfigTests(unittest.TestCase):
    def test_valid_and_fail_closed(self):
        validate_config(config())
        with self.assertRaises(FileNotFoundError):load_config('/tmp/nonexistent-nir-config-2.json')
        for modify in (lambda c:c['hampel'].update(window=4),lambda c:c['shadow'].update(policy='reject'),
                       lambda c:c['comparators'].update(sg_polyorder=5),lambda c:c['temperature'].update(compensation_enabled=True),
                       lambda c:c.update(unused=1),lambda c:c['group_qc'].update(max_reject_fraction=1),
                       lambda c:c['channels']['850'].update(noise_floor_mv=0)):
            c=config();modify(c)
            with self.subTest(c=c),self.assertRaises(ValueError):validate_config(c)


class GateTests(unittest.TestCase):
    def test_zero_negative_and_min_boundary(self):
        for intensity,reject in [(0,True),(-1,True),(4.99,True),(5,False),(5.01,False)]:
            r=records(1,level=intensity)[0]
            self.assertEqual('WEAK_SIGNAL:850' in physical_gate(r,config())['frame_reject_reasons'],reject)

    def test_saturation_is_on_before_dark(self):
        r=records(1)[0];r['S850_on']=1900
        self.assertNotIn('SATURATION:850',physical_gate(r,config())['frame_reject_reasons'])
        r['S850_on']=1900.01;r['S850_dark_pre']=1800;r['S850_dark_post']=1800
        self.assertIn('SATURATION:850',physical_gate(r,config())['frame_reject_reasons'])

    def test_dark_drift_vs_absolute_excess(self):
        r=records(1)[0];r['S850_dark_post']=10.5
        self.assertNotIn('DARK_DRIFT:850',physical_gate(r,config())['frame_reject_reasons'])
        r['S850_dark_post']=10.51
        self.assertIn('DARK_DRIFT:850',physical_gate(r,config())['frame_reject_reasons'])
        r=records(1)[0];r['S850_dark_pre']=11;r['S850_dark_post']=11
        flags=physical_gate(r,config())['frame_reject_reasons']
        self.assertIn('DARK_EXCESS:850',flags);self.assertNotIn('DARK_DRIFT:850',flags)

    def test_temperature_stale_out_of_range_and_metadata(self):
        for field,value,flag in [('tmp117_age_ms',1001,'TEMP_STALE'),('tmp117_temp_c',26.01,'TEMP_OUT_OF_RANGE'),
                                 ('tmp117_status','I2C_ERR','SENSOR_FAULT'),('pga_mv',4096,'CONFIG_MISMATCH'),
                                 ('tsl2591_gain','1X','CONFIG_MISMATCH'),('tsl2591_ch1_raw',36863,'SATURATION')]:
            r=records(1)[0];r[field]=value
            with self.subTest(field=field):self.assertIn(flag,physical_gate(r,config())['frame_reject_reasons'])

    def test_ambient_threshold_equal(self):
        r=records(1)[0];r['tsl2591_ch0_raw']=92;r['tsl2591_lux']=0.2
        self.assertNotIn('AMBIENT_EXCESS',physical_gate(r,config())['frame_reject_reasons'])
        r['tsl2591_ch0_raw']=93
        self.assertIn('AMBIENT_EXCESS',physical_gate(r,config())['frame_reject_reasons'])


class AlgorithmTests(unittest.TestCase):
    def test_hampel_short_and_full_context(self):
        for n in (3,5,10,20,30):
            mask,ctx=hampel_mask(np.ones(n),5,3,0.5)
            self.assertEqual(int(ctx.sum()),max(0,n-4));self.assertFalse(mask.any())

    def test_single_channel_spike_rejects_whole_frame(self):
        rr=records();rr[15]['S940_on']+=30
        frames,groups,_=process_records(rr,config())
        self.assertEqual(groups[0]['n_valid'],29)
        self.assertEqual(frames[15]['frame_decision'],'REJECT')
        self.assertIn('SPIKE_CH',frames[15]['channel_flags']['940'])
        self.assertAlmostEqual(groups[0]['I940_mean_mv'],100)
        self.assertEqual(rr[15]['S940_on'],137.5)
        self.assertEqual(groups[0]['I940_sd_mv'],0)

    def test_edge_candidate_does_not_reject(self):
        rr=records();rr[0]['S850_on']+=30
        f,g,_=process_records(rr,config())
        self.assertEqual(f[0]['frame_context_status'],'INSUFFICIENT_CONTEXT')
        self.assertIn('GLOBAL_OUTLIER_CANDIDATE:850',f[0]['frame_warning_flags'])
        self.assertEqual(f[0]['frame_decision'],'KEEP')

    def test_gaps_not_compressed(self):
        rr=records(10);del rr[5]
        f,g,comparisons=process_records(rr,config())
        self.assertEqual(sum(r['frame_context_status']=='FULL_CONTEXT' for r in f),1)
        self.assertEqual({p['run_order'] for p in comparisons},{3})

    def test_shadow_candidates_do_not_alter_mask(self):
        rr=records(3);c=config();c['shadow']['min_n']=3
        for ch in ('850','940','1050'):rr[1][f'S{ch}_on']=117.5
        f,_,_=process_records(rr,c)
        self.assertIn('COMMON_MODE_CANDIDATE',f[1]['frame_warning_flags'])
        self.assertEqual(f[1]['frame_decision'],'KEEP')
        self.assertFalse(any('RATIO_ANOMALY_CANDIDATE' in r['frame_warning_flags'] for r in f))

    def test_ratio_candidate(self):
        rr=records(3);c=config();c['shadow']['min_n']=3;rr[1]['S850_on']+=20
        f,_,_=process_records(rr,c)
        self.assertIn('RATIO_ANOMALY_CANDIDATE',f[1]['frame_warning_flags'])

    def test_sustained_motion_requires_remeasurement(self):
        rr=records()
        for r in rr[15:]:
            for ch in ('850','940','1050'):r[f'S{ch}_on']-=10
        f,g,_=process_records(rr,config())
        self.assertEqual(g[0]['group_decision'],'REMEASURE')
        self.assertIn('TREND',g[0]['group_qc_flags'])
        self.assertFalse(any(r['accepted_for_analysis'] for r in f))

    def test_temperature_trend_group_flag(self):
        rr=records()
        for i,r in enumerate(rr):r['tmp117_temp_c']=24.6+0.8*i/29
        _,g,_=process_records(rr,config())
        self.assertIn('TEMP_TREND',g[0]['group_qc_flags'])

    def test_equal_group_thresholds_and_short_groups(self):
        rr=records(10)
        for r in rr[:2]:r['S850_on']=7.5
        _,g,_=process_records(rr,config())
        self.assertEqual(g[0]['n_valid'],8)
        self.assertNotIn('HIGH_REJECT_RATE',g[0]['group_qc_flags'])
        self.assertNotIn('LOW_N_VALID',g[0]['group_qc_flags'])
        _,g,_=process_records(records(3),config())
        self.assertIn('LOW_N_VALID',g[0]['group_qc_flags'])

    def test_no_label_influence(self):
        rr=records();f,g,_=process_records(rr,config())
        for i,r in enumerate(rr):r['concentration']=i*300.0
        f2,g2,_=process_records(rr,config())
        self.assertEqual([r['frame_decision'] for r in f],[r['frame_decision'] for r in f2])
        self.assertEqual(g[0]['I940_mean_mv'],g2[0]['I940_mean_mv'])
        self.assertEqual(g[0]['group_decision'],g2[0]['group_decision'])

    def test_comparator_shared_support_and_no_unsupported_points(self):
        rr=records(10);rr[5]['S850_on']=7.5
        f,g,comp=process_records(rr,config())
        self.assertEqual({p['run_order'] for p in comp},{3})
        self.assertEqual(len(comp),3)
        self.assertTrue(all(p['P0_mv']==p['P1_ma_mv']==p['P2_sg_mv'] or abs(p['P0_mv']-p['P2_sg_mv'])<1e-10 for p in comp))


class ReferenceTests(unittest.TestCase):
    def setup_groups(self,level=90):
        rr=records(sample='W1',kind='WATER_BRACKET')+records(sample='S',level=level,start=31)+records(sample='W2',kind='WATER_BRACKET',start=61)
        return process_records(rr,config())[1]

    def test_absorbance_of_mean_and_zero_not_inferred(self):
        groups=self.setup_groups();groups[1]['concentration']=0
        _,a=compute_absorbance(groups,config())
        self.assertAlmostEqual(a[0]['A940_au'],-math.log10(.9))
        groups[0]['sample_type']='STANDARD';groups[2]['sample_type']='AIR'
        _,a=compute_absorbance(groups,config())
        self.assertTrue(all(x['A940_au'] is None for x in a))

    def test_negative_absorbance_preserved(self):
        _,a=compute_absorbance(self.setup_groups(110),config())
        self.assertLess(a[0]['A940_au'],0)

    def test_missing_or_bad_nearest_bracket(self):
        groups=self.setup_groups()
        for mutation,expected in [('missing','REFERENCE_MISSING'),('unstable','REFERENCE_UNSTABLE'),('pga','REFERENCE_MISSING')]:
            gg=copy.deepcopy(groups)
            if mutation=='missing':gg.pop()
            elif mutation=='unstable':gg[2]['group_decision']='REMEASURE'
            else:gg[2]['pga_mv']=4096
            _,a=compute_absorbance(gg,config())
            with self.subTest(case=mutation):self.assertIn(expected,a[0]['calculation_flags'])

    def test_invalid_intensity_and_i0_not_clipped(self):
        for target in ('sample','reference'):
            groups=self.setup_groups()
            groups[1 if target=='sample' else 0]['I940_mean_mv']=0
            _,a=compute_absorbance(groups,config())
            self.assertIsNone(a[0]['A940_au']);self.assertEqual(a[0]['calculation_decision'],'REMEASURE')

    def test_bracket_drift_and_disabled_interpolation(self):
        groups=self.setup_groups();groups[2]['I940_mean_mv']=110
        _,a=compute_absorbance(groups,config());self.assertIn('REFERENCE_UNSTABLE',a[0]['calculation_flags'])
        c=config();c['reference']['interpolation_enabled']=False
        _,a=compute_absorbance(self.setup_groups(),c)
        self.assertIn('INTERPOLATION_NOT_ENABLED',a[0]['calculation_flags'])

    def test_conditional_uncertainty(self):
        groups=self.setup_groups()
        for g in groups:
            for ch in ('850','940','1050'):g[f'I{ch}_u_repeat_conditional_mv']=0.1
        refs,a=compute_absorbance(groups,config())
        self.assertGreater(a[0]['u_A940_conditional_au'],0)
        groups[0]['I940_u_repeat_conditional_mv']=None
        _,a=compute_absorbance(groups,config());self.assertIsNone(a[0]['u_A940_conditional_au'])


class IntegrationTests(unittest.TestCase):
    def test_run_immutable_and_cannot_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            td=Path(td);raw=td/'raw.csv';cfg=td/'config.json';out=td/'out'
            write_csv(raw,records(),V2_COLUMNS);write_json(cfg,config());before=sha256(raw)
            *_,manifest=run(raw,cfg,out)
            self.assertEqual(before,sha256(raw));self.assertEqual(manifest['counts']['groups_accepted'],1)
            self.assertTrue((out/'frame_qc.csv').is_file());self.assertTrue((out/'manifest.json').is_file())
            with self.assertRaises(FileExistsError):run(raw,cfg,out)
            with self.assertRaises(ValueError):run(raw,cfg,td/'real',data_source='real')

    def test_invalid_record_count_affects_group(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'r.csv';rr=records();bad=copy.deepcopy(rr[15]);bad['S850_on']='NaN';rr[15]=bad
            write_csv(p,rr,V2_COLUMNS);valid,invalid=read_csv(p)
            _,g,_=process_records(valid,config(),invalid)
            self.assertEqual(g[0]['n_raw'],30);self.assertIn('INVALID_RECORDS_IN_GROUP',g[0]['group_qc_flags'])

    def test_import_has_no_file_or_print_side_effect(self):
        with tempfile.TemporaryDirectory() as td:
            env={**os.environ,'PYTHONPATH':str(ROOT),'PYTHONDONTWRITEBYTECODE':'1'}
            p=subprocess.run([sys.executable,'-c','import signal_processing, serial_logger, generate_fake_data'],cwd=td,env=env,capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(p.stdout,'');self.assertEqual(list(Path(td).iterdir()),[])

    def test_simulation_reproducible_and_truth_separate(self):
        a,t=simulate(config(),1,10);b,u=simulate(config(),1,10)
        self.assertEqual(a,b);self.assertEqual(t,u)
        self.assertNotIn('scenario',a[0]);self.assertNotIn('I850_true_mv',a[0])


if __name__=='__main__':unittest.main()
