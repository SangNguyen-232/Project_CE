#include <Arduino.h>
#include <Wire.h>
#include <esp_system.h>
#include <esp_timer.h>
#include "board_config.h"
#include "protocol.h"
#include "burst_protocol.h"

namespace {
uint64_t nowMs() { return static_cast<uint64_t>(esp_timer_get_time())/1000; }
const int leds[] = {NIR_LED_850_PIN, NIR_LED_940_PIN, NIR_LED_1050_PIN};
bool write16(uint8_t addr, uint8_t reg, uint16_t value) {
  Wire.beginTransmission(addr); Wire.write(reg); Wire.write(value >> 8); Wire.write(value & 255);
  return Wire.endTransmission() == 0;
}
bool write8(uint8_t addr, uint8_t reg, uint8_t value) {
  Wire.beginTransmission(addr); Wire.write(reg); Wire.write(value); return Wire.endTransmission() == 0;
}
bool readBytes(uint8_t addr, uint8_t reg, uint8_t* data, unsigned n) {
  Wire.beginTransmission(addr); Wire.write(reg);
  if (Wire.endTransmission(false) || Wire.requestFrom(addr, static_cast<uint8_t>(n)) != n) return false;
  for (unsigned i = 0; i < n; ++i) data[i] = Wire.read();
  return true;
}
bool read16(uint8_t addr, uint8_t reg, uint16_t& value) {
  uint8_t b[2]; if (!readBytes(addr, reg, b, 2)) return false; value = (b[0] << 8) | b[1]; return true;
}
class Sensors : public nir::Hardware, public nir::BurstHardware {
 public:
  void begin() {
    for (int pin : leds) { digitalWrite(pin, LOW); pinMode(pin, OUTPUT); }
    off(); Wire.begin(NIR_SDA_PIN, NIR_SCL_PIN); Wire.setTimeOut(20); Wire.setClock(100000);
    // Continuous TMP117: no averaging, 125 ms cycle; no EEPROM writes.
    initialized_ = write16(TMP_ADDRESS, 1, 0x0080) && write8(TSL_ADDRESS, 0xA1, 0x10) && pga(2048);
  }
  void off() override { for (int pin : leds) digitalWrite(pin, LOW); step_ = -1; }
  unsigned minimumInterval() const override { return 300; }
  bool pga(unsigned value) override {
    pga_ = value;
    // AIN0 single-ended, single shot, 128 SPS, comparator disabled.
    adsConfig_ = 0xC183 | (value == 2048 ? 0x0400 : 0x0200);
    return write16(ADS_ADDRESS, 1, adsConfig_);
  }
  bool ready() override {
    uint16_t tmpId, adcCfg; uint8_t tslId;
    return initialized_ && read16(TMP_ADDRESS, 0x0F, tmpId) && (tmpId & 0x0FFF) == 0x0117 &&
           readBytes(TSL_ADDRESS, 0xB2, &tslId, 1) && tslId == 0x50 &&
           read16(ADS_ADDRESS, 1, adcCfg) && (adcCfg & 0x7FFF) == (adsConfig_ & 0x7FFF);
  }
  bool beginFrame(uint64_t now) override {
    off(); data_ = nir::Reading{}; frameStart_ = now; step_ = 0; converting_ = false;
    // Measure ambient with all NIR LEDs off. Fresh ALS integration for every frame.
    return write8(TSL_ADDRESS, 0xA0, 0x01) && write8(TSL_ADDRESS, 0xA0, 0x03);
  }
  bool beginBurst(unsigned channel, bool ledOn, unsigned gain) override {
    off();
    if (channel>2 || !ready()) return false;
    savedPga_=pga_;burstConfigured_=true;
    pga_=gain;
    // Single-shot 860 SPS; host requests one timestamped observation every 2 ms.
    burstConfig_=(0xC183 | (gain==2048?0x0400:0x0200)) | 0x00E0;
    Wire.setClock(400000);
    // OS=0 prepares the new PGA/rate without starting a slow 128-SPS shot.
    // The controller waits 12 ms so a previous normal conversion can drain.
    if (!write16(ADS_ADDRESS,1,burstConfig_ & ~0x8000)) return false;
    if (ledOn) digitalWrite(leds[channel],HIGH);
    return true;
  }
  bool startBurstConversion() override { return write16(ADS_ADDRESS,1,burstConfig_); }
  int pollBurstConversion(double& mv) override {
    uint16_t config,raw;
    if (!read16(ADS_ADDRESS,1,config)) return -1;
    if ((config & 0x7FFF)!=(burstConfig_ & 0x7FFF)) return -1;
    if (!(config & 0x8000)) return 0;
    if (!read16(ADS_ADDRESS,0,raw)) return -1;
    mv=static_cast<int16_t>(raw)*static_cast<double>(pga_)/32768.0;
    return 1;
  }
  void endBurst() override {
    off();
    if (burstConfigured_) {
      // Stop driving LEDs even when restoring ADC config fails.
      Wire.setClock(100000);pga(savedPga_);burstConfigured_=false;
    }
  }
  int pollFrame(uint64_t now, nir::Reading& result) override {
    if (step_ < 0) return -1;
    if (step_ == 0) {
      if (now-frameStart_ < 120) return 0;
      uint8_t status, channels[4]; uint16_t tempCfg, tempRaw;
      if (!readBytes(TSL_ADDRESS, 0xB3, &status, 1) || !(status & 1) ||
          !readBytes(TSL_ADDRESS, 0xB4, channels, 4) || !write8(TSL_ADDRESS, 0xA0, 0x01)) return fail();
      data_.ch0 = channels[0] | (channels[1] << 8); data_.ch1 = channels[2] | (channels[3] << 8);
      // AMS two-channel photopic approximation, diagnostic only; raw counts are retained.
      const double cpl = 100.0*25.0/408.0;
      data_.lux = std::max(0.0, std::max((data_.ch0-1.64*data_.ch1)/cpl,
                                       (0.59*data_.ch0-0.86*data_.ch1)/cpl));
      if (data_.ch0 >= 36863 || data_.ch1 >= 36863) data_.lightStatus = "SATURATED";
      if (!read16(TMP_ADDRESS, 1, tempCfg) || !(tempCfg & 0x2000) || !read16(TMP_ADDRESS, 0, tempRaw)) return fail();
      data_.temperature = static_cast<int16_t>(tempRaw)*0.0078125;
      // Freshness upper bound: conversion period, rather than falsely reporting age 0.
      data_.tempAge = 125;
      tempReadTime_ = now;
      step_ = 1; deadline_ = now+SETTLE_MS;
      return 0;
    }
    const int acquisitionOrder[] = {1, 0, 2};  // 940 -> 850 -> 1050, retain wire column order.
    const int phase = (step_-1)%3, channel = acquisitionOrder[(step_-1)/3];
    if (!converting_) {
      if (now < deadline_) return 0;
      if (!write16(ADS_ADDRESS, 1, adsConfig_)) return fail();
      converting_ = true; conversionStart_ = now; return 0;
    }
    uint16_t cfg, raw;
    if (!read16(ADS_ADDRESS, 1, cfg)) return fail();
    if (!(cfg & 0x8000)) { if (now-conversionStart_ > 30) return fail(); return 0; }
    if (!read16(ADS_ADDRESS, 0, raw)) return fail();
    const double mv = static_cast<int16_t>(raw)*static_cast<double>(pga_)/32768.0;
    if (phase == 0) data_.pre[channel] = mv;
    else if (phase == 1) data_.on[channel] = mv;
    else data_.post[channel] = mv;
    converting_ = false;
    // pre -> ON -> post. All other LEDs stay off, including while ADC settles.
    for (int pin : leds) digitalWrite(pin, LOW);
    if (phase == 0) digitalWrite(leds[channel], HIGH);
    if (step_ == 9) {
      result = data_; result.tempAge += static_cast<uint32_t>(now-tempReadTime_);
      off(); return 1;
    }
    ++step_; deadline_ = now+SETTLE_MS;
    return 0;
  }
 private:
  int fail() { off(); return -1; }
  bool initialized_ = false, converting_ = false;
  int step_ = -1;
  unsigned pga_ = 2048;
  uint16_t adsConfig_ = 0xC583;
  uint64_t frameStart_ = 0, deadline_ = 0, conversionStart_ = 0, tempReadTime_ = 0;
  nir::Reading data_;
  uint16_t burstConfig_=0;unsigned savedPga_=2048;bool burstConfigured_=false;
};
Sensors sensors;
nir::Controller* controller = nullptr;
nir::BurstController* burstController = nullptr;
std::string requestLine;
bool discard = false;
}
void setup() {
  sensors.begin();
  Serial.enableReboot(false);  // Native CDC reconnect must not reset the acquisition boot.
  Serial.begin(115200);
  // Stable across START/STOP and Serial reconnect; new random ID only on a real boot.
  char boot[32]; snprintf(boot, sizeof boot, "B%08lx%08lx", static_cast<unsigned long>(esp_random()), static_cast<unsigned long>(esp_random()));
  static nir::Controller instance(sensors, boot, [](const std::string& line) { Serial.println(line.c_str()); });
  controller = &instance;
  static nir::BurstController burstInstance(sensors,boot,[](const std::string& line) { Serial.println(line.c_str()); });
  burstController = &burstInstance;
  requestLine.reserve(512);
}
void loop() {
  // USB disconnect: immediately release all LED drivers. No USB host control resets.
  if (!Serial) { controller->stop();burstController->stop(); }
  while (Serial.available()) {
    const char ch = static_cast<char>(Serial.read());
    if (ch == '\n') {
      if (!discard) {
        if (!burstController->request(requestLine,static_cast<uint64_t>(esp_timer_get_time()),controller->active()))
          controller->request(requestLine,nowMs());
      }
      else Serial.println("# REQUEST_TOO_LONG LEDs off");
      requestLine.clear(); discard = false;
    } else if (ch != '\r') {
      if (requestLine.size() < 512 && !discard) requestLine.push_back(ch);
      else { discard = true; controller->stop();burstController->stop(); }
    }
  }
  controller->tick(nowMs());
  burstController->tick(static_cast<uint64_t>(esp_timer_get_time()));
  if (burstController->active()) delayMicroseconds(50); else delay(1);
}
