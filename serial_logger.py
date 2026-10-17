#!/usr/bin/env python3
"""Version-2 Serial acquisition. Firmware contract: SOURCE_CODE_CHANGE_ANALYSIS.md#firmware-contract."""
import argparse
import csv
import io
import json
import logging
import time
from pathlib import Path
from nir_pipeline.schema import V2_COLUMNS,WIRE_COLUMNS,RecordValidator,SchemaError,read_csv
from nir_pipeline.config import load_config
from nir_pipeline.provenance import write_json,write_csv,sha256,environment,code_identity,utc_now

LOG=logging.getLogger(__name__)


class ProtocolError(RuntimeError):
    pass


class RequestClient:
    def __init__(self,port,wire_log,timeout=3.0):
        self.port=port;self.wire_log=wire_log;self.timeout=timeout;self.sequence=0

    def readline(self):
        raw=self.port.readline()
        if raw:
            self.wire_log.write(raw);self.wire_log.flush()
            try: return raw.decode('utf-8',errors='strict').rstrip('\r\n')
            except UnicodeDecodeError as exc: raise ProtocolError('Non UTF-8 serial data; raw bytes preserved') from exc
        return ''

    def send(self,command):
        self.sequence+=1;seq=self.sequence
        self.port.write(f'REQ {seq} {command}\n'.encode('utf-8'))
        self.port.flush();deadline=time.monotonic()+self.timeout
        while time.monotonic()<deadline:
            line=self.readline()
            if not line or line.startswith('#'): continue
            parts=line.split(' ',3)
            if len(parts)>=3 and parts[:2]==['ACK',str(seq)]:
                if parts[2]!='OK': raise ProtocolError(f'Command rejected: {command}: {line}')
                return parts[3] if len(parts)==4 else ''
            raise ProtocolError(f'Unexpected message while awaiting ACK {seq}: {line}')
        raise ProtocolError(f'ACK timeout: {command}')


def capture(port,args,config):
    target=Path(args.output);target.parent.mkdir(parents=True,exist_ok=True)
    validator=RecordValidator()
    if target.exists():
        records,invalid=read_csv(target,2)
        if invalid: raise ValueError('Existing raw has invalid rows; do not append')
        with target.open(encoding='utf-8',newline='') as f:
            reader=csv.reader(f);next(reader)
            for values in reader: validator.validate(values)
    token=utc_now().replace(':','').replace('+','_')
    manifest_path=target.with_name(target.name+f'.{token}.manifest.json')
    errors=[];count=0;stopped=False;session_started=False;status='FAILED';ack_log=[]
    wire_path=target.with_suffix(target.suffix+'.wire.bin')
    with wire_path.open('ab') as wire:
        client=RequestClient(port,wire,args.ack_timeout)
        try:
            hello=client.send('HELLO 2')
            info=dict(part.split('=',1) for part in hello.split() if '=' in part)
            if info.get('protocol')!='2' or not info.get('fw_version'):
                raise ProtocolError('HELLO must acknowledge protocol=2 and fw_version')
            settings={'SESSION':args.session,'BATCH':args.batch,'SAMPLE':args.sample,'SAMPLE_TYPE':args.sample_type,
                'CUVETTE':args.cuvette,'CONC':args.conc,'PGA_MV':config['hardware']['pga_mv'],
                'CONFIG_VERSION':config['config_version'],'REPS':args.reps,'INTERVAL':args.interval}
            for name,value in settings.items():
                if any(ch in str(value) for ch in ('\n','\r',' ',',')):
                    raise ValueError(f'Serial setting {name} cannot contain whitespace/comma')
                command=f'SET {name} {value}';client.send(command);ack_log.append(command)
            client.send('MODE MEAS');client.send('START');session_started=True
            new_file=not target.exists() or target.stat().st_size==0
            with target.open('a',encoding='utf-8',newline='') as output:
                if new_file: csv.writer(output).writerow(V2_COLUMNS)
                header_seen=False;last_valid=time.monotonic()
                while args.continuous or count<args.reps:
                    if time.monotonic()-last_valid>args.idle_timeout:
                        raise ProtocolError('No valid frame before idle timeout')
                    line=client.readline()
                    if not line or line.startswith('#'): continue
                    if line.startswith('session_id,'):
                        if next(csv.reader([line]))!=WIRE_COLUMNS: raise ProtocolError('Firmware header mismatch')
                        header_seen=True;continue
                    if not header_seen: raise ProtocolError('Firmware must send exact v2 wire header after START ACK')
                    received=utc_now()
                    try:
                        values=next(csv.reader([line],strict=True))
                        if len(values)!=len(WIRE_COLUMNS): raise SchemaError('INVALID_RECORD: wire requires exactly 33 columns')
                        # Verify identity before committing validator order state.
                        raw=dict(zip(WIRE_COLUMNS,values))
                        expected={'session_id':args.session,'batch_id':args.batch,'sample_id':args.sample,
                            'sample_type':args.sample_type,'cuvette_id':args.cuvette,'config_version':config['config_version'],
                            'pga_mv':str(config['hardware']['pga_mv']),'fw_version':info['fw_version']}
                        if any(raw[k]!=str(v) for k,v in expected.items()):
                            raise SchemaError('INVALID_RECORD: frame metadata disagrees with ACKed plan')
                        validator.validate(values+[received])
                    except (SchemaError,csv.Error,StopIteration) as exc:
                        errors.append({'host_received_at_utc':received,'reason':str(exc),'raw_record':line})
                        continue
                    # Preserve lexical device fields, including its original timestamp.
                    output.write(line+','+received+'\n');output.flush()
                    count+=1;last_valid=time.monotonic()
            status='COMPLETE'
        finally:
            try: client.send('STOP');stopped=True
            except (ProtocolError,OSError): LOG.error('STOP not acknowledged; firmware shutdown unverified')
            write_csv(manifest_path.with_suffix('.invalid_records.csv'),errors,
                ['host_received_at_utc','reason','raw_record'])
            write_json(manifest_path,{'status':status,'source':'REAL_SERIAL_NOT_VALIDATED','created_at_utc':utc_now(),
                'sample_type_source':'CLI_PLAN_ACKNOWLEDGED','settings_acknowledged':ack_log,
                'session_started':session_started,'valid_frames_recorded':count,'invalid_records':len(errors),
                'stop_acknowledged':stopped,'raw_path':str(target.resolve()),
                'raw_sha256':sha256(target) if target.exists() else None,'wire_sha256':sha256(wire_path),
                'config':config,'environment':environment(),**code_identity()})
    return count


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--list-ports',action='store_true');p.add_argument('--port')
    p.add_argument('--baud',type=int,default=115200);p.add_argument('--output',default='data/real_raw_v2.csv')
    p.add_argument('--config',default='calibration_config.json')
    for field in ('session','batch','sample','sample-type','cuvette'): p.add_argument('--'+field)
    p.add_argument('--conc',type=float);p.add_argument('--reps',type=int,default=30)
    p.add_argument('--interval',type=int,default=500);p.add_argument('--continuous',action='store_true')
    p.add_argument('--ack-timeout',type=float,default=3);p.add_argument('--idle-timeout',type=float,default=15)
    args=p.parse_args(argv);logging.basicConfig(level=logging.INFO,format='%(levelname)s %(message)s')
    try:
        import serial
        import serial.tools.list_ports
        if args.list_ports:
            for port in serial.tools.list_ports.comports(): print(port.device,port.description)
            return 0
        if not args.port or any(getattr(args,k) is None for k in ('session','batch','sample','sample_type','cuvette','conc')):
            p.error('Explicit port, session, batch, sample, sample-type, cuvette and conc are required')
        if args.sample_type not in ('AIR','WATER_BRACKET','STANDARD') or args.reps<1 or args.interval<1 or min(args.ack_timeout,args.idle_timeout)<=0:
            p.error('Invalid acquisition plan')
        config=load_config(args.config)
        with serial.Serial(args.port,args.baud,timeout=0.2,write_timeout=1) as port:
            capture(port,args,config)
        return 0
    except ImportError:
        LOG.error('Install pyserial in the active environment');return 1
    except (ValueError,OSError,ProtocolError) as exc:
        LOG.error('%s',exc);return 1
    except KeyboardInterrupt:
        LOG.info('Acquisition interrupted; see manifest for STOP acknowledgement');return 130


if __name__=='__main__':
    raise SystemExit(main())
