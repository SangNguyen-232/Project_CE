#pragma once
#include "protocol.h"

namespace nir {
static constexpr const char* BURST_HEADER = "session_id,boot_id,sample_id,channel,phase,dev_ts_us,value_mv,pga_mv,config_version";
struct BurstHardware {
  virtual ~BurstHardware() = default;
  virtual bool beginBurst(unsigned channel, bool ledOn, unsigned pga) = 0;
  virtual bool startBurstConversion() = 0;
  virtual int pollBurstConversion(double& mv) = 0;
  virtual void endBurst() = 0;
};
class BurstController {
 public:
  BurstController(BurstHardware& hw, std::string boot, std::function<void(const std::string&)> emit)
      : hw_(hw), boot_(std::move(boot)), emit_(std::move(emit)) {}
  bool active() const { return active_; }
  void stop() { active_ = false; pending_ = false; hw_.endBurst(); }
  // Return false for commands belonging to the normal protocol-2 controller.
  bool request(const std::string& line, uint64_t nowUs, bool normalActive) {
    std::istringstream input(line); std::vector<std::string> w;
    for (std::string word; input >> word;) w.push_back(word);
    uint64_t requestId;
    if (line.size()>512 || w.size()<3 || w[0]!="REQ" || !integer(w[1],requestId)) {
      if (!active_) return false;
      stop(); emit_("# BURST_FAULT malformed request; LEDs off"); return true;
    }
    auto ack=[&](bool ok,const std::string& detail="") {
      emit_("ACK "+w[1]+(ok?" OK":" ERROR")+(detail.empty()?"":" "+detail));
    };
    if (active_ && w[2]=="STOP" && w.size()==3) { stop(); ack(true); return true; }
    if (active_) { ack(false,"BURST_BUSY_STOP_FIRST"); return true; }
    if (w[2]!="BURST") return false;
    if (normalActive) { ack(false,"NORMAL_CAPTURE_BUSY"); return true; }
    uint64_t count,period,pga;
    if (w.size()!=11 || (w[3]!="850" && w[3]!="940" && w[3]!="1050") ||
        (w[4]!="DARK_PRE" && w[4]!="ON" && w[4]!="DARK_POST") ||
        !integer(w[5],count) || count<128 || count>2000 ||
        !integer(w[6],period) || period<2000 || period>3000 ||
        !integer(w[7],pga) || (pga!=2048 && pga!=4096) ||
        !token(w[8]) || !token(w[9]) || !token(w[10])) {
      ack(false,"BAD_BURST_SETTINGS"); return true;
    }
    const unsigned channel=w[3]=="850"?0:w[3]=="940"?1:2;
    if (!hw_.beginBurst(channel,w[4]=="ON",static_cast<unsigned>(pga))) {
      stop(); ack(false,"BURST_HARDWARE_NOT_READY"); return true;
    }
    session_=w[8];sample_=w[9];config_=w[10];channel_=w[3];phase_=w[4];pga_=pga;
    count_=count;period_=period;done_=0;next_=nowUs+12000;active_=true;pending_=false;
    ack(true,"burst_protocol=1 adc_rate_sps=860");emit_(BURST_HEADER);return true;
  }
  void tick(uint64_t nowUs) {
    if (!active_) return;
    if (!pending_) {
      if (nowUs<next_) return;
      if (nowUs-next_>period_/5 || !hw_.startBurstConversion()) { fault();return; }
      pending_=true;started_=nowUs;
    }
    double mv=0;const int state=hw_.pollBurstConversion(mv);
    if (state<0 || (state==0 && nowUs-started_>=period_)) { fault();return; }
    if (!state) return;
    if (!std::isfinite(mv) || nowUs<=lastTime_) { fault();return; }
    std::ostringstream row;row<<std::setprecision(12)<<session_<<','<<boot_<<','<<sample_<<','<<channel_<<','<<phase_<<','
        <<nowUs<<','<<mv<<','<<pga_<<','<<config_;
    emit_(row.str());lastTime_=nowUs;pending_=false;++done_;next_=started_+period_;
    if (done_>=count_) { stop();emit_("# BURST_COMPLETE samples="+std::to_string(done_)); }
  }
 private:
  void fault() { stop();emit_("# BURST_FAULT timing/ADC; LEDs off"); }
  BurstHardware& hw_;std::string boot_,session_,sample_,config_,channel_,phase_;
  std::function<void(const std::string&)> emit_;
  bool active_=false,pending_=false;
  uint64_t count_=0,period_=2000,done_=0,next_=0,started_=0,lastTime_=0,pga_=2048;
};
}  // namespace nir
