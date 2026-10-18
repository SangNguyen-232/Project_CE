#include "protocol.h"
#include <cassert>
#include <iostream>
struct Fake : nir::Hardware {
  bool enabled = true, lit = false, complete = true;
  void off() override { lit = false; }
  bool ready() override { return enabled; }
  bool pga(unsigned) override { return true; }
  bool beginFrame(uint64_t) override { lit = true; return true; }
  int pollFrame(uint64_t, nir::Reading& value) override {
    value.on = {107.5,107.5,107.5}; value.pre = {7.5,7.5,7.5}; value.post = value.pre;
    value.temperature = 25; value.ch0 = 12; value.ch1 = 4; value.lux = .0025;
    return complete ? 1 : 0;
  }
  unsigned minimumInterval() const override { return 300; }
};
int main() {
  Fake hw;
  std::vector<std::string> lines;
  nir::Controller device(hw,"BOOT",[&](const std::string& line) { lines.push_back(line); });
  auto request = [&](const std::string& cmd) { device.request("REQ 1 "+cmd,1000); };
  request("HELLO 2"); assert(lines.back().find("protocol=2") != std::string::npos);
  for (const std::string setting : {"SESSION SESSION","BATCH B","SAMPLE S","SAMPLE_TYPE STANDARD","CUVETTE C","CONC 100","PGA_MV 2048","CONFIG_VERSION 3.1.0-mapping-trial","REPS 1","INTERVAL 500"}) {
    request("SET "+setting); assert(lines.back() == "ACK 1 OK");
  }
  request("SET CONC NaN"); assert(lines.back().find("ERROR") != std::string::npos);
  request("SET INTERVAL 100"); assert(lines.back().find("ERROR") != std::string::npos);
  request("MODE MEAS");
  hw.enabled = false; request("START"); assert(!device.active() && !hw.lit);
  hw.enabled = true; request("START"); assert(lines.back() == WIRE_HEADER);
  device.tick(1000); assert(device.order() == 1 && !hw.lit);
  std::cout << lines.back() << '\n';  // Parsed by Python against the actual wire schema.
  request("START"); device.tick(2000); assert(device.order() == 2 && !hw.lit);
  hw.complete = false; request("START"); device.tick(2000); assert(hw.lit);
  request("STOP"); assert(!hw.lit && !device.active() && lines.back() == "ACK 1 OK");
  device.request(std::string(600,'a'),3000); assert(!hw.lit);
  std::cerr << "Native protocol assertions passed\n";
}
