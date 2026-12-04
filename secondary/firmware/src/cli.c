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
    "  ol <m> <Hz>  open-loop sine, no Halls: amplitude 0..0.2, electrical Hz\r\n"
    "               (negative = reverse); ramps; bring-up only\r\n"
    "  ia on|off    use or ignore the I_LEG_A sensor (off: no leg A trip)\r\n"
    "  dab <deg>    DAB open-loop phase shift, 0..90, ramped\r\n"
    "  chg <A>      DAB charge current, 0..1.5 A, stops at CHG_STOP_V\r\n"
    "  set <p> <v>  kp ki (motor), ckp cki (charge), pol (+1/-1), src (1 matrix,\r\n"
    "               0 DC primary), emu (1 line-synchronous phase); DAB stopped\r\n"
    "  set trip [<ileg|ibat|vsec|vpri> <v>]  show, or lower for a test, a hardware\r\n"
    "               trip level (stopped only; never above board.h; reset restores)\r\n"
    "  t            telemetry on/off\r\n"
    "  isr          control ISR time, last and worst since last asked (budget 50 us)\r\n"
    "  ipk          largest |IA| |IB| |IC| since last asked (20 kHz samples; IC = -(IA+IB))\r\n";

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
    char *cmd = strtok(s, " "), *a1 = strtok(0, " "), *a2 = strtok(0, " "), *a3 = strtok(0, " ");
    float v = a1 ? number(a1) : 0.0F;
    if (!cmd) return;
#ifdef HIL
    if (!strcmp(cmd, "run") || !strcmp(cmd, "cal") || !strcmp(cmd, "ol")) {
        result("HIL build: motor commands disabled");
        return;
    }
    if (!strcmp(cmd, "hil")) { hil_cmd(a1, a2 ? number(a2) : 0.0F); return; }
#endif
    if (!strcmp(cmd, "h") || !strcmp(cmd, "help")) cli_text(help);
    else if (!strcmp(cmd, "s") || !strcmp(cmd, "stop")) { stop_run("stopped"); }
    else if (!strcmp(cmd, "clr")) result(clear_fault());
    else if (!strcmp(cmd, "zero")) result(zero_start());
    else if (!strcmp(cmd, "mode") && a1 && (*a1 == 'm' || *a1 == 'd'))
        result(mode_request(*a1 == 'd' ? MODE_DAB : MODE_MOTOR));
    else if (!strcmp(cmd, "cal")) result(cal_start());
    else if (!strcmp(cmd, "run") && a1) result(motor_start(v));
    else if (!strcmp(cmd, "ol") && a1 && a2) result(ol_start(v, number(a2)));
    else if (!strcmp(cmd, "ia") && a1 && (!strcmp(a1, "on") || !strcmp(a1, "off"))) {
        if (state != ST_IDLE && state != ST_FAULT) { result("stop first"); return; }
        sense_use_ia(a1[1] == 'n');
        result(0);
    }
    else if (!strcmp(cmd, "dab") && a1) result(dab_start_open(v));
    else if (!strcmp(cmd, "chg") && a1) result(dab_start_charge(v));
    else if (!strcmp(cmd, "t")) telemetry_on = !telemetry_on;
    else if (!strcmp(cmd, "isr")) {
        const float us = 1.0e6F / (float)DEVICE_SYSCLK_FREQ;
        cli_text("isr last "); cli_num((float)isr_cycles * us, 2);
        cli_text(" us, worst "); cli_num((float)isr_max * us, 2); cli_text(" us\r\n");
        isr_max = 0UL;
    }
    else if (!strcmp(cmd, "ipk")) {
        cli_text("ipk IA ");
        if (ia_used) cli_num(ipk_a, 2); else cli_text("off");
        cli_text(" A, IB "); cli_num(ipk_b, 2);
        cli_text(" A, IC "); if (ia_used) cli_num(ipk_c, 2); else cli_text("off");
        cli_text(" A\r\n");
        ipk_a = ipk_b = ipk_c = 0.0F;
    }
    else if (!strcmp(cmd, "set") && a1 && !strcmp(a1, "trip")) {
        uint16_t n;
        if (a2 && a3) {
            if (state != ST_IDLE && state != ST_FAULT) { result("stop first"); return; }
            for (n = 0U; n < 4U && strcmp(a2, level_names[n]); ++n) {}
            if (n == 4U) { result("trip is ileg, ibat, vsec or vpri"); return; }
            {
                const char *err = sense_set_level(n, number(a3));
                if (err) { result(err); return; }
            }
        }
        cli_text("trip");
        for (n = 0U; n < 4U; ++n) {
            cli_text(" "); cli_text(level_names[n]); cli_text(" "); cli_num(sense_level(n), 1);
        }
        cli_text(" (A, A, V, V)\r\n");
    }
    else if (!strcmp(cmd, "set") && a1 && a2) {
        float x = number(a2);
        if (!strcmp(a1, "kp")) motor_kp = x;
        else if (!strcmp(a1, "ki")) motor_ki = x;
        else if (!strcmp(a1, "ckp")) chg_kp = x;
        else if (!strcmp(a1, "cki")) chg_ki = x;
        else if (!strcmp(a1, "pol") && state != ST_DAB_OPEN && state != ST_DAB_CHG)
            dab_pol = x < 0.0F ? -1 : 1;
        else if (!strcmp(a1, "src") && state != ST_DAB_OPEN && state != ST_DAB_CHG)
            dab_src = x > 0.5F ? SRC_MATRIX : SRC_DC;
        else if (!strcmp(a1, "emu") && state != ST_DAB_OPEN && state != ST_DAB_CHG)
            dab_emu = x > 0.5F ? 1 : 0;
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
