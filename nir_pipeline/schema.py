"""Versioned CSV contract. Validation never repairs or reorders observations."""
import csv
import math
import re
from datetime import datetime
from pathlib import Path

CHANNELS = ("850", "940", "1050")
V1_COLUMNS = [
    "session_id", "batch_id", "sample_id", "concentration", "repetition_id", "timestamp",
    "S850_on", "S940_on", "S1050_on", "S850_dark_pre", "S940_dark_pre", "S1050_dark_pre",
    "S850_dark_post", "S940_dark_post", "S1050_dark_post", "tmp117_temp_c", "tmp117_status",
    "tmp117_age_ms", "tsl2591_ch0_raw", "tsl2591_ch1_raw", "tsl2591_lux", "tsl2591_gain",
    "tsl2591_integration_ms", "tsl2591_status",
]
V2_EXTRA = ["schema_version", "config_version", "fw_version", "sample_type", "cuvette_id",
            "run_order", "pga_mv", "dev_ts_ms", "boot_id", "host_received_at_utc"]
V2_COLUMNS = V1_COLUMNS + V2_EXTRA
WIRE_COLUMNS = V2_COLUMNS[:-1]  # Host adds receipt time, never overwrites device time.
SAMPLE_TYPES = {"AIR", "WATER_BRACKET", "STANDARD"}
IDENTIFIER_FIELDS = {"session_id", "batch_id", "sample_id", "cuvette_id", "boot_id"}


def validate_identifier(value):
    """Identifiers are also protocol tokens and components of exported group IDs."""
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,96}", value):
        raise SchemaError("INVALID_RECORD: IDs require 1–96 ASCII letters/digits/_.- (no colon)")
    return value
INTEGER_FIELDS = {"repetition_id", "tmp117_age_ms", "tsl2591_ch0_raw", "tsl2591_ch1_raw",
                  "tsl2591_integration_ms", "run_order", "pga_mv", "dev_ts_ms"}
FLOAT_FIELDS = {"concentration", "tmp117_temp_c", "tsl2591_lux"} | {
    f"S{c}_{p}" for c in CHANNELS for p in ("on", "dark_pre", "dark_post")}


class SchemaError(ValueError):
    pass


def parse_record(values, version=2):
    columns = V2_COLUMNS if version == 2 else V1_COLUMNS if version == 1 else None
    if columns is None or len(values) != len(columns):
        raise SchemaError(f"INVALID_RECORD: expected exact schema v{version} ({len(columns or [])} fields)")
    record = dict(zip(columns, values))
    for name, value in record.items():
        if not isinstance(value, str) or not value.strip() or value != value.strip():
            raise SchemaError(f"INVALID_RECORD: empty/whitespace field {name}")
        try:
            if name in INTEGER_FIELDS:
                if not value.isascii() or not value.isdigit():
                    raise ValueError("nonnegative integer required")
                record[name] = int(value)
                if record[name] > 2**63 - 1:
                    raise ValueError("outside int64")
            elif name in FLOAT_FIELDS:
                record[name] = float(value)
                if not math.isfinite(record[name]):
                    raise ValueError("finite number required")
        except ValueError as exc:
            raise SchemaError(f"INVALID_RECORD: {name}: {exc}") from exc
    # Negative signed optical readings are retained: physical GATE decides validity.
    # Invalid sensor sentinels are retained only when accompanied by a fault status.
    if record["concentration"] < 0 or record["repetition_id"] < 1:
        raise SchemaError("INVALID_RECORD: concentration/repetition range")
    if record["tsl2591_integration_ms"] not in {100, 200, 300, 400, 500, 600}:
        raise SchemaError("INVALID_RECORD: TSL integration time")
    try:
        datetime.fromisoformat(record["timestamp"].replace("Z", "+00:00"))
    except ValueError as exc:
        raise SchemaError("INVALID_RECORD: timestamp") from exc
    if version == 2:
        for name in IDENTIFIER_FIELDS:
            validate_identifier(record[name])
        if record["schema_version"] != "2" or record["sample_type"] not in SAMPLE_TYPES:
            raise SchemaError("INVALID_RECORD: version/sample_type")
        if record["pga_mv"] not in {2048, 4096}:
            raise SchemaError("INVALID_RECORD: pga_mv must be one-sided 2048 or 4096 mV")
        try:
            received = datetime.fromisoformat(record["host_received_at_utc"].replace("Z", "+00:00"))
            if received.utcoffset() is None or received.utcoffset().total_seconds() != 0:
                raise ValueError("UTC offset required")
        except ValueError as exc:
            raise SchemaError("INVALID_RECORD: host_received_at_utc requires UTC offset") from exc
    return record


class RecordValidator:
    """Checks acquisition order across calls; a boot ID must not be reused after reset."""
    def __init__(self):
        self.last = {}
        self.seen = set()
        self.sample_meta = {}
        self.closed_boots = set()
        self.active_boot = {}

    def validate(self, values):
        r = parse_record(values, 2)
        key = r["session_id"], r["boot_id"]
        order_key = key + (r["run_order"],)
        if order_key in self.seen:
            raise SchemaError("DUPLICATE_ORDER")
        if key in self.closed_boots:
            raise SchemaError("CLOCK_INVALID: boot ID reused after another boot")
        if key in self.last:
            last_order, last_time = self.last[key]
            if r["run_order"] <= last_order or r["dev_ts_ms"] <= last_time:
                raise SchemaError("CLOCK_INVALID: non-increasing order/device clock")
            r["acquisition_warning_flags"]=["ORDER_GAP"] if r["run_order"]>last_order+1 else []
        meta = tuple(r[k] for k in ("session_id", "boot_id", "batch_id", "sample_type", "cuvette_id",
                                    "pga_mv", "fw_version", "config_version", "tsl2591_gain",
                                    "tsl2591_integration_ms", "concentration"))
        if r["sample_id"] in self.sample_meta and self.sample_meta[r["sample_id"]] != meta:
            raise SchemaError("INVALID_RECORD: sample_id reused across acquisition metadata")
        previous_boot = self.active_boot.get(r["session_id"])
        if previous_boot is not None and previous_boot != r["boot_id"]:
            self.closed_boots.add((r["session_id"], previous_boot))
        self.active_boot[r["session_id"]] = r["boot_id"]
        self.last[key] = r["run_order"], r["dev_ts_ms"]
        self.seen.add(order_key)
        self.sample_meta[r["sample_id"]] = meta
        return r


def read_csv(path, version=2):
    """Return valid records plus quarantined physical CSV lines; input stays unchanged."""
    expected = V2_COLUMNS if version == 2 else V1_COLUMNS
    records, invalid = [], []
    validator = RecordValidator()
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        # Contract forbids embedded newlines: one physical line is one frame.
        header_line = stream.readline()
        try:
            header = next(csv.reader([header_line], strict=True))
        except (csv.Error, StopIteration) as exc:
            raise SchemaError("Missing/invalid header") from exc
        if header != expected:
            raise SchemaError(f"Header must exactly match schema v{version}; no implicit migration")
        for number, raw in enumerate(stream, 2):
            values = None
            try:
                values = next(csv.reader([raw], strict=True))
                record = validator.validate(values) if version == 2 else parse_record(values, 1)
                record["source_line"] = number
                records.append(record)
            except (SchemaError, csv.Error, StopIteration) as exc:
                item={"source_line": number, "reason": str(exc), "raw_record": raw.rstrip("\r\n")}
                if values is not None and len(values)==len(V2_COLUMNS) and version==2:
                    hints=dict(zip(V2_COLUMNS,values))
                    item.update({f"{k}_hint":hints[k] for k in ("session_id","boot_id","sample_id")})
                invalid.append(item)
    return records, invalid
