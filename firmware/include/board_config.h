#pragma once
// Proposal assignments, UNVERIFIED until T2/T3. Override only after checking the
// actual Yolo UNO schematic/pinout; DevKitC is a compile target, not a board claim.
#ifndef NIR_SDA_PIN
#define NIR_SDA_PIN 11
#endif
#ifndef NIR_SCL_PIN
#define NIR_SCL_PIN 12
#endif
#ifndef NIR_LED_850_PIN
#define NIR_LED_850_PIN 47
#endif
#ifndef NIR_LED_940_PIN
#define NIR_LED_940_PIN 21
#endif
#ifndef NIR_LED_1050_PIN
#define NIR_LED_1050_PIN 48
#endif
// Proposed settings: one ADC conversion/phase, 3 ms settling, 128 SPS.
// Baseline characterization experiment (E0) must measure noise/timing; averaging/50 Hz rejection is not claimed.
constexpr unsigned SETTLE_MS = 3;
constexpr unsigned ADS_ADDRESS = 0x48;
constexpr unsigned TMP_ADDRESS = 0x49;
constexpr unsigned TSL_ADDRESS = 0x29;