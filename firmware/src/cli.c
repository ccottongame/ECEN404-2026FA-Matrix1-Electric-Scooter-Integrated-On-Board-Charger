// Serial commands and text output on SCI-A (XDS110 USB UART, 115200 8N1).
// A space typed on an empty line stops everything at once.
#include <string.h>
#include "iobc.h"

static char line[48];
static uint16_t len;

static const char help[] =
    "  space        stop now (any time, on an empty line)\r\n"
    "  s            stop: all bridges off, motor coasts\r\n"
    "  clr          clear a fault once its cause has gone\r\n"
    "  zero         re-measure current-sensor zeros (bridges off)\r\n"
    "  mode m|d     motor or DAB; needs stopped motor and settled currents\r\n"
    "  cal          Hall calibration (motor mode, wheel free to turn)\r\n"
    "  run <A>      motor winding current, 0..5 A; negative = reverse\r\n"
    "  dab <deg>    DAB open-loop phase shift, 0..90, ramped\r\n"
    "  chg <A>      DAB charge current, 0..1.5 A, stops at CHG_STOP_V\r\n"
    "  set <p> <v>  kp ki (motor), ckp cki (charge), pol (+1/-1, DAB stopped)\r\n"
    "  t            telemetry on/off\r\n"
    "  isr          control ISR time, last and worst since last asked (budget 50 us)\r\n";

void cli_text(const char *s)
{
    while (*s) SCI_writeCharBlockingFIFO(SCIA_BASE, (uint16_t)*s++);
}

void cli_int(int32_t x)
{
    char d[12];
    uint16_t n = 0U;
    uint32_t u = x < 0 ? (uint32_t)(-x) : (uint32_t)x;
    if (x < 0) SCI_writeCharBlockingFIFO(SCIA_BASE, '-');
    do { d[n++] = (char)('0' + u % 10UL); u /= 10UL; } while (u);
    while (n) SCI_writeCharBlockingFIFO(SCIA_BASE, (uint16_t)d[--n]);
}

void cli_num(float x, uint16_t decimals)
{
    uint32_t scale = 1UL, frac;
    uint16_t i;
    for (i = 0U; i < decimals; ++i) scale *= 10UL;
    if (x < 0.0F) { SCI_writeCharBlockingFIFO(SCIA_BASE, '-'); x = -x; }
    frac = (uint32_t)(x * (float)scale + 0.5F);
    cli_int((int32_t)(frac / scale));
    if (!decimals) return;
    SCI_writeCharBlockingFIFO(SCIA_BASE, '.');
    frac %= scale;
    for (scale /= 10UL; scale; scale /= 10UL) {
        SCI_writeCharBlockingFIFO(SCIA_BASE, (uint16_t)('0' + frac / scale));
        frac %= scale;
    }
}

// Decimal number with optional sign and fraction (atof would pull in 64-bit
// double support).
static float number(const char *s)
{
    float v = 0.0F, scale = 1.0F, sign = 1.0F;
    uint16_t frac = 0U;
    if (*s == '-' || *s == '+') sign = (*s++ == '-') ? -1.0F : 1.0F;
    for (; *s; ++s) {
        if (*s == '.' && !frac) { frac = 1U; continue; }
        if (*s < '0' || *s > '9') break;
        v = v * 10.0F + (float)(*s - '0');
        if (frac) scale *= 10.0F;
    }
    return sign * v / scale;
}

static void result(const char *err)
{
    cli_text(err ? err : "ok");
    cli_text("\r\n");
}

static void command(char *s)
{
    char *cmd = strtok(s, " "), *a1 = strtok(0, " "), *a2 = strtok(0, " ");
    float v = a1 ? number(a1) : 0.0F;
    if (!cmd) return;
    if (!strcmp(cmd, "h") || !strcmp(cmd, "help")) cli_text(help);
    else if (!strcmp(cmd, "s") || !strcmp(cmd, "stop")) { stop_run("stopped"); }
    else if (!strcmp(cmd, "clr")) result(clear_fault());
    else if (!strcmp(cmd, "zero")) result(zero_start());
    else if (!strcmp(cmd, "mode") && a1 && (*a1 == 'm' || *a1 == 'd'))
        result(mode_request(*a1 == 'd' ? MODE_DAB : MODE_MOTOR));
    else if (!strcmp(cmd, "cal")) result(cal_start());
    else if (!strcmp(cmd, "run") && a1) result(motor_start(v));
    else if (!strcmp(cmd, "dab") && a1) result(dab_start_open(v));
    else if (!strcmp(cmd, "chg") && a1) result(dab_start_charge(v));
    else if (!strcmp(cmd, "t")) telemetry_on = !telemetry_on;
    else if (!strcmp(cmd, "isr")) {
        const float us = 1.0e6F / (float)DEVICE_SYSCLK_FREQ;
        cli_text("isr last "); cli_num((float)isr_cycles * us, 2);
        cli_text(" us, worst "); cli_num((float)isr_max * us, 2); cli_text(" us\r\n");
        isr_max = 0UL;
    }
    else if (!strcmp(cmd, "set") && a1 && a2) {
        float x = number(a2);
        if (!strcmp(a1, "kp")) motor_kp = x;
        else if (!strcmp(a1, "ki")) motor_ki = x;
        else if (!strcmp(a1, "ckp")) chg_kp = x;
        else if (!strcmp(a1, "cki")) chg_ki = x;
        else if (!strcmp(a1, "pol") && state != ST_DAB_OPEN && state != ST_DAB_CHG)
            dab_pol = x < 0.0F ? -1 : 1;
        else { result("unknown parameter, or DAB running"); return; }
        result(0);
    }
    else result("unknown command (h for help)");
}

void cli_poll(void)
{
    if (SCI_getRxStatus(SCIA_BASE) & SCI_RXSTATUS_ERROR) {
        SCI_performSoftwareReset(SCIA_BASE);
        SCI_resetRxFIFO(SCIA_BASE);
    }
    while (SCI_getRxFIFOStatus(SCIA_BASE) != SCI_FIFO_RX0) {
        char c = (char)(SCI_readCharNonBlocking(SCIA_BASE) & 0xFFU);
        if (c == ' ' && len == 0U) { stop_run("stopped (space)"); continue; }
        if (c == '\r' || c == '\n') {
            if (!len) continue;
            cli_text("\r\n");
            line[len] = '\0';
            len = 0U;
            command(line);
        } else if ((c == '\b' || c == 0x7F) && len) {
            --len;
            cli_text("\b \b");
        } else if (c >= ' ' && len < sizeof(line) - 1U) {
            line[len++] = c;
            SCI_writeCharBlockingFIFO(SCIA_BASE, (uint16_t)c);
        }
    }
}

void cli_init(void)
{
    GPIO_setPinConfig(DEVICE_GPIO_CFG_SCIRXDA);
    GPIO_setPinConfig(DEVICE_GPIO_CFG_SCITXDA);
    GPIO_setQualificationMode(DEVICE_GPIO_PIN_SCIRXDA, GPIO_QUAL_ASYNC);
    SCI_setConfig(SCIA_BASE, DEVICE_LSPCLK_FREQ, 115200UL,
                  SCI_CONFIG_WLEN_8 | SCI_CONFIG_STOP_ONE | SCI_CONFIG_PAR_NONE);
    SCI_resetChannels(SCIA_BASE);
    SCI_enableFIFO(SCIA_BASE);
    SCI_enableModule(SCIA_BASE);
    SCI_performSoftwareReset(SCIA_BASE);
}
