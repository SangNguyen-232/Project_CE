import copy
import csv
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from nir_pipeline.schema import WIRE_COLUMNS,V2_COLUMNS,read_csv
from nir_pipeline.config import DEFAULT_CONFIG
from serial_logger import capture,ProtocolError
from test_pipeline import records


class Firmware:
    def __init__(self,rows,fail=None):self.rows=rows;self.queue=[];self.commands=[];self.fail=fail
    def write(self,data):
        line=data.decode().strip();self.commands.append(line)
        _,seq,command=line.split(' ',2)
        if self.fail and command==self.fail:self.queue.append(f'ACK {seq} ERROR rejected\n'.encode());return
        ack=f'ACK {seq} OK'
        if command=='HELLO 2':ack+=' protocol=2 fw_version=test-v2'
        self.queue.append((ack+'\n').encode())
        if command=='START':
            self.queue.append((','.join(WIRE_COLUMNS)+'\n').encode())
            for row in self.rows:
                self.queue.append((','.join(str(row[k]) for k in WIRE_COLUMNS)+'\n').encode())
    def readline(self):return self.queue.pop(0) if self.queue else b''
    def flush(self):pass


class LoggerTests(unittest.TestCase):
    def args(self,path):
        return SimpleNamespace(output=str(path),session='SESSION',batch='B',sample='S',sample_type='STANDARD',
            cuvette='C',conc=100.,reps=3,interval=500,continuous=False,ack_timeout=.05,idle_timeout=.05)

    def test_ack_stop_and_preserved_device_time(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'r.csv';rr=records(3);fw=Firmware(rr)
            self.assertEqual(capture(fw,self.args(p),copy.deepcopy(DEFAULT_CONFIG)),3)
            result,bad=read_csv(p);self.assertFalse(bad)
            self.assertEqual(result[0]['timestamp'],rr[0]['timestamp'])
            self.assertEqual(result[0]['dev_ts_ms'],rr[0]['dev_ts_ms'])
            self.assertNotEqual(result[0]['host_received_at_utc'],rr[0]['host_received_at_utc'])
            self.assertTrue(fw.commands[-1].endswith('STOP'))
            manifest=json.loads(next(Path(td).glob('*.manifest.json')).read_text())
            self.assertTrue(manifest['stop_acknowledged'])

    def test_malformed_and_duplicates_not_written(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'r.csv';rr=records(3);bad=copy.deepcopy(rr[0]);bad['S850_on']='NaN'
            fw=Firmware([bad,rr[0],rr[0],*rr[1:]])
            self.assertEqual(capture(fw,self.args(p),copy.deepcopy(DEFAULT_CONFIG)),3)
            good,bad=read_csv(p);self.assertEqual(len(good),3);self.assertFalse(bad)
            manifest=json.loads(next(Path(td).glob('*.manifest.json')).read_text())
            self.assertEqual(manifest['invalid_records'],2)

    def test_ack_failure_attempts_stop(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'r.csv';fw=Firmware([],fail='SET SAMPLE S')
            with self.assertRaises(ProtocolError):capture(fw,self.args(p),copy.deepcopy(DEFAULT_CONFIG))
            self.assertFalse(p.exists());self.assertTrue(fw.commands[-1].endswith('STOP'))

    def test_existing_header_checked(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'r.csv';p.write_text('a,b\n1,2\n');before=p.read_bytes()
            with self.assertRaises(ValueError):capture(Firmware([]),self.args(p),copy.deepcopy(DEFAULT_CONFIG))
            self.assertEqual(p.read_bytes(),before)

    def test_stop_failure_is_not_reported_as_complete(self):
        from nir_pipeline.runner import run
        from nir_pipeline.provenance import write_json
        with tempfile.TemporaryDirectory() as td:
            td=Path(td);p=td/'r.csv';cfg=copy.deepcopy(DEFAULT_CONFIG)
            args=self.args(p);args.reps=30
            with self.assertRaises(ProtocolError):capture(Firmware(records(30),fail='STOP'),args,cfg)
            manifest=json.loads(next(td.glob('*.manifest.json')).read_text())
            self.assertEqual(manifest['status'],'STOP_UNVERIFIED');self.assertFalse(manifest['stop_acknowledged'])
            write_json(td/'config.json',cfg)
            f,g,m=run(p,td/'config.json',td/'out','real')
            self.assertEqual(g[0]['group_decision'],'REMEASURE')
            self.assertEqual(m['counts']['clean_dataset.csv'],0)
            self.assertIn('CAPTURE_INCOMPLETE_OR_STOP_UNVERIFIED',(td/'out/invalid_records.csv').read_text())

    def test_capture_hash_detects_raw_tampering(self):
        from nir_pipeline.acquisition import capture_evidence
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'r.csv'
            capture(Firmware(records(3)),self.args(p),copy.deepcopy(DEFAULT_CONFIG))
            capture_evidence(p)
            p.write_text(p.read_text().replace('107.5','108.5',1))
            with self.assertRaisesRegex(ValueError,'hash mismatch'):capture_evidence(p)

    def test_boot_change_stops_capture(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'r.csv';rr=records(3);rr[1]['boot_id']='NEW'
            with self.assertRaisesRegex(ProtocolError,'Boot changed'):
                capture(Firmware(rr),self.args(p),copy.deepcopy(DEFAULT_CONFIG))
            manifest=json.loads(next(Path(td).glob('*.manifest.json')).read_text())
            self.assertEqual(manifest['status'],'FAILED');self.assertTrue(manifest['stop_acknowledged'])


if __name__=='__main__':unittest.main()
