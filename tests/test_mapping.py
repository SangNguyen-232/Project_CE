"""Coverage for the seven Anh_xa_proposal requirements and their physical limits."""
import copy,csv,io,json,os,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from test_pipeline import records,config
from nir_pipeline.core import physical_gate,process_records
from nir_pipeline.config import validate_config
from nir_pipeline.mains import (BURST_COLUMNS,PHASES,harmonic_filter,simulate_bursts,read_bursts,process_bursts,parse_burst_record,summarize_phase_triplets)
from nir_pipeline.models import characterize
from nir_pipeline.simulation import simulate_temperature_calibration,simulate,ALPHA_TRIAL
from nir_pipeline.provenance import write_csv,write_json,sha256
from nir_pipeline.runner import run
from nir_pipeline.schema import CHANNELS,V2_COLUMNS
from serial_logger import ProtocolError
from scripts.capture_mains import capture
ROOT=Path(__file__).resolve().parents[1]


def trial_temperature(c):
    c['temperature']['compensation_enabled']=True
    c['temperature']['model'].update(status='TRIAL',alpha_per_c=dict(ALPHA_TRIAL))
    return c


def trial_reference(c):
    c['optical_reference'].update(enabled=True,status='TRIAL',reference_id='CLEAN',baseline_mv={ch:100. for ch in CHANNELS})
    return c


class MappingTests(unittest.TestCase):
    def test_saturation_at_cutoff_in_any_raw_phase(self):
        for phase in ('on','dark_pre','dark_post'):
            row=records(1)[0];row[f'S850_{phase}']=1900
            self.assertIn('SATURATION:850',physical_gate(row,config())['frame_reject_reasons'])

    def test_ambient_leak_keeps_dimensional_evidence(self):
        r=records(1)[0];r['S850_dark_pre']=r['S850_dark_post']=10.5
        self.assertNotIn('AMBIENT_LEAK:850',physical_gate(r,config())['frame_reject_reasons'])
        r['S850_dark_pre']=r['S850_dark_post']=10.5001
        reasons=physical_gate(r,config())['frame_reject_reasons']
        self.assertIn('AMBIENT_LEAK:850',reasons);self.assertIn('DARK_EXCESS:850',reasons)
        r=records(1)[0];r['tsl2591_ch0_raw']=200
        reasons=physical_gate(r,config())['frame_reject_reasons']
        self.assertIn('AMBIENT_LEAK',reasons);self.assertIn('AMBIENT_EXCESS',reasons)

    def test_constant_attenuation_needs_clean_reference(self):
        rr=records(level=85)
        f,g=process_records(rr,config());self.assertEqual(g[0]['group_decision'],'ACCEPTED')
        self.assertIn('OPTICAL_BASELINE_NOT_CONFIGURED',f[0]['frame_warning_flags'])
        f,g=process_records(rr,trial_reference(config()))
        self.assertEqual(g[0]['group_decision'],'REMEASURE')
        self.assertTrue(any(x.startswith('OPTICAL_BASELINE_DEVIATION') for x in g[0]['group_qc_flags']))
        self.assertFalse(any(r['accepted_for_analysis'] for r in f))
        _,g=process_records(records(level=100),trial_reference(config()))
        self.assertEqual(g[0]['group_decision'],'ACCEPTED')
        for level in (98.,102.):
            _,g=process_records(records(level=level),trial_reference(config()))
            self.assertEqual(g[0]['group_decision'],'ACCEPTED')
        _,g=process_records(records(level=97.9999),trial_reference(config()))
        self.assertEqual(g[0]['group_decision'],'REMEASURE')

    def test_frame_csv_cannot_claim_mains_removal(self):
        f,g=process_records(records(),config())
        self.assertEqual(g[0]['mains_status'],'NOT_IDENTIFIABLE_FROM_FRAME_CSV')
        self.assertIn('MAINS_NOT_IDENTIFIABLE_FROM_FRAME_CSV',f[0]['frame_warning_flags'])

    def test_temperature_inverse_model_preserves_raw(self):
        c=trial_temperature(config());r=records(1)[0];r['tmp117_temp_c']=25.5
        for ch in CHANNELS:r[f'S{ch}_on']=7.5+100*(1+ALPHA_TRIAL[ch]*.5)
        before=copy.deepcopy(r);result=physical_gate(r,c)
        self.assertEqual(before,r);self.assertEqual(result['temperature_correction_status'],'APPLIED_TRIAL')
        for ch in CHANNELS:
            self.assertAlmostEqual(result[f'I{ch}_temperature_corrected_mv'],100)
            self.assertAlmostEqual(result[f'I{ch}_input_mv'],100)
            self.assertGreater(result[f'I{ch}_mv'],100)

    def test_temperature_model_boundaries_and_hard_gate(self):
        c=trial_temperature(config());c['temperature']['model'].update(min_c=24.5,max_c=25.5)
        for temp,flag in ((25.5,False),(25.501,True)):
            r=records(1)[0];r['tmp117_temp_c']=temp
            self.assertEqual('TEMP_MODEL_OUT_OF_RANGE' in physical_gate(r,c)['frame_reject_reasons'],flag)
        r=records(1,level=1)[0];r['tmp117_temp_c']=25.5
        result=physical_gate(r,c)
        self.assertIn('WEAK_SIGNAL:850',result['frame_reject_reasons'])
        self.assertIsNone(result['I850_temperature_corrected_mv'])
        self.assertEqual(result['temperature_correction_status'],'NOT_APPLIED_REJECTED_INPUT')
        r=records(1)[0];r['tmp117_temp_c']=27
        self.assertIn('TEMP_OUT_OF_RANGE',physical_gate(r,c)['frame_reject_reasons'])

    def test_trial_models_cannot_be_used_as_real_calibration(self):
        for cfg in (trial_temperature(config()),trial_reference(config())):
            with tempfile.TemporaryDirectory() as td:
                td=Path(td);write_csv(td/'r.csv',records(),V2_COLUMNS);write_json(td/'c.json',cfg)
                with self.assertRaisesRegex(ValueError,'empirical'):run(td/'r.csv',td/'c.json',td/'out','real')
                cfg_profile=cfg['temperature']['model'] if cfg['temperature']['compensation_enabled'] else cfg['optical_reference']
                cfg_profile.update(status='EMPIRICAL',source_sha256='a'*64);write_json(td/'c.json',cfg)
                _,g,_=run(td/'r.csv',td/'c.json',td/'out','real')
                self.assertEqual(g[0]['group_decision'],'ACCEPTED')

    def test_invalid_model_shapes_and_denominators(self):
        for change in (lambda c:c['temperature']['model'].update(status='MAGIC'),
                       lambda c:c['temperature']['model']['alpha_per_c'].update({'850':2.}),
                       lambda c:c['optical_reference'].update(enabled=True),
                       lambda c:c['temperature']['model'].update(status='EMPIRICAL',source_sha256='unknown'),
                       lambda c:c['mains'].update(harmonics=0)):
            c=config();change(c)
            with self.assertRaises(ValueError):validate_config(c)

    def test_temperature_characterization_matches_fixture(self):
        rows,_=simulate_temperature_calibration(config(),42,30)
        fitted,report=characterize(rows,config(),'temperature','a'*64,'simulation')
        validate_config(fitted);self.assertEqual(report['status'],'TRIAL')
        for ch in CHANNELS:self.assertAlmostEqual(fitted['temperature']['model']['alpha_per_c'][ch],ALPHA_TRIAL[ch],delta=.0003)
        f,g=process_records(rows,fitted,acquisition_config_version=config()['config_version'])
        self.assertTrue(all(x['group_decision']=='ACCEPTED' for x in g))
        raw=[];corrected=[]
        for r in f:
            raw.append((r['I940_mv']-310)**2);corrected.append((r['I940_input_mv']-310)**2)
        self.assertLess(np.mean(corrected),np.mean(raw)/10)

    def test_characterization_rejects_uncontrolled_or_unidentifiable_data(self):
        rr=records()
        with self.assertRaisesRegex(ValueError,'>=3'):characterize(rr,config(),'temperature','a'*64,'real')
        rr,_=simulate_temperature_calibration(config());rr[-1]['concentration']=50
        with self.assertRaisesRegex(ValueError,'metadata'):characterize(rr,config(),'temperature','a'*64,'real')
        rr=records();rr[0]['S850_on']=1
        # Group may still pass the reject-rate rule, but a whole invalid group must not be characterized.
        for r in rr:r['S850_on']=1
        with self.assertRaisesRegex(ValueError,'stable'):characterize(rr,config(),'optical-reference','a'*64,'real')

    def test_optical_baseline_characterization(self):
        fitted,report=characterize(records(),config(),'optical-reference','b'*64,'real')
        self.assertEqual(report['status'],'EMPIRICAL');validate_config(fitted)
        for ch in CHANNELS:self.assertEqual(fitted['optical_reference']['baseline_mv'][ch],100)

    def test_new_bubble_and_dirty_simulations(self):
        rr,truth=simulate(config(),42,30,scenarios=('stable','bubble_step','bubble_transient','dirty_cuvette'),fixed_optics=True)
        f,g=process_records(rr,config())
        self.assertEqual([x['group_decision'] for x in g],['ACCEPTED','REMEASURE','REMEASURE','ACCEPTED'])
        c=trial_reference(config());c['optical_reference']['baseline_mv']={ch:v for ch,v in zip(CHANNELS,(300.,310.,320.))}
        f,g=process_records(rr,c)
        self.assertEqual(g[-1]['group_decision'],'REMEASURE')


class MainsTests(unittest.TestCase):
    def waveform(self,fs=500,n=500):
        t=np.arange(n)/fs;target=100+0.01*t
        signal=target.copy()
        for freq,amp in ((50,2.),(100,1.),(150,.5)):signal+=amp*np.sin(2*np.pi*freq*t+.2)
        return t,target,signal

    def test_removes_three_harmonics_preserves_dc_and_linear_trend(self):
        t,target,y=self.waveform();filtered,mask,report=harmonic_filter(t,y,config())
        np.testing.assert_allclose(filtered,target,atol=1e-10)
        self.assertFalse(mask.any());self.assertAlmostEqual(report['harmonic_amplitudes_mv']['50.0'],2)
        self.assertAlmostEqual(report['harmonic_amplitudes_mv']['100.0'],1)
        self.assertAlmostEqual(report['harmonic_amplitudes_mv']['150.0'],.5)

    def test_spikes_are_masked_without_replacing_raw(self):
        t,target,y=self.waveform();y[250]+=30;original=y.copy()
        filtered,mask,report=harmonic_filter(t,y,config())
        self.assertTrue(mask[250]);self.assertTrue(np.isnan(filtered[250]));np.testing.assert_equal(y,original)
        self.assertLess(np.sqrt(np.nanmean((filtered-target)**2)),.01)

    def test_low_rate_nyquist_and_short_bursts_are_rejected(self):
        for fs,n in ((2,100),(128,100),(300,300),(500,30)):
            t,_,y=self.waveform(fs,n)
            with self.subTest(fs=fs,n=n),self.assertRaises(ValueError):harmonic_filter(t,y,config())

    def test_gaps_reverse_nonfinite_and_bad_shapes_rejected(self):
        t,_,y=self.waveform()
        for broken in (np.r_[t[:250],t[250:]+.1],t[::-1],np.r_[t[:-1],np.nan]):
            with self.assertRaises(ValueError):harmonic_filter(broken,y,config())
        with self.assertRaises(ValueError):harmonic_filter(t,y[:-1],config())

    def test_real_timestamps_small_jitter_work_without_resampling(self):
        rng=np.random.default_rng(10);t=np.cumsum(.002+rng.uniform(-.0001,.0001,500))
        target=100+0.01*t;y=target+2*np.sin(2*np.pi*50*t)+np.cos(2*np.pi*100*t)+.5*np.sin(2*np.pi*150*t)
        f,_,_=harmonic_filter(t,y,config());np.testing.assert_allclose(f,target,atol=1e-10)

    def test_legitimate_slow_variation_remains_visible_for_qc(self):
        t,_,y=self.waveform();y+=10*t
        filtered,mask,report=harmonic_filter(t,y,config())
        self.assertEqual(report['decision'],'REMEASURE');self.assertIn('TREND',report['flags'])
        self.assertGreater(filtered[-1]-filtered[0],9)

    def test_parser_exact_contract_and_repeated_segment(self):
        rows,_=simulate_bursts(config(),duration=.5)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'r.csv';write_csv(p,rows,BURST_COLUMNS)
            self.assertEqual(len(read_bursts(p)),9)
            write_csv(p,rows+[rows[0]],BURST_COLUMNS)
            with self.assertRaises(ValueError):read_bursts(p)
        for field,val in (('value_mv','nan'),('dev_ts_us','1.0'),('phase','OFF'),('channel','900')):
            r={k:str(v) for k,v in rows[0].items()};r[field]=val
            with self.assertRaises(ValueError):parse_burst_record([r[k] for k in BURST_COLUMNS])

    def test_saturation_cannot_be_repaired_by_harmonic_filter(self):
        rows,_=simulate_bursts(config(),duration=.5);rows[20]['value_mv']=1900.
        with self.assertRaisesRegex(ValueError,'SATURATION'):process_bursts([rows[:250]],config())

    def test_no_burst_config_mismatch_or_overwrite(self):
        rows,_=simulate_bursts(config(),duration=.5);rows[0]['config_version']='OTHER'
        with self.assertRaisesRegex(ValueError,'config'):process_bursts([rows[:250]],config())

    def test_phase_triplets_dark_correct_without_claiming_full_frame_qc(self):
        rows,_=simulate_bursts(config(),duration=.5)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'r.csv';write_csv(p,rows,BURST_COLUMNS)
            _,summary=process_bursts(read_bursts(p),config())
        joined=summarize_phase_triplets(summary,config())
        self.assertEqual(len(joined),3)
        for row in joined:
            self.assertAlmostEqual(row['I_after_mv'],300,delta=.03)
            self.assertEqual(row['decision'],'ADC_PHASES_ACCEPTED_NOT_FULL_FRAME_QC')
        incomplete=summarize_phase_triplets(summary[:1],config())[0]
        self.assertIn('INCOMPLETE_PHASE_SET',incomplete['flags']);self.assertIsNone(incomplete['I_after_mv'])
        broken=copy.deepcopy(summary[:3]);broken[1]['mean_after_mv']=broken[0]['mean_after_mv']+4
        self.assertIn('WEAK_SIGNAL',summarize_phase_triplets(broken,config())[0]['flags'])
        broken=copy.deepcopy(summary[:3]);broken[0]['end_us']=broken[1]['start_us']+1
        self.assertIn('PHASE_ORDER_INVALID',summarize_phase_triplets(broken,config())[0]['flags'])

    def test_unmodelled_frequency_residual_requires_recapture(self):
        t=np.arange(500)/500;y=7.5+2*np.sin(2*np.pi*49.3*t)
        _,_,summary=harmonic_filter(t,y,config())
        self.assertEqual(summary['decision'],'REMEASURE');self.assertIn('LIGHT_NOISE_RESIDUAL',summary['flags'])

    def test_mains_cli_staging_cleanup_and_no_overwrite(self):
        from scripts.process_mains import main
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'out'
            with self.assertRaises(SystemExit),__import__('contextlib').redirect_stderr(io.StringIO()):
                main(['--simulate','--data-source','simulation','--sample-rate','2','--output',str(out)])
            self.assertFalse(out.exists());self.assertFalse(list(Path(td).glob('.out-*')))
            out.mkdir();(out/'keep.txt').write_text('original')
            with self.assertRaises(SystemExit),__import__('contextlib').redirect_stderr(io.StringIO()):
                main(['--simulate','--data-source','simulation','--output',str(out)])
            self.assertEqual((out/'keep.txt').read_text(),'original')

    @unittest.skipUnless(shutil.which('g++'),'g++ unavailable')
    def test_native_firmware_burst_contract(self):
        with tempfile.TemporaryDirectory() as td:
            binary=Path(td)/'burst'
            subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I',str(ROOT/'firmware/include'),
                            str(ROOT/'firmware/test/native/burst_test.cpp'),'-o',str(binary)],check=True,capture_output=True)
            result=subprocess.run([str(binary)],check=True,capture_output=True,text=True)
            row=parse_burst_record(result.stdout.strip().split(','))
            self.assertEqual(row['dev_ts_us'],266000);self.assertEqual(row['value_mv'],307.5)


class BurstPort:
    def __init__(self,bad=None):self.queue=[];self.order=0;self.bad=bad;self.commands=[]
    def write(self,data):
        text=data.decode().strip();self.commands.append(text);w=text.split();seq=w[1];cmd=w[2]
        if cmd=='HELLO':self.queue.append(f'ACK {seq} OK protocol=2 burst_protocol=1 burst_adc_rate_sps=860\n'.encode())
        elif cmd=='STOP':self.queue.append(f'ACK {seq} {"ERROR rejected" if self.bad=="STOP" else "OK"}\n'.encode())
        elif cmd=='BURST':
            self.queue.append(f'ACK {seq} OK burst_protocol=1 adc_rate_sps=860\n'.encode());self.queue.append((','.join(BURST_COLUMNS)+'\n').encode())
            for i in range(int(w[5])):
                self.order+=2000;boot='OTHER' if self.bad=='BOOT' and i==2 else 'BOOT'
                value=307.5 if w[4]=='ON' else 7.5
                self.queue.append(f'{w[8]},{boot},{w[9]},{w[3]},{w[4]},{self.order},{value},{w[7]},{w[10]}\n'.encode())
            self.queue.append(b'# BURST_COMPLETE\n')
    def readline(self,*args):return self.queue.pop(0) if self.queue else b''
    def flush(self):pass


class BurstLoggerTests(unittest.TestCase):
    def args(self,out):return SimpleNamespace(output=str(out),session='SESSION',sample='S',samples=128,period_us=2000,
        ack_timeout=.05,idle_timeout=.05,channels=['850'],phases=list(PHASES))

    def test_capture_metadata_order_stop_hash_and_existing_file(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'r.csv';port=BurstPort();args=self.args(p)
            self.assertEqual(capture(port,args,config()),384)
            self.assertEqual(len(read_bursts(p)),3)
            m=json.loads(p.with_suffix('.capture.json').read_text());self.assertEqual(m['status'],'COMPLETE')
            self.assertEqual(m['raw_sha256'],sha256(p));self.assertTrue(m['stop_acknowledged'])
            with self.assertRaises(FileExistsError):capture(BurstPort(),args,config())

    def test_capture_stop_failure_and_boot_change_are_not_complete(self):
        for fault in ('STOP','BOOT'):
            with tempfile.TemporaryDirectory() as td:
                p=Path(td)/'r.csv'
                with self.assertRaises(ProtocolError):capture(BurstPort(fault),self.args(p),config())
                m=json.loads(p.with_suffix('.capture.json').read_text());self.assertNotEqual(m['status'],'COMPLETE')

    def test_processing_rejects_failed_or_tampered_capture(self):
        from scripts.process_mains import main
        with tempfile.TemporaryDirectory() as td:
            td=Path(td);p=td/'r.csv';capture(BurstPort(),self.args(p),config())
            m=json.loads(p.with_suffix('.capture.json').read_text());m['status']='FAILED';write_json(p.with_suffix('.capture.json'),m)
            with self.assertRaises(SystemExit),__import__('contextlib').redirect_stderr(io.StringIO()):
                main(['--input',str(p),'--data-source','real','--output',str(td/'out')])
            self.assertFalse((td/'out').exists())
            m['status']='COMPLETE';write_json(p.with_suffix('.capture.json'),m)
            p.write_text(p.read_text().replace('307.5','308.5',1))
            with self.assertRaises(SystemExit),__import__('contextlib').redirect_stderr(io.StringIO()):
                main(['--input',str(p),'--data-source','real','--output',str(td/'out')])


if __name__=='__main__':unittest.main()
