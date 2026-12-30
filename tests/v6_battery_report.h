// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define V6_BATTERY_REPORT_SIZE 32
#define V6_BATTERY_INTERVAL_MS 30000u

static inline bool v6_battery_report(uint8_t *report, uint8_t percent,
                                     uint16_t millivolts, uint8_t charging) {
    if (percent > 100 || millivolts < 2500 || millivolts > 5000 || charging > 2)
        return false;
    memset(report, 0, V6_BATTERY_REPORT_SIZE);
    report[0] = 0xA4;
    report[1] = 'V';
    report[2] = '6';
    report[3] = 'B';
    report[4] = 1; // protocol version
    report[5] = percent;
    report[6] = (uint8_t)millivolts;
    report[7] = (uint8_t)(millivolts >> 8);
    report[8] = charging; // 0 on battery, 1 charging, 2 external power / not charging
    report[9] = 4; // TRANSPORT_P2P4
    report[10] = 0x60;
    report[11] = 0x09; // V6 Max ANSI USB PID = 0x0960
    return true;
}
