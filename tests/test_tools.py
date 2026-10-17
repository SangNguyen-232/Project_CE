import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from test_pipeline import records,config
from nir_pipeline.schema import V1_COLUMNS,V2_EXTRA,V2_COLUMNS,read_csv
from nir_pipeline.provenance import write_csv,write_json
from scripts.migrate_v1 import migrate
from scripts.calibrate_noise import characterize
from scripts.benchmark_filters import run_benchmark,sap_sha256,SAP_BEGIN,SAP_END


class ToolTests(unittest.TestCase):
    def test_explicit_migration_and_no_inference(self):
        with tempfile.TemporaryDirectory() as td:
            td=Path(td);raw=td/'v1.csv';mapping=td/'meta.json';out=td/'v2.csv'
            rr=records(3);write_csv(raw,rr,V1_COLUMNS)
            write_json(mapping,{str(i+2):{k:r[k] for k in V2_EXTRA} for i,r in enumerate(rr)})
            migrate(raw,mapping,out)
            good,bad=read_csv(out);self.assertEqual(len(good),3);self.assertFalse(bad)
            incomplete={str(i+2):{k:r[k] for k in V2_EXTRA if k!='sample_type'} for i,r in enumerate(rr)}
            write_json(mapping,incomplete)
            with self.assertRaises(ValueError):migrate(raw,mapping,td/'fail.csv')

    def test_noise_characterization_does_not_certify(self):
        with tempfile.TemporaryDirectory() as td:
            td=Path(td);raw=td/'raw.csv';cfg=td/'c.json';out=td/'noise.json'
            write_csv(raw,records(kind='WATER_BRACKET'),V2_COLUMNS);write_json(cfg,config())
            profile=characterize(raw,cfg,out,'simulation')
            self.assertEqual(profile['status'],'SIMULATED_NOT_EMPIRICAL')
            self.assertFalse(profile['thresholds_locked'])
            self.assertIsNone(profile['channels']['850']['noise_model'])
            self.assertIsNone(profile['channels']['850']['refill_uncertainty_mv'])

    def test_real_run_cannot_claim_calibrated_from_metadata_only(self):
        from nir_pipeline.runner import run
        with tempfile.TemporaryDirectory() as td:
            td=Path(td);cfg=td/'c.json';raw=td/'raw.csv';c=config();c['status']='CALIBRATED'
            write_json(cfg,c);write_csv(raw,records(),V2_COLUMNS)
            with self.assertRaisesRegex(ValueError,'verified hardware'):run(raw,cfg,td/'out','real')

    def test_declared_schema_matches_code(self):
        root=Path(__file__).resolve().parents[1]
        schema=json.loads((root/'schemas/raw_v2.schema.json').read_text())
        self.assertEqual(schema['required'],V2_COLUMNS)
        self.assertEqual(set(schema['properties']),set(V2_COLUMNS))

    def test_all_invalid_preserves_quarantine_and_failure_manifest(self):
        from nir_pipeline.runner import run
        with tempfile.TemporaryDirectory() as td:
            td=Path(td);cfg=td/'c.json';raw=td/'raw.csv';rr=records(3)
            for r in rr:r['S850_on']='NaN'
            write_json(cfg,config());write_csv(raw,rr,V2_COLUMNS)
            with self.assertRaisesRegex(ValueError,'quarantine'):run(raw,cfg,td/'out')
            m=json.loads((td/'out/manifest.json').read_text())
            self.assertEqual(m['run_status'],'FAILED_NO_VALID_RECORDS')
            self.assertEqual(m['counts']['invalid_records'],3)

    def test_invalid_hint_counted_once_across_revisited_sample(self):
        from nir_pipeline.core import process_records
        rr=records(5,sample='A')+records(5,sample='B',start=6)+records(5,sample='A',start=11)
        for i,r in enumerate(rr):r['source_line']=i+2
        bad=[{'source_line':3,'session_id_hint':'SESSION','boot_id_hint':'BOOT','sample_id_hint':'A'}]
        _,groups,_=process_records(rr,config(),bad)
        self.assertEqual(sum(g['n_raw'] for g in groups),16)
        self.assertEqual([g['n_raw'] for g in groups],[6,5,5])

    def test_heldout_requires_lock(self):
        with tempfile.TemporaryDirectory() as td:
            td=Path(td);cfg=td/'c.json';write_json(cfg,config())
            with self.assertRaisesRegex(ValueError,'lock'):run_benchmark(cfg,td/'out','heldout',2)

    def test_locked_config_change_is_rejected_before_test(self):
        from nir_pipeline.provenance import code_identity
        with tempfile.TemporaryDirectory() as td:
            td=Path(td);cfg=td/'c.json';write_json(cfg,config());lock=td/'lock.json'
            write_json(lock,{'config_sha256':'not-the-current-hash','code_identity':code_identity(),
                'test_seed_start':10000,'sap_sha256':sap_sha256()})
            with self.assertRaisesRegex(ValueError,'changed'):run_benchmark(cfg,td/'out','heldout',2,lock)

    def test_sap_hash_ignores_surrounding_prose_but_tracks_plan(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'document.txt'
            p.write_text(f'Introduction\n{SAP_BEGIN}\nPlan v1\n{SAP_END}\nResults',encoding='utf-8')
            first=sap_sha256(p)
            p.write_text(f'Edited introduction\n{SAP_BEGIN}\nPlan v1\n{SAP_END}\nNew results',encoding='utf-8')
            self.assertEqual(sap_sha256(p),first)
            p.write_text(f'Introduction\n{SAP_BEGIN}\nPlan v2\n{SAP_END}\nResults',encoding='utf-8')
            self.assertNotEqual(sap_sha256(p),first)

    def test_sap_hash_rejects_missing_duplicate_reversed_or_empty_section(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'document.txt'
            for document in ('No plan',f'{SAP_BEGIN}Plan',f'{SAP_BEGIN}A{SAP_BEGIN}B{SAP_END}',
                             f'{SAP_BEGIN}A{SAP_END}{SAP_END}',f'{SAP_END}Plan{SAP_BEGIN}',
                             f'{SAP_BEGIN}\n  \n{SAP_END}'):
                with self.subTest(document=document):
                    p.write_text(document,encoding='utf-8')
                    with self.assertRaises(ValueError):sap_sha256(p)

    def test_locked_sap_change_is_rejected_before_test(self):
        from nir_pipeline.provenance import code_identity,sha256
        with tempfile.TemporaryDirectory() as td:
            td=Path(td);cfg=td/'c.json';write_json(cfg,config());lock=td/'lock.json'
            write_json(lock,{'config_sha256':sha256(cfg),'code_identity':code_identity(),
                'test_seed_start':10000,'sap_sha256':'not-the-current-sap-hash'})
            with self.assertRaisesRegex(ValueError,'SAP changed'):
                run_benchmark(cfg,td/'out','heldout',2,lock)

    def test_unstable_group_excluded_from_clean_output(self):
        from nir_pipeline.runner import run
        with tempfile.TemporaryDirectory() as td:
            td=Path(td);cfg=td/'c.json';raw=td/'raw.csv';rr=records()
            for r in rr[15:]:r['S940_on']+=30
            write_json(cfg,config());write_csv(raw,rr,V2_COLUMNS)
            _,g,_,_,_=run(raw,cfg,td/'out')
            self.assertEqual(g[0]['group_decision'],'REMEASURE')
            import csv
            with (td/'out/clean_dataset.csv').open() as f:self.assertEqual(list(csv.DictReader(f)),[])


if __name__=='__main__':unittest.main()
