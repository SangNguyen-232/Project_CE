"""Verify capture sidecars against immutable prefixes of the analyzed raw file."""
import csv
import hashlib
import json
from pathlib import Path

from .provenance import sha256


def capture_evidence(raw_path):
    raw_path = Path(raw_path)
    manifests = sorted(raw_path.parent.glob(raw_path.name+'.*.manifest.json'))
    if not manifests:
        return [], []
    lines = raw_path.read_bytes().splitlines(keepends=True)
    invalid, evidence = [], []
    for path in manifests:
        manifest = json.loads(path.read_text(encoding='utf-8'))
        if manifest.get('capture_format_version') != 2:
            raise ValueError(f'Capture provenance lacks verifiable prefix metadata: {path.name}')
        before, after = manifest['raw_records_before'], manifest['raw_records_after']
        if not (type(before) is int and type(after) is int and 0 <= before <= after <= len(lines)-1):
            raise ValueError('Capture raw-record range is invalid')
        digest = hashlib.sha256(b''.join(lines[:after+1])).hexdigest()
        if digest != manifest['raw_sha256']:
            raise ValueError('Capture prefix hash mismatch; raw/manifest provenance was changed')
        sidecar = raw_path.parent/manifest['invalid_records_path']
        if sidecar.parent.resolve() != raw_path.parent.resolve() or sha256(sidecar) != manifest['invalid_records_sha256']:
            raise ValueError('Capture invalid-record sidecar hash/path mismatch')
        with sidecar.open(encoding='utf-8', newline='') as stream:
            bad = list(csv.DictReader(stream))
        if len(bad) != manifest['invalid_records']:
            raise ValueError('Capture invalid-record count mismatch')
        expected = manifest['expected_metadata']
        for row in bad:
            row['source_line'] = int(row['source_line'])
            row['capture_manifest'] = path.name
            row['invalid_source'] = 'LOGGER_QUARANTINE'
            for key in ('session_id', 'sample_id'):
                row[key+'_hint'] = expected[key]
            row['boot_id_hint'] = manifest['boot_id'] or row.get('boot_id_hint', '')
            invalid.append(row)
        if manifest['status'] != 'COMPLETE' or not manifest['stop_acknowledged']:
            invalid.append({'source_line': before+2, 'reason': 'CAPTURE_INCOMPLETE_OR_STOP_UNVERIFIED',
                            'raw_record': '', 'invalid_source': 'CAPTURE_STATUS',
                            'session_id_hint': expected['session_id'], 'sample_id_hint': expected['sample_id'],
                            'boot_id_hint': manifest['boot_id'] or '', 'capture_manifest': path.name})
        evidence.append({'manifest': path.name, 'sha256': sha256(path),
                         'invalid_records_sha256': sha256(sidecar), 'status': manifest['status'],
                         'stop_acknowledged': manifest['stop_acknowledged'], 'invalid_records': len(bad)})
    return invalid, evidence
