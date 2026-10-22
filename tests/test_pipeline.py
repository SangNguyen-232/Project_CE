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
from nir_pipeline.schema import CHANNELS,V1_COLUMNS,V2_COLUMNS,WIRE_COLUMNS,RecordValidator,SchemaError,parse_record,read_csv
from nir_pipeline.core import physical_gate,process_records
from nir_pipeline.signals import hampel_mask,filter_segments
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
        for modify in (lambda c:c['hampel'].update(window=4),lambda c:c['filter'].update(method='unknown'),
                       lambda c:c['filter'].update(sg_polyorder=5),lambda c:c['temperature'].update(compensation_enabled=True),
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
        r=records(1)[0];r['S850_on']=1899.99
        self.assertNotIn('SATURATION:850',physical_gate(r,config())['frame_reject_reasons'])
        r['S850_on']=1900
        self.assertIn('SATURATION:850',physical_gate(r,config())['frame_reject_reasons'])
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

    def test_abnormally_low_dark_is_rejected(self):
        r=records(1)[0];r['S850_dark_pre']=1.0;r['S850_dark_post']=1.0
        self.assertIn('INVALID_OPTICAL:850',physical_gate(r,config())['frame_reject_reasons'])

class AlgorithmTests(unittest.TestCase):
    def test_hampel_full_context_and_zero_mad(self):
        for n in (3,5,10,30):
            mask,ctx=hampel_mask(np.ones(n),5,3,.5)
            self.assertFalse(mask.any());self.assertEqual(int(ctx.sum()),max(0,n-4))
        x=np.ones(15)*100;x[7]=130
        mask,_=hampel_mask(x,5,3,.5)
        self.assertEqual(np.flatnonzero(mask).tolist(),[7])

    def test_boundary_spikes_are_detected_and_rejected(self):
        for pos in (0,1,28,29):
            rr=records(30);rr[pos]['S940_on']+=30.0
            f,g=process_records(rr,config())
            self.assertIn('SPIKE_CH:940',f[pos]['frame_reject_reasons'])
            self.assertEqual(f[pos]['frame_decision'],'REJECT')
            self.assertFalse(f[pos]['accepted_for_analysis'])
            self.assertIsNone(f[pos]['I940_filtered_mv'])

    def test_weak_signal_above_gate_with_stationary_noise_accepted(self):
        rr=records(30,level=10.0)
        f,g=process_records(rr,config())
        self.assertEqual(g[0]['group_decision'],'ACCEPTED')
        self.assertNotIn('UNSTABLE_GROUP:850',g[0]['group_qc_flags'])

    def test_single_channel_spike_rejects_vector_without_replacement(self):
        rr=records();rr[15]['S940_on']+=30;before=copy.deepcopy(rr)
        f,g=process_records(rr,config())
        self.assertEqual(rr,before);self.assertEqual(g[0]['n_valid'],29)
        self.assertEqual(f[15]['frame_decision'],'REJECT');self.assertEqual(f[15]['I940_mv'],130)
        for ch in CHANNELS: self.assertIsNone(f[15][f'I{ch}_filtered_mv'])
        self.assertEqual(f[14]['filter_status'],'INSUFFICIENT_FILTER_CONTEXT')
        self.assertEqual(f[16]['filter_status'],'INSUFFICIENT_FILTER_CONTEXT')
        self.assertAlmostEqual(g[0]['I940_mean_mv'],100)

    def test_temporal_filter_uses_each_channel_and_complete_window(self):
        rr=records(7)
        for i,row in enumerate(rr):
            row['I850_mv']=float(i*i);row['I940_mv']=10.0;row['I1050_mv']=20.0
        out=filter_segments(rr,[True]*7,config())
        self.assertTrue(np.isnan(out[[0,-1]]).all())
        self.assertAlmostEqual(out[2,0],(1+4+9)/3)
        self.assertEqual(out[2,1],10);self.assertEqual(out[2,2],20)
        sg=filter_segments(rr,[True]*7,config(),'savgol')
        self.assertTrue(np.isnan(sg[[0,1,-2,-1]]).all());self.assertAlmostEqual(sg[3,0],9)

    def test_rejection_and_time_order_source_gaps_split_filters(self):
        for change in ('reject','time','order','source'):
            rr=records(9)
            for i,row in enumerate(rr):
                for ch in CHANNELS:row[f'I{ch}_mv']=10 if i<4 else 100
                row['source_line']=i+2
            valid=[True]*9
            if change=='reject':valid[4]=False
            if change=='time':
                for row in rr[4:]:row['dev_ts_ms']+=1000
            if change=='order':
                for row in rr[4:]:row['run_order']+=1
            if change=='source':
                for row in rr[4:]:row['source_line']+=1
            out=filter_segments(rr,valid,config())
            with self.subTest(change=change):
                self.assertTrue(np.isnan(out[3]).all());self.assertTrue(np.isnan(out[4]).all())
                self.assertTrue(all(np.isclose(x,10) or np.isclose(x,100) for x in out[:,0] if np.isfinite(x)))

    def test_no_filter_and_short_segments(self):
        rr=records(2)
        for row in rr:
            for ch in CHANNELS:row[f'I{ch}_mv']=100
        self.assertTrue(np.isnan(filter_segments(rr,[True,True],config())).all())
        self.assertTrue(np.isfinite(filter_segments(rr,[True,True],config(),'none')).all())

    def test_motion_and_drift_cannot_be_rescued_by_smoothing(self):
        for scenario in ('step_motion','led_drift','temp_trend'):
            rr,_=simulate(config(),42,30,scenarios=(scenario,))
            f,g=process_records(rr,config())
            with self.subTest(scenario=scenario):
                self.assertEqual(g[0]['group_decision'],'REMEASURE')
                self.assertFalse(any(r['accepted_for_analysis'] for r in f))
                self.assertGreater(g[0]['n_filtered'],0)

    def test_minimum_group_length_and_filter_support(self):
        f,g=process_records(records(3),config())
        self.assertEqual(g[0]['group_decision'],'REMEASURE')
        self.assertIn('LOW_N_VALID',g[0]['group_qc_flags'])
        self.assertIn('LOW_FILTER_SUPPORT',g[0]['group_qc_flags'])
        f,g=process_records(records(10),config())
        self.assertEqual(g[0]['group_decision'],'ACCEPTED');self.assertEqual(g[0]['n_filtered'],8)

    def test_rejection_fraction_boundary(self):
        for count,expected in ((6,'ACCEPTED'),(7,'REMEASURE')):
            rr=records()
            for row in rr[:count]:row['S850_on']=8.5
            _,g=process_records(rr,config())
            self.assertEqual(g[0]['group_decision'],expected)

    def test_gate_is_applied_before_hampel_and_filter(self):
        rr=records();rr[15]['S940_on']=8.5
        f,g=process_records(rr,config())
        self.assertIn('WEAK_SIGNAL:940',f[15]['frame_reject_reasons'])
        self.assertNotIn('SPIKE_CH:940',f[15]['frame_reject_reasons'])
        self.assertEqual(f[15]['frame_context_status'],'NOT_EVALUATED')
        self.assertIsNone(f[14]['I850_filtered_mv'])

    def test_sample_boot_and_session_boundaries_never_mix(self):
        rr=records(10,100,sample='A')+records(10,200,sample='B',start=11)
        rr+=records(10,300,sample='C',boot='NEW',start=1)
        f,g=process_records(rr,config())
        self.assertEqual(len(g),3)
        for i,expected in enumerate((100,200,300)):
            self.assertIsNone(f[i*10]['I940_filtered_mv'])
            self.assertAlmostEqual(f[i*10+3]['I940_filtered_mv'],expected)

    def test_labels_do_not_influence_output(self):
        rr=records();f,g=process_records(rr,config())
        for row in rr:row.update(concentration=999999,sample_type='AIR')
        a,b=process_records(rr,config())
        for x,y in zip(f,a):
            self.assertEqual(x['frame_decision'],y['frame_decision'])
            self.assertEqual(x['I940_filtered_mv'],y['I940_filtered_mv'])
        self.assertEqual(g,b)

    def test_sd_and_cv_use_unsmoothed_values(self):
        rr=records()
        for i,row in enumerate(rr):
            for ch in CHANNELS:row[f'S{ch}_on']+=(-.5 if i%2 else .5)
        f,g=process_records(rr,config())
        self.assertAlmostEqual(g[0]['I940_sd_mv'],np.std([r['I940_mv'] for r in f],ddof=1))
        self.assertGreater(g[0]['I940_sd_mv'],np.std([r['I940_filtered_mv'] for r in f if r['I940_filtered_mv'] is not None],ddof=1))


class IntegrationTests(unittest.TestCase):
    def test_run_immutable_outputs_hashes_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            td=Path(td);raw=td/'r.csv';cfg=td/'c.json';out=td/'out'
            write_csv(raw,records(),V2_COLUMNS);write_json(cfg,config());before=sha256(raw)
            f,g,m=run(raw,cfg,out,'simulation')
            self.assertEqual(sha256(raw),before);self.assertEqual(m['counts']['groups_accepted'],1)
            self.assertEqual(m['counts']['clean_dataset.csv'],28)
            self.assertEqual(m['counts']['rejected_log.csv'],2)
            self.assertEqual(m['counts']['frame_reject'],0)
            for name,digest in m['output_sha256'].items():self.assertEqual(sha256(out/name),digest)
            with self.assertRaises(FileExistsError):run(raw,cfg,out,'simulation')
            self.assertFalse((out/'absorbance_summary.csv').exists())
            self.assertFalse(m['scientifically_validated'])
            # Explicit reanalysis can retain old acquisition metadata without importing old QC logic.
            original=config();original['config_version']='older-acquisition'
            write_json(td/'original.json',original)
            rr=records()
            for row in rr:row['config_version']=original['config_version']
            write_csv(td/'old.csv',rr,V2_COLUMNS)
            _,gg,_=run(td/'old.csv',cfg,td/'reanalyzed','real',acquisition_config_path=td/'original.json')
            self.assertEqual(gg[0]['group_decision'],'ACCEPTED')
            del original['config_version'];write_json(td/'original.json',original)
            with self.assertRaisesRegex(ValueError,'config_version'):
                run(td/'old.csv',cfg,td/'bad-reanalysis','real',acquisition_config_path=td/'original.json')

    def test_all_rejected_and_empty_output_headers(self):
        from nir_pipeline.output_schema import COLUMNS
        for rr in ([],records(level=1)):
            with tempfile.TemporaryDirectory() as td:
                td=Path(td);write_csv(td/'r.csv',rr,V2_COLUMNS);write_json(td/'c.json',config())
                f,g,m=run(td/'r.csv',td/'c.json',td/'out','real')
                self.assertEqual(m['counts']['clean_dataset.csv'],0)
                for name,columns in COLUMNS.items():
                    with (td/'out'/name).open() as stream:self.assertEqual(next(csv.reader(stream)),columns)

    def test_invalid_records_count_and_missing_metadata_fail_closed(self):
        for malformed in (False,True):
            with tempfile.TemporaryDirectory() as td:
                p=Path(td)/'r.csv';rr=records()
                if not malformed:rr[15]['S850_on']='NaN'
                write_csv(p,rr,V2_COLUMNS)
                if malformed:p.write_text(p.read_text()+'broken,csv\n')
                good,bad=read_csv(p);f,g=process_records(good,config(),bad)
                self.assertEqual(g[0]['group_decision'],'REMEASURE')
                self.assertFalse(any(r['accepted_for_analysis'] for r in f))
                self.assertIn('INVALID_RECORDS_UNASSIGNED' if malformed else 'INVALID_RECORDS_IN_GROUP',g[0]['group_qc_flags'])

    def test_import_without_io_or_print(self):
        with tempfile.TemporaryDirectory() as td:
            env={**os.environ,'PYTHONPATH':str(ROOT),'PYTHONDONTWRITEBYTECODE':'1'}
            p=subprocess.run([sys.executable,'-c','import signal_processing, serial_logger, generate_fake_data'],cwd=td,env=env,capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(p.stdout,'');self.assertEqual(list(Path(td).iterdir()),[])

    def test_simulation_repeatable_and_truth_never_consumed(self):
        a,t=simulate(config(),1,10);b,u=simulate(config(),1,10)
        self.assertEqual(a,b);self.assertEqual(t,u)
        self.assertNotIn('scenario',a[0]);self.assertNotIn('I850_true_mv',a[0])
        self.assertTrue(all(r['concentration']==0 for r in a))
        for bad in (float('nan'),float('inf'),-1):
            with self.assertRaises(ValueError):simulate(config(),noise_scale=bad)

    def test_each_scripted_fault_is_rejected_at_the_right_scope(self):
        rr,truth=simulate(config(),42,30);f,g=process_records(rr,config())
        labels={t['sample_id']:t['scenario'] for t in truth}
        unstable={'step_motion','led_drift','temp_trend','ambient_constant','dark_drift','weak','saturation','ambient_light','temperature_high','sensor_stale','bubble_step','bubble_transient'}
        for group in g:
            scenario=labels[group['sample_id']]
            self.assertEqual(group['group_decision']=='REMEASURE',scenario in unstable,scenario)
        for row,t in zip(f,truth):
            if t['expected_frame_fault']:self.assertEqual(row['frame_decision'],'REJECT',t['scenario'])

    def test_compare_common_support_and_reduces_stationary_noise(self):
        from scripts.compare_filters import compare
        metrics,report=compare(config(),range(1000,1003),n=30)
        for scenario in {r['scenario'] for r in metrics}:
            group=[r for r in metrics if r['seed']==1000 and r['scenario']==scenario]
            self.assertEqual(len({r['n_common'] for r in group}),1)
        self.assertEqual(report['recommended_for_stationary_simulation'],'moving_average')
        self.assertLess(report['stable_rmse_mv']['moving_average'],report['stable_rmse_mv']['none'])
        weak=[r for r in metrics if r['scenario']=='weak']
        self.assertTrue(all(r['rmse_mv'] is None and r['n_common']==0 for r in weak))

    def test_validation_cannot_reselect_development_candidate(self):
        from scripts.compare_filters import compare_study
        development={'recommended_for_stationary_simulation':'moving_average',
                     'stable_rmse_mv':{'none':1.,'moving_average':.2,'savgol':.3},'notes':[]}
        validation={'stable_rmse_mv':{'none':.1,'moving_average':.8,'savgol':.2}}
        with patch('scripts.compare_filters.compare',side_effect=[([{'seed':1}],development),([{'seed':2}],validation)]):
            rows,report=compare_study(config(),[1],[2])
        self.assertEqual(report['validation']['selected_method_from_development'],'moving_average')
        self.assertEqual(report['validation']['selected_method_rmse_mv'],.8)
        self.assertNotIn('recommended_for_stationary_simulation',report['validation'])
        self.assertEqual([r['split'] for r in rows],['development','validation'])

    def test_simulation_study_cli_records_independent_splits_and_conditions(self):
        from scripts.compare_filters import main
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'study'
            with patch('sys.stdout',new=io.StringIO()):
                self.assertEqual(main(['--config',str(ROOT/'calibration_config.json'),'--output',str(out),
                    '--seed','1000','--trials','1','--validation-seed','2000','--validation-trials','1',
                    '--n','15','--noise-scale','2','--correlation','0.8']),0)
            report=json.loads((out/'summary.json').read_text())
            with (out/'metrics.csv').open() as source:
                rows=list(csv.DictReader(source))
            self.assertEqual(report['noise_scale'],2.)
            self.assertEqual(report['interchannel_correlation'],.8)
            self.assertEqual(report['seeds'],[1000]);self.assertEqual(report['validation']['seeds'],[2000])
            self.assertEqual({r['seed'] for r in rows if r['split']=='development'},{'1000'})
            self.assertEqual({r['seed'] for r in rows if r['split']=='validation'},{'2000'})
            self.assertEqual(report['validation']['selected_method_from_development'],report['recommended_for_stationary_simulation'])
            self.assertEqual(report['status'],'SIMULATION_ONLY')
            self.assertEqual(report['config_sha256'],sha256(ROOT/'calibration_config.json'))

    def test_simulation_study_rejects_overlap_and_invalid_noise_without_output(self):
        from scripts.compare_filters import compare_study,main
        with self.assertRaisesRegex(ValueError,'overlap'):compare_study(config(),[1,2],[2,3])
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'study'
            for extra in (['--seed','10','--trials','3','--validation-seed','12'],
                          ['--noise-scale','0'],['--noise-scale','nan'],['--correlation','1']):
                with self.subTest(extra=extra),patch('sys.stderr',new=io.StringIO()),self.assertRaises(SystemExit) as exc:
                    main(['--output',str(out)]+extra)
                self.assertEqual(exc.exception.code,2)
                self.assertFalse(out.exists())

    @unittest.skipUnless(__import__('shutil').which('g++'),'g++ unavailable')
    def test_native_firmware_contract(self):
        from nir_pipeline.schema import parse_record
        with tempfile.TemporaryDirectory() as td:
            binary=Path(td)/'protocol'
            subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I',str(ROOT/'firmware/include'),
                            str(ROOT/'firmware/test/native/protocol_test.cpp'),'-o',str(binary)],check=True,capture_output=True)
            result=subprocess.run([str(binary)],text=True,check=True,capture_output=True)
            r=parse_record(result.stdout.strip().split(',')+['2026-10-18T00:00:00+00:00'])
            self.assertEqual(r['dev_ts_ms'],1000);self.assertEqual(r['run_order'],1)
            self.assertFalse(physical_gate(r,config())['frame_reject_reasons'])


if __name__=='__main__':unittest.main()
