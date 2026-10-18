"""Stable output headers, including all-rejected and empty input runs."""
from .schema import V2_COLUMNS, CHANNELS

FRAME = V2_COLUMNS + ['source_line','acquisition_warning_flags','group_id'] + [
    f'{prefix}{ch}_mv' for ch in CHANNELS for prefix in ('D','I')] + [
    f'I{ch}_{kind}_mv' for ch in CHANNELS for kind in ('temperature_corrected','input','filtered')] + [
    'temperature_correction_status',
    'channel_flags','frame_reject_reasons','frame_warning_flags','frame_context_status',
    'qc_registry_version','frame_decision','filter_status','group_qc_flags','group_decision','accepted_for_analysis']
GROUP = ['group_id','session_id','boot_id','sample_id','n_raw','n_valid','n_filtered',
         'reject_fraction','detection_coverage','filter_method','parameter_status','temperature_slope_c_per_s',
         'optical_reference_id','mains_status'] + [
    f'I{ch}_{name}' for ch in CHANNELS for name in ('mean_mv','sd_mv','cv_percent','filtered_mean_mv','trend_fraction','baseline_deviation_fraction')] + [
    'group_qc_flags','group_decision']
COLUMNS = {'processed_signal.csv':FRAME, 'clean_dataset.csv':FRAME, 'rejected_log.csv':FRAME,
           'sample_summary.csv':GROUP,
           'invalid_records.csv':['source_line','reason','raw_record','invalid_source','capture_manifest',
                                  'session_id_hint','boot_id_hint','sample_id_hint','host_received_at_utc']}


def table_columns(name, rows):
    return list(dict.fromkeys(COLUMNS[name] + [key for row in rows for key in row]))
