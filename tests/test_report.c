#include <assert.h>
#include "v6_battery_report.h"
int main(void) {
    uint8_t report[32];
    assert(v6_battery_report(report, 50, 3800, 0));
    const uint8_t expected[32] = {0xa4,'V','6','B',1,50,0xd8,0x0e,0,4,0x60,0x09};
    assert(memcmp(report, expected, sizeof report) == 0);
    assert(v6_battery_report(report,0,3300,1));
    assert(v6_battery_report(report,100,4100,2));
    assert(!v6_battery_report(report,101,3800,0));
    assert(!v6_battery_report(report,50,2400,0));
    assert(!v6_battery_report(report,50,3800,3));
    return 0;
}
