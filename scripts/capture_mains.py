#!/usr/bin/env python3
"""Acquire timestamped ADC phase bursts; no averaging or mains filter in firmware."""
import argparse,csv,logging,time,math
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from serial_logger import RequestClient,ProtocolError
from nir_pipeline.config import load_config
from nir_pipeline.schema import CHANNELS,validate_identifier
from nir_pipeline.mains import BURST_COLUMNS,PHASES,parse_burst_record,read_bursts
from nir_pipeline.provenance import write_json,sha256,code_identity,utc_now


def capture(port,args,config):
    for value in (args.session,args.sample,config['config_version']):validate_identifier(value)
    if any(not math.isfinite(t) or t<=0 for t in (args.ack_timeout,args.idle_timeout)):
        raise ValueError('Finite positive ACK and idle timeouts required')
    if not 128<=args.samples<=2000 or not 2000<=args.period_us<=3000:raise ValueError('samples 128..2000 and period_us 2000..3000 required')
    if (args.samples-1)*args.period_us/1e6*config['mains']['fundamental_hz']<config['mains']['min_cycles']:
        raise ValueError('Requested burst is too short for mains analysis')
    out=Path(args.output);wire=out.with_suffix('.wire.bin');metadata=out.with_suffix('.capture.json')
    if any(p.exists() for p in (out,wire,metadata)):raise FileExistsError('Use new raw/sidecar paths')
    out.parent.mkdir(parents=True,exist_ok=True);count=0;boot=None;last=-1;status='FAILED';stopped=False;stop_error=None
    with wire.open('wb') as transport:
        client=RequestClient(port,transport,args.ack_timeout)
        try:
            hello=dict(part.split('=',1) for part in client.send('HELLO 2').split() if '=' in part)
            if hello.get('burst_protocol')!='1' or hello.get('burst_adc_rate_sps')!='860':raise ProtocolError('Firmware does not support ADC burst protocol 1')
            with out.open('w',newline='',encoding='utf-8') as stream:
                writer=csv.writer(stream);writer.writerow(BURST_COLUMNS);stream.flush()
                for ch in args.channels:
                    for phase in args.phases:
                        command=f"BURST {ch} {phase} {args.samples} {args.period_us} {config['hardware']['pga_mv']} {args.session} {args.sample} {config['config_version']}"
                        reply=client.send(command)
                        if 'burst_protocol=1' not in reply:raise ProtocolError('BURST ACK lacks protocol version')
                        header=client.readline()
                        if next(csv.reader([header]),None)!=BURST_COLUMNS:raise ProtocolError('ADC burst header mismatch')
                        received=0;deadline=time.monotonic()+args.idle_timeout
                        while received<args.samples:
                            if time.monotonic()>deadline:raise ProtocolError('ADC burst idle timeout')
                            line=client.readline()
                            if not line:continue
                            if line.startswith('#'):
                                if 'FAULT' in line:raise ProtocolError(line)
                                continue
                            values=next(csv.reader([line],strict=True));row=parse_burst_record(values)
                            if (row['session_id'],row['sample_id'],row['channel'],row['phase'],row['pga_mv'],row['config_version'])!=(args.session,args.sample,ch,phase,config['hardware']['pga_mv'],config['config_version']):
                                raise ProtocolError('Burst metadata differs from acknowledged settings')
                            if boot is not None and row['boot_id']!=boot:raise ProtocolError('Boot changed during burst acquisition')
                            if row['dev_ts_us']<=last:raise ProtocolError('ADC burst clock reversed or duplicated')
                            boot=row['boot_id'];last=row['dev_ts_us'];writer.writerow(values);stream.flush()
                            received+=1;count+=1;deadline=time.monotonic()+args.idle_timeout
                        # Explicit STOP acknowledges LED shutdown between phases, including completion races.
                        client.send('STOP')
            read_bursts(out);status='COMPLETE'
        finally:
            try:client.send('STOP');stopped=True
            except (ProtocolError,OSError) as e:stop_error=str(e);status='STOP_UNVERIFIED'
            write_json(metadata,{'status':status,'stop_acknowledged':stopped,'stop_error':stop_error,
                'data_source':'real','kind':'ADC_PHASE_BURST_PROTOCOL_1','clock':'device_readout_us_not_UTC',
                'created_at_utc':utc_now(),'samples':count,'boot_id':boot,
                'raw_sha256':sha256(out) if out.exists() else None,'wire_sha256':sha256(wire),
                'config':config,'settings':{'samples_per_phase':args.samples,'period_us':args.period_us,'channels':args.channels,'phases':args.phases},
                'firmware_hello':locals().get('hello',{}),'burst_adc_rate_sps':860,
                'note':'ADC 860 SPS, host-requested readout cadence; actual timestamps must pass Python timing QC. Does not contain temperature/light telemetry for full frame QC.',
                **code_identity()})
    if not stopped:raise ProtocolError('STOP unverified after ADC burst')
    return count


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port',required=True);p.add_argument('--session',required=True);p.add_argument('--sample',required=True)
    p.add_argument('--config',default='calibration_config.json');p.add_argument('--output',required=True)
    p.add_argument('--samples',type=int,default=500);p.add_argument('--period-us',type=int,default=2000)
    p.add_argument('--channels',nargs='+',choices=CHANNELS,default=list(CHANNELS))
    p.add_argument('--phases',nargs='+',choices=PHASES,default=list(PHASES))
    p.add_argument('--baud',type=int,default=115200);p.add_argument('--uart',action='store_true')
    p.add_argument('--ack-timeout',type=float,default=3);p.add_argument('--idle-timeout',type=float,default=5)
    a=p.parse_args(argv)
    if a.uart and a.baud<921600:p.error('Burst CSV needs UART >=921600 baud; native USB CDC is recommended')
    if len(set(a.channels))!=len(a.channels) or len(set(a.phases))!=len(a.phases):p.error('No duplicate channels/phases')
    try:
        import serial
        port=serial.Serial(port=None,baudrate=a.baud,timeout=.2,write_timeout=1);port.dtr=not a.uart;port.rts=not a.uart;port.port=a.port
        with port:count=capture(port,a,load_config(a.config))
        print(f'{count} raw ADC observations saved to {a.output}');return 0
    except (ImportError,ValueError,OSError,ProtocolError,csv.Error) as e:logging.error('%s',e);return 1
    except KeyboardInterrupt:return 130


if __name__=='__main__':raise SystemExit(main())
