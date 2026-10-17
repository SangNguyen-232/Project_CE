"""Explicit migration: metadata per CSV source line; no inference from concentration."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nir_pipeline.schema import read_csv,V2_COLUMNS,V2_EXTRA,V1_COLUMNS,RecordValidator
from nir_pipeline.provenance import write_csv,write_json,sha256


def migrate(input_path,mapping_path,output_path):
    out=Path(output_path)
    if out.exists(): raise FileExistsError(out)
    rows,invalid=read_csv(input_path,1)
    if invalid: raise ValueError('Fix/quarantine v1 invalid rows explicitly before migration')
    mapping=json.loads(Path(mapping_path).read_text())
    if set(mapping)!=set(str(r['source_line']) for r in rows):
        raise ValueError('Mapping requires exactly one entry per v1 CSV source line')
    validator=RecordValidator();converted=[]
    for row in rows:
        meta=mapping[str(row['source_line'])]
        if set(meta)!=set(V2_EXTRA): raise ValueError('All ten v2 fields must be explicitly sourced')
        values=[str(row[k]) for k in V1_COLUMNS]+[str(meta[k]) for k in V2_EXTRA]
        converted.append(validator.validate(values))
    out.parent.mkdir(parents=True,exist_ok=True);write_csv(out,converted,V2_COLUMNS)
    write_json(out.with_suffix('.migration.json'),{'status':'MIGRATED_METADATA_NOT_INFERRED',
        'source_sha256':sha256(input_path),'mapping_sha256':sha256(mapping_path),'output_sha256':sha256(out)})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True);p.add_argument('--mapping',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();migrate(a.input,a.mapping,a.output)
