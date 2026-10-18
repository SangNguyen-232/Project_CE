#include "burst_protocol.h"
#include <cassert>
#include <iostream>
struct FakeBurst : nir::BurstHardware {
  bool lit=false,ready=true,complete=true;unsigned starts=0;
  bool beginBurst(unsigned,bool on,unsigned) override { lit=on;return ready; }
  bool startBurstConversion() override { ++starts;return ready; }
  int pollBurstConversion(double& mv) override { mv=307.5;return complete?1:0; }
  void endBurst() override { lit=false; }
};
int main() {
  FakeBurst hw;std::vector<std::string> lines;
  nir::BurstController engine(hw,"BOOT",[&](const std::string& line){lines.push_back(line);});
  const std::string command="REQ 1 BURST 850 ON 128 2000 2048 SESSION SAMPLE 3.1.0-mapping-trial";
  assert(!engine.request("REQ 1 HELLO 2",0,false));
  assert(engine.request(command,0,true));assert(!engine.active());assert(lines.back().find("NORMAL_CAPTURE_BUSY")!=std::string::npos);
  engine.request("REQ 1 BURST 850 ON 10 2000 2048 SESSION SAMPLE CFG",0,false);
  assert(!engine.active());assert(lines.back().find("ERROR")!=std::string::npos);
  hw.ready=false;engine.request(command,0,false);assert(!engine.active() && !hw.lit);
  hw.ready=true;engine.request(command,0,false);assert(engine.active() && hw.lit);assert(lines.back()==nir::BURST_HEADER);
  engine.tick(3000);assert(hw.starts==0);  // Drain prior 128-SPS conversion before new ADC shots.
  for (uint64_t i=0;i<128;++i)engine.tick(12000+i*2000);
  assert(!engine.active() && !hw.lit);assert(lines.back().find("BURST_COMPLETE")!=std::string::npos);
  std::cout<<lines[lines.size()-2]<<'\n';
  engine.request(command,300000,false);assert(hw.lit);
  engine.request("REQ 2 STOP",300001,false);assert(!engine.active() && !hw.lit && lines.back()=="ACK 2 OK");
  engine.request(command,400000,false);hw.complete=false;
  engine.tick(412000);engine.tick(414001);assert(!engine.active() && !hw.lit);
  assert(lines.back().find("BURST_FAULT")!=std::string::npos);
  engine.request(command,500000,false);engine.tick(512500);assert(!engine.active() && !hw.lit);
  engine.request(command,600000,false);engine.request(std::string(600,'a'),600001,false);assert(!engine.active() && !hw.lit);
  std::cerr<<"Native burst assertions passed\n";
}
