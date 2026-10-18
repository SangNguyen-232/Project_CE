#pragma once
// Exact protocol-2 wire order; checked against schemas/columns.json by tests.
static constexpr const char* WIRE_HEADER = "session_id,batch_id,sample_id,concentration,repetition_id,timestamp,S850_on,S940_on,S1050_on,S850_dark_pre,S940_dark_pre,S1050_dark_pre,S850_dark_post,S940_dark_post,S1050_dark_post,tmp117_temp_c,tmp117_status,tmp117_age_ms,tsl2591_ch0_raw,tsl2591_ch1_raw,tsl2591_lux,tsl2591_gain,tsl2591_integration_ms,tsl2591_status,schema_version,config_version,fw_version,sample_type,cuvette_id,run_order,pga_mv,dev_ts_ms,boot_id";
