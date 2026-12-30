// SPDX-License-Identifier: GPL-2.0-or-later
// Compile the actual V6 Max task against controlled QMK hardware inputs.
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#define V6_BATTERY_TELEMETRY
#define RAW_ENABLE
#define LK_WIRELESS_ENABLE
#define TRANSPORT_P2P4 4
#define WT_CONNECTED 3
#define RAW_HID_SRC_WIRELESS 1
#define BAT_CHARGING_LEVEL 0
enum { BAT_NOT_CHARGING, BAT_CHARGING, BAT_FULL_CHARGED };
static uint32_t now;
static int transport, connection, sends;
static bool ready, critical, usb, pin;
static uint8_t last[32];
#define get_transport() transport
#define wireless_get_state() connection
#define battery_telemetry_sample_ready() ready
#define battery_is_critical_low() critical
#define timer_elapsed32(ts) ((uint32_t)(now - (ts)))
#define timer_read32() now
#define usb_power_connected() usb
#define gpio_read_pin(x) pin
#define gpio_write_pin(x,y) ((void)0)
#define battery_get_voltage() 3800
#define battery_get_percentage() 50
#define keychron_common_init() ((void)0)
#define keyboard_post_init_user() ((void)0)
#define backlight_indicator_is_active() false
static void kc_raw_hid_send(uint8_t src, uint8_t *data, uint8_t len) {
    assert(src == RAW_HID_SRC_WIRELESS && len == sizeof(last));
    memcpy(last, data, len);
    ++sends;
}
#include "v6_max.c"
int main(void) {
    now = UINT32_MAX - 1000;
    transport = TRANSPORT_P2P4;
    connection = WT_CONNECTED;
    keychron_task_kb();
    assert(sends == 0);
    ready = critical = true;
    keychron_task_kb();
    assert(sends == 0);
    critical = false;
    keychron_task_kb();
    assert(sends == 1 && last[8] == 0 && lpm_is_kb_idle());
    now += 29999u; // cross the 32-bit timer boundary
    usb = true;
    keychron_task_kb();
    assert(sends == 1);
    now++;
    keychron_task_kb();
    assert(sends == 2 && last[8] == 1);
    now += 30000u;
    pin = true;
    ready = false;
    keychron_task_kb();
    assert(sends == 2);
    ready = true;
    keychron_task_kb();
    assert(sends == 3 && last[8] == 2);
    now += 30000u;
    transport = 2;
    keychron_task_kb();
    transport = 1;
    keychron_task_kb();
    transport = TRANSPORT_P2P4;
    connection = 0;
    keychron_task_kb();
    assert(sends == 3);
    connection = WT_CONNECTED;
    keychron_task_kb();
    assert(sends == 4);
}
