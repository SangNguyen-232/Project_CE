#pragma once
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <functional>
#include <iomanip>
#include <limits>
#include <map>
#include <sstream>
#include <string>
#include <vector>
#include "columns.h"

namespace nir {
struct Reading {
  std::array<double, 3> on{}, pre{}, post{};  // 850, 940, 1050 wire order
  double temperature = 0, lux = 0;
  uint32_t tempAge = 0, ch0 = 0, ch1 = 0;
  std::string tempStatus = "OK", lightStatus = "OK";
};
struct Hardware {
  virtual ~Hardware() = default;
  virtual void off() = 0;
  virtual bool ready() = 0;
  virtual bool pga(unsigned value) = 0;
  virtual bool beginFrame(uint64_t now) = 0;
  // 0 = pending, 1 = complete, -1 = hardware failure (LEDs must be off).
  virtual int pollFrame(uint64_t now, Reading& reading) = 0;
  virtual unsigned minimumInterval() const = 0;
};
inline bool token(const std::string& s) {
  if (s.empty() || s.size() > 96) return false;
  for (const char c : s)
    if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
          (c >= '0' && c <= '9') || c == '_' || c == '.' || c == '-')) return false;
  return true;
}
inline bool integer(const std::string& text, uint64_t& result) {
  if (text.empty() || text.size() > 19) return false;
  result = 0;
  for (char c : text) {
    if (c < '0' || c > '9' || result > (uint64_t(INT64_MAX) - (c-'0'))/10) return false;
    result = result*10+(c-'0');
  }
  return true;
}
class Controller {
 public:
  Controller(Hardware& hw, std::string boot, std::function<void(const std::string&)> emit)
      : hw_(hw), boot_(std::move(boot)), emit_(std::move(emit)) { hw_.off(); }
  void stop() { active_ = false; pending_ = false; hw_.off(); }
  bool active() const { return active_; }
  uint64_t order() const { return order_; }
  void request(const std::string& line, uint64_t now) {
    std::istringstream input(line);
    std::vector<std::string> words;
    for (std::string word; input >> word;) words.push_back(word);
    uint64_t id;
    if (line.size() > 512 || words.size() < 3 || words[0] != "REQ" || !integer(words[1], id)) {
      stop(); emit_("# PROTOCOL_ERROR malformed request; LEDs off"); return;
    }
    auto ack = [&](bool ok, const std::string& detail = "") {
      emit_("ACK " + words[1] + (ok ? " OK" : " ERROR") + (detail.empty() ? "" : " "+detail));
    };
    const auto& cmd = words[2];
    if (cmd == "STOP" && words.size() == 3) { stop(); ack(true); return; }
    if (cmd == "HELLO" && words.size() == 4 && words[3] == "2") {
      if (active_) { ack(false, "BUSY"); return; }
      ack(true, "protocol=2 fw_version=nir-stage1-3.1.0 adc_rate_sps=128 tsl_gain=25X_MED tsl_integration_ms=100 clock=boot-relative-iso burst_protocol=1 burst_adc_rate_sps=860"); return;
    }
    if (active_) { ack(false, "BUSY_STOP_FIRST"); return; }
    if (cmd == "MODE" && words.size() == 4 && words[3] == "MEAS") { mode_ = true; ack(true); return; }
    if (cmd == "SET" && words.size() == 5) {
      const auto& key = words[3]; const auto& value = words[4];
      if (key == "CONC") {
        char* end = nullptr;
        const double c = std::strtod(value.c_str(), &end);
        if (end == value.c_str() || *end || !std::isfinite(c) || c < 0) { ack(false, "BAD_CONCENTRATION"); return; }
      } else if (key == "REPS" || key == "INTERVAL" || key == "PGA_MV") {
        uint64_t n;
        if (!integer(value, n) || n > 1000000 || (key == "INTERVAL" && n < hw_.minimumInterval()) ||
            (key == "PGA_MV" && (n != 2048 && n != 4096))) { ack(false, "BAD_ACQUISITION_VALUE"); return; }
        if (key == "PGA_MV" && !hw_.pga(static_cast<unsigned>(n))) { ack(false, "ADC_CONFIG_FAILED"); return; }
      } else if (key == "SAMPLE_TYPE") {
        if (value != "AIR" && value != "WATER_BRACKET" && value != "STANDARD") { ack(false, "BAD_SAMPLE_TYPE"); return; }
      } else if (key != "SESSION" && key != "BATCH" && key != "SAMPLE" && key != "CUVETTE" && key != "CONFIG_VERSION") {
        ack(false, "UNKNOWN_SETTING"); return;
      } else if (!token(value)) { ack(false, "BAD_IDENTIFIER"); return; }
      settings_[key] = value; ack(true); return;
    }
    if (cmd == "START" && words.size() == 3) {
      for (const auto* key : {"SESSION","BATCH","SAMPLE","SAMPLE_TYPE","CUVETTE","CONC","PGA_MV","CONFIG_VERSION","REPS","INTERVAL"})
        if (!settings_.count(key)) { ack(false, "MISSING_SETTING"); return; }
      if (!mode_ || !hw_.ready()) { stop(); ack(false, "SENSORS_OR_MODE_NOT_READY"); return; }
      uint64_t reps, interval;
      integer(settings_["REPS"], reps); integer(settings_["INTERVAL"], interval);
      reps_ = reps; interval_ = interval; repetition_ = 0; next_ = now;
      active_ = true; pending_ = false;
      ack(true); emit_(WIRE_HEADER); return;
    }
    ack(false, "UNKNOWN_COMMAND");
  }
  void tick(uint64_t now) {
    if (!active_) return;
    if (!pending_) {
      if (now < next_) return;
      if (order_ == uint64_t(INT64_MAX) || !hw_.beginFrame(now)) { fault(); return; }
      frameTime_ = now; pending_ = true;
    }
    Reading reading;
    const int status = hw_.pollFrame(now, reading);
    if (status < 0 || (status == 0 && now-frameTime_ >= interval_)) { fault(); return; }
    if (!status) return;
    hw_.off(); pending_ = false;
    ++order_; ++repetition_;
    emit_(frame(reading));
    if (reps_ && repetition_ >= reps_) { stop(); return; }
    next_ = frameTime_+interval_;  // Never reset boot clock/order on START/STOP.
  }
 private:
  void fault() { stop(); emit_("# ACQUISITION_FAULT sensors/timing; LEDs off"); }
  std::string frame(const Reading& r) {
    std::ostringstream out;
    out << std::setprecision(12);
    out << settings_["SESSION"] << ',' << settings_["BATCH"] << ',' << settings_["SAMPLE"] << ','
        << settings_["CONC"] << ',' << repetition_ << ',';
    // No RTC is claimed. This valid ISO placeholder encodes elapsed boot time.
    const uint64_t secs = frameTime_/1000;
    out << "1970-01-" << std::setfill('0') << std::setw(2) << 1+(secs/86400)%28 << 'T'
        << std::setw(2) << (secs/3600)%24 << ':' << std::setw(2) << (secs/60)%60 << ':' << std::setw(2) << secs%60 << ',';
    for (double v : r.on) out << v << ',';
    for (double v : r.pre) out << v << ',';
    for (double v : r.post) out << v << ',';
    out << r.temperature << ',' << r.tempStatus << ',' << r.tempAge << ',' << r.ch0 << ',' << r.ch1 << ','
        << r.lux << ",25X_MED,100," << r.lightStatus << ",2," << settings_["CONFIG_VERSION"]
        << ",nir-stage1-3.1.0," << settings_["SAMPLE_TYPE"] << ',' << settings_["CUVETTE"] << ','
        << order_ << ',' << settings_["PGA_MV"] << ',' << frameTime_ << ',' << boot_;
    return out.str();
  }
  Hardware& hw_;
  std::string boot_;
  std::function<void(const std::string&)> emit_;
  std::map<std::string, std::string> settings_;
  bool active_ = false, pending_ = false, mode_ = false;
  uint64_t order_ = 0, repetition_ = 0, reps_ = 0, interval_ = 500, next_ = 0, frameTime_ = 0;
};
}  // namespace nir
