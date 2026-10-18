#!/usr/bin/env python3
"""Capture one post-firmware NIR signal group using protocol 2."""
import argparse
import csv
import logging
import math
import time
from pathlib import Path

from nir_pipeline.schema import (V2_COLUMNS, WIRE_COLUMNS, RecordValidator, SchemaError,
                                 read_csv, validate_identifier)
from nir_pipeline.config import load_config
from nir_pipeline.provenance import write_json, write_csv, sha256, environment, code_identity, utc_now

LOG = logging.getLogger(__name__)
MAX_LINE_BYTES = 8192


class ProtocolError(RuntimeError):
    pass


class RequestClient:
    def __init__(self, port, wire_log, timeout=3.0):
        self.port, self.wire_log, self.timeout = port, wire_log, timeout
        self.sequence = 0

    def readline(self):
        # pyserial accepts size; test transports may implement readline() only.
        try:
            raw = self.port.readline(MAX_LINE_BYTES+1)
        except TypeError:
            raw = self.port.readline()
        if not raw:
            return ''
        self.wire_log.write(raw)
        self.wire_log.flush()
        if len(raw) > MAX_LINE_BYTES or not raw.endswith(b'\n'):
            raise ProtocolError('Oversized/unterminated serial line; received bytes preserved')
        try:
            return raw.decode('utf-8', errors='strict').rstrip('\r\n')
        except UnicodeDecodeError as exc:
            raise ProtocolError('Non UTF-8 serial data; received bytes preserved') from exc

    def send(self, command):
        self.sequence += 1
        seq = self.sequence
        self.port.write(f'REQ {seq} {command}\n'.encode('utf-8'))
        self.port.flush()
        deadline = time.monotonic()+self.timeout
        while time.monotonic() < deadline:
            line = self.readline()
            if not line or line.startswith('#'):
                continue
            # A frame already in flight before STOP can precede its ACK.
            if command == 'STOP' and ',' in line and not line.startswith('ACK '):
                continue
            parts = line.split(' ', 3)
            if len(parts) >= 3 and parts[:2] == ['ACK', str(seq)]:
                if parts[2] != 'OK':
                    raise ProtocolError(f'Command rejected: {command}: {line}')
                return parts[3] if len(parts) == 4 else ''
            raise ProtocolError(f'Unexpected message while awaiting ACK {seq}: {line}')
        raise ProtocolError(f'ACK timeout: {command}')


def validate_acquisition(args, config):
    for name in ('session', 'batch', 'sample', 'cuvette'):
        validate_identifier(getattr(args, name))
    if (args.sample_type not in ('AIR', 'WATER_BRACKET', 'STANDARD') or
            not math.isfinite(args.conc) or args.conc < 0):
        raise ValueError('Finite, nonnegative concentration and explicit sample type required')
    if type(args.reps) is not int or args.reps < 1:
        raise ValueError('Positive integer reps required')
    if args.interval != config['group_qc']['cadence_ms']:
        raise ValueError('Acquisition interval must match group_qc.cadence_ms; version the config first')
    if not all(math.isfinite(v) and v > 0 for v in (args.ack_timeout, args.idle_timeout)):
        raise ValueError('Positive finite ACK/idle timeouts required')


def capture(port, args, config):
    validate_acquisition(args, config)
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    validator, existing_count = RecordValidator(), 0
    if target.exists() and target.stat().st_size:
        records, invalid = read_csv(target, 2)
        if invalid:
            raise ValueError('Existing raw has invalid rows; do not append')
        existing_count = len(records)
        with target.open(encoding='utf-8-sig', newline='') as f:
            reader = csv.reader(f)
            next(reader)
            for values in reader:
                validator.validate(values)
    token = utc_now().replace(':', '').replace('+', '_')
    manifest_path = target.with_name(target.name+f'.{token}.manifest.json')
    errors, ack_log = [], []
    count, stopped, start_acknowledged, status = 0, False, False, 'FAILED'
    wire_path = target.with_suffix(target.suffix+'.wire.bin')
    wire_start = wire_path.stat().st_size if wire_path.exists() else 0
    raw_before = sha256(target) if target.exists() else None
    expected = {'session_id': args.session, 'batch_id': args.batch, 'sample_id': args.sample,
                'sample_type': args.sample_type, 'cuvette_id': args.cuvette,
                'config_version': config['config_version'], 'pga_mv': str(config['hardware']['pga_mv'])}
    acquired_boot = None
    stop_error = None
    with wire_path.open('ab') as wire:
        client = RequestClient(port, wire, args.ack_timeout)
        client.sequence = getattr(args, '_sequence', 0)
        try:
            hello = client.send('HELLO 2')
            info = dict(part.split('=', 1) for part in hello.split() if '=' in part)
            if info.get('protocol') != '2' or not info.get('fw_version'):
                raise ProtocolError('HELLO must acknowledge protocol=2 and fw_version')
            expected['fw_version'] = info['fw_version']
            for name, wanted in (('adc_rate_sps', config['hardware']['adc_rate_sps']),
                                 ('tsl_gain', config['hardware']['tsl_gain']),
                                 ('tsl_integration_ms', config['hardware']['tsl_integration_ms'])):
                if name in info and info[name] != str(wanted):
                    raise ProtocolError(f'Firmware {name} differs from config')
            settings = {'SESSION': args.session, 'BATCH': args.batch, 'SAMPLE': args.sample,
                        'SAMPLE_TYPE': args.sample_type, 'CUVETTE': args.cuvette, 'CONC': args.conc,
                        'PGA_MV': config['hardware']['pga_mv'], 'CONFIG_VERSION': config['config_version'],
                        'REPS': 0 if args.continuous else args.reps, 'INTERVAL': args.interval}
            for name, value in settings.items():
                if any(ch.isspace() or ch == ',' for ch in str(value)):
                    raise ValueError(f'Serial setting {name} cannot contain whitespace/comma')
                command = f'SET {name} {value}'
                client.send(command)
                ack_log.append(command)
            client.send('MODE MEAS')
            client.send('START')
            start_acknowledged = True
            new_file = not target.exists() or target.stat().st_size == 0
            with target.open('a', encoding='utf-8', newline='') as output:
                if new_file:
                    csv.writer(output).writerow(V2_COLUMNS)
                header_seen, last_valid = False, time.monotonic()
                while args.continuous or count < args.reps:
                    if time.monotonic()-last_valid > args.idle_timeout:
                        raise ProtocolError('No valid frame before idle timeout')
                    line = client.readline()
                    if not line or line.startswith('#'):
                        continue
                    if not header_seen:
                        try:
                            header = next(csv.reader([line], strict=True))
                        except (csv.Error, StopIteration) as exc:
                            raise ProtocolError('Firmware header mismatch') from exc
                        if header != WIRE_COLUMNS:
                            raise ProtocolError('Firmware header mismatch')
                        header_seen = True
                        continue
                    if line == ','.join(WIRE_COLUMNS):
                        raise ProtocolError('Firmware repeated header during capture')
                    received = utc_now()
                    raw = {}
                    try:
                        values = next(csv.reader([line], strict=True))
                        if len(values) != len(WIRE_COLUMNS):
                            raise SchemaError('INVALID_RECORD: wire requires exactly 33 columns')
                        raw = dict(zip(WIRE_COLUMNS, values))
                        if any(raw[k] != str(v) for k, v in expected.items()):
                            raise SchemaError('INVALID_RECORD: frame metadata disagrees with ACKed settings')
                        if not math.isclose(float(raw['concentration']), args.conc, rel_tol=1e-9, abs_tol=1e-9):
                            raise SchemaError('INVALID_RECORD: concentration disagrees with ACKed settings')
                        required_boot = getattr(args, 'expected_boot', None) or acquired_boot
                        if required_boot is not None and raw['boot_id'] != required_boot:
                            raise ProtocolError('Boot changed during capture; start a new group')
                        validator.validate(values+[received])
                        acquired_boot = raw['boot_id']
                    except (SchemaError, csv.Error, StopIteration, ValueError) as exc:
                        errors.append({'host_received_at_utc': received, 'reason': str(exc), 'raw_record': line,
                                       'source_line': existing_count+count+2,
                                       'session_id_hint': args.session, 'sample_id_hint': args.sample,
                                       'boot_id_hint': acquired_boot or getattr(args, 'expected_boot', None) or
                                       raw.get('boot_id', '')})
                        continue
                    output.write(line+','+received+'\n')
                    output.flush()
                    count += 1
                    last_valid = time.monotonic()
            status = 'COMPLETE'
        finally:
            try:
                client.send('STOP')
                stopped = True
            except (ProtocolError, OSError) as exc:
                stop_error = str(exc)
                LOG.error('STOP not acknowledged; firmware shutdown unverified: %s', exc)
                if status == 'COMPLETE':
                    status = 'STOP_UNVERIFIED'
            args._sequence = client.sequence
            error_path = manifest_path.with_suffix('.invalid_records.csv')
            for error in errors:
                if acquired_boot:
                    error['boot_id_hint'] = acquired_boot
            write_csv(error_path, errors, ['host_received_at_utc', 'reason', 'raw_record', 'source_line',
                                          'session_id_hint', 'boot_id_hint', 'sample_id_hint'])
            write_json(manifest_path, {'capture_format_version': 2, 'status': status,
                'source': 'REAL_SERIAL_NOT_VALIDATED', 'created_at_utc': utc_now(),
                'sample_type_source': 'CLI_SETTINGS_ACKNOWLEDGED', 'settings_acknowledged': ack_log,
                'expected_metadata': {**expected, 'concentration': args.conc}, 'boot_id': acquired_boot,
                'session_started': start_acknowledged, 'start_acknowledged': start_acknowledged,
                'valid_frames_recorded': count, 'invalid_records': len(errors),
                'stop_acknowledged': stopped, 'stop_error': stop_error,
                'raw_path': str(target.resolve()), 'raw_sha256_before': raw_before,
                'raw_sha256': sha256(target) if target.exists() else None,
                'raw_records_before': existing_count, 'raw_records_after': existing_count+count,
                'wire_sha256': sha256(wire_path), 'wire_byte_range': [wire_start, wire.tell()],
                'invalid_records_path': error_path.name, 'invalid_records_sha256': sha256(error_path),
                'firmware_hello': locals().get('info', {}),
                'config': config, 'environment': environment(), **code_identity()})
    if not stopped:
        raise ProtocolError('Capture finished but STOP was not acknowledged; see capture manifest')
    return count


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--list-ports', action='store_true')
    p.add_argument('--port')
    p.add_argument('--baud', type=int, default=115200)
    p.add_argument('--output', default='data/real_raw_v2.csv')
    p.add_argument('--config', default='calibration_config.json')
    p.add_argument('--uart', action='store_true', help='UART bridge: hold DTR/RTS low; default is native USB CDC')
    p.add_argument('--session', required=False, help='Unique capture session ID')
    p.add_argument('--sample', help='Unique signal group ID')
    p.add_argument('--batch', default='B')
    p.add_argument('--sample-type', choices=('AIR','WATER_BRACKET','STANDARD'), default='STANDARD')
    p.add_argument('--cuvette', default='C')
    p.add_argument('--conc', type=float, default=0.0, help='Optional legacy metadata only; unused by signal processing')
    p.add_argument('--reps', type=int, default=30)
    p.add_argument('--interval', type=int, help='Defaults to and must match config cadence')
    p.add_argument('--continuous', action='store_true')
    p.add_argument('--ack-timeout', type=float, default=3)
    p.add_argument('--idle-timeout', type=float, default=15)
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    try:
        import serial
        import serial.tools.list_ports
        if args.list_ports:
            for port in serial.tools.list_ports.comports():
                print(port.device, port.description)
            return 0
        config = load_config(args.config)
        if args.interval is None:
            args.interval = config['group_qc']['cadence_ms']
        if not args.port:
            p.error('Explicit port is required')
        if not args.session or not args.sample:
            p.error('Explicit --session and --sample are required for capture')
        validate_acquisition(args, config)
        # TinyUSB CDC requires DTR/RTS high. UART auto-reset bridges instead need low.
        port = serial.Serial(port=None, baudrate=args.baud, timeout=0.2, write_timeout=1)
        port.dtr = not args.uart
        port.rts = not args.uart
        port.port = args.port
        with port:
            capture(port, args, config)
        return 0
    except ImportError:
        LOG.error('Install pyserial in the active environment')
        return 1
    except (ValueError, OSError, ProtocolError, EOFError) as exc:
        LOG.error('%s', exc)
        return 1
    except KeyboardInterrupt:
        LOG.info('Acquisition interrupted; see manifest for STOP acknowledgement')
        return 130


if __name__ == '__main__':
    raise SystemExit(main())
