// Processor-in-the-loop build (`make hil`, RAM only). The unchanged control code
// runs on the LaunchPad at CTRL_HZ, but the battery and DAB readings come from a
// real-time model in the control ISR instead of the ADC. The model reads the
// secondary phase shift back from the ePWM5 time-base registers, so the PWM
// phase and polarity code is inside the loop. Gates stay tripped and the motor
// commands are refused, so the build is harmless with or without the board.
//
// Source models (`hil src 1|0`):
//   1 matrix (default): the team's primary. 60 Hz line (120 V rms by default,
//     `hil vac`); the matrix converter chops it straight to 100 kHz, so the
//     transformer sees |v_line| / n as the bridge voltage, falling to zero at
//     each line zero crossing. n is the team transformer's turns ratio: 3.25 as
//     designed for 120 V, 1 as rewound for the 60 V prototype (`hil n`). Its commutation follows line polarity (the matrix controller's
//     polarity detect), so the bridge voltage keeps one sign. V_PRI reads the
//     rectified line voltage, as the primary's line sense would.
//   0 DC: a constant DC-fed primary bridge (bench set-up).
// Averaged single-phase-shift DAB: current into the battery per switching
// period = V_p * phi (pi - |phi|) / (2 pi^2 f L), secondary-referred.
#ifdef HIL
#include <math.h>
#include <string.h>
#include "iobc.h"

#define PI_F        3.14159265F
#define HIL_F_SW    ((float)DAB_PWM_HZ)
#define HIL_L_DC    20.0e-6F    // DC bench: 1:1 transformer
#define HIL_TAU     0.0001F     // lag on the bridge current
#define HIL_R_BAT   0.12F       // pack resistance, ohm
#define HIL_OCV0    34.0F       // open-circuit voltage at 0 % (10S)
#define HIL_OCV_SPAN 7.0F       // 34 V empty .. 41 V full
#define HIL_Q_AS    120.0F      // capacity, A s: shrunk so a charge takes about a minute
#define CAP_N       400U        // samples captured by `hil cap` (20 ms)

static float soc = 0.45F, i_dab, v_pri = 40.0F, i_load = 0.05F, v_bat = 37.0F;
static float vac_pk = 169.7F, theta, n_mtx = 3.25F, l_mtx = 6.0e-6F;  // l: secondary-referred, assumed
static int16_t plant_pol = 1, src = 1;
static uint32_t seed = 12345UL;
static float s_vi, s_vv, s_ii;
static float pf = 0.0F, irms = 0.0F, ipk_line = 0.0F, ipk_run = 0.0F;
#pragma DATA_SECTION(cap, "hilbuf")
static float cap[4][CAP_N];
static volatile uint16_t cap_n = CAP_N;
volatile float hil_phi;

// Uniform noise in [-1, 1).
static float noise(void)
{
    seed = seed * 1664525UL + 1013904223UL;
    return (float)(int32_t)(seed >> 8) / 8388608.0F - 1.0F;
}

// Secondary lag behind the primary, degrees, from ePWM5 TBPHS and PHSDIR
// (see set_lag in pwm.c): count down after sync = lag, up = lead.
static float phase_from_registers(void)
{
    float prd = (float)EPWM_getTimeBasePeriod(EPWM5_BASE);
    float ph = (float)(HWREG(EPWM5_BASE + EPWM_O_TBPHS) >> 16);
    bool up = (HWREGH(EPWM5_BASE + EPWM_O_TBCTL) & EPWM_TBCTL_PHSDIR) != 0U;
    float lag = up ? (ph > 0.0F ? 2.0F * prd - ph : 0.0F) : ph;
    if (lag > prd) lag -= 2.0F * prd;
    return lag * 180.0F / prd;
}

void hil_step(Meas *m)
{
    float r, ar, f, vp, i_ss, i_line = 0.0F, v_ac = 0.0F, sense;
    bool on = mode == MODE_DAB && (state == ST_DAB_OPEN || state == ST_DAB_CHG);
    hil_phi = on ? phase_from_registers() : 0.0F;
    r = hil_phi * (PI_F / 180.0F);
    ar = r < 0.0F ? -r : r;
    f = r * (PI_F - ar);
    if (src) {
        theta += 2.0F * PI_F * (float)LINE_HZ * CTRL_TS;
        if (theta >= 2.0F * PI_F) {
            theta -= 2.0F * PI_F;
            pf = (s_vv > 0.0F && s_ii > 0.0F) ? s_vi / sqrtf(s_vv * s_ii) : 0.0F;
            irms = sqrtf(s_ii * CTRL_TS * (float)LINE_HZ);
            ipk_line = ipk_run;
            s_vi = s_vv = s_ii = ipk_run = 0.0F;
        }
        v_ac = vac_pk * sinf(theta);
        vp = (v_ac < 0.0F ? -v_ac : v_ac) / n_mtx;
        i_ss = (float)plant_pol * vp * f / (2.0F * PI_F * PI_F * HIL_F_SW * l_mtx);
        // Line current: same power on the line side, sign of the line voltage.
        i_line = (float)plant_pol * v_bat * f / (n_mtx * 2.0F * PI_F * PI_F * HIL_F_SW * l_mtx);
        if (v_ac < 0.0F) i_line = -i_line;
        s_vi += v_ac * i_line; s_vv += v_ac * v_ac; s_ii += i_line * i_line;
        if ((i_line < 0.0F ? -i_line : i_line) > ipk_run) ipk_run = i_line < 0.0F ? -i_line : i_line;
        sense = (v_ac < 0.0F ? -v_ac : v_ac) + 0.3F * noise();
    } else {
        i_ss = (float)plant_pol * v_pri * f / (2.0F * PI_F * PI_F * HIL_F_SW * HIL_L_DC);
        sense = v_pri + 0.05F * noise();
    }
    i_dab += (CTRL_TS / HIL_TAU) * (i_ss - i_dab);
    soc += (i_dab - i_load) * CTRL_TS / HIL_Q_AS;
    if (soc < 0.0F) soc = 0.0F;
    if (soc > 1.0F) soc = 1.0F;
    v_bat = HIL_OCV0 + HIL_OCV_SPAN * soc + HIL_R_BAT * (i_dab - i_load);
    if (cap_n < CAP_N) {
        cap[0][cap_n] = v_ac; cap[1][cap_n] = hil_phi;
        cap[2][cap_n] = i_line; cap[3][cap_n] = i_dab;
        ++cap_n;
    }
    m->vsec = v_bat + 0.03F * noise();
    m->vpri = sense;
    m->ibat = i_load - i_dab + 0.02F * noise();     // + = discharge
    m->ia = 0.02F * noise();
    m->ib = 0.02F * noise();
    m->hall = 1U;
}

// hil                 show the model state
// hil src <1|0>       matrix (line-fed) or DC primary
// hil vac <V rms>     line voltage (matrix); 0 = line off
// hil n <Np/Ns>       transformer turns ratio (matrix)
// hil l <uH>          transfer inductance, secondary-referred (matrix)
// hil vpri <V>        primary DC volts (DC source)
// hil soc|pol|load <v>  state of charge 0..1, transformer orientation +1/-1, accessory load A
// hil cap             capture 20 ms at 20 kHz: line V, phase, line current, battery current
void hil_cmd(const char *what, float v)
{
    if (what && !strcmp(what, "cap")) {
        uint16_t k;
        cap_n = 0U;
        while (cap_n < CAP_N) {}
        cli_text("cap begin\r\n");
        for (k = 0U; k < CAP_N; ++k) {
            cli_text("cap "); cli_num(cap[0][k], 2);
            cli_text(" "); cli_num(cap[1][k], 3);
            cli_text(" "); cli_num(cap[2][k], 4);
            cli_text(" "); cli_num(cap[3][k], 4); cli_text("\r\n");
        }
        cli_text("cap end\r\n");
        return;
    }
    if (what) {
        if (!strcmp(what, "soc")) soc = v < 0.0F ? 0.0F : v > 1.0F ? 1.0F : v;
        else if (!strcmp(what, "vpri")) v_pri = v < 0.0F ? 0.0F : v;
        else if (!strcmp(what, "vac")) vac_pk = (v < 0.0F ? 0.0F : v) * 1.41421356F;
        else if (!strcmp(what, "src")) src = v > 0.5F ? 1 : 0;
        else if (!strcmp(what, "n")) n_mtx = v < 0.1F ? 0.1F : v;
        else if (!strcmp(what, "l")) l_mtx = (v < 1.0F ? 1.0F : v) * 1.0e-6F;
        else if (!strcmp(what, "pol")) plant_pol = v < 0.0F ? -1 : 1;
        else if (!strcmp(what, "load")) i_load = v;
        else { cli_text("hil src|vac|n|l|vpri|soc|pol|load <value>, or hil cap\r\n"); return; }
    }
    cli_text("hil soc "); cli_num(soc, 3);
    cli_text(" ocv "); cli_num(HIL_OCV0 + HIL_OCV_SPAN * soc, 2);
    cli_text(" V src "); cli_int(src);
    cli_text(" vac "); cli_num(vac_pk / 1.41421356F, 1);
    cli_text(" n "); cli_num(n_mtx, 2);
    cli_text(" l "); cli_num(l_mtx * 1.0e6F, 1);
    cli_text(" vpri "); cli_num(v_pri, 1);
    cli_text(" pol "); cli_int(plant_pol);
    cli_text(" load "); cli_num(i_load, 2);
    cli_text(" phi "); cli_num(hil_phi, 2);
    cli_text(" idab "); cli_num(i_dab, 3);
    cli_text(" pf "); cli_num(pf, 4);
    cli_text(" irms "); cli_num(irms, 3);
    cli_text(" ipk "); cli_num(ipk_line, 3);
    cli_text(" linepk "); cli_num(line_pk, 1);
    cli_text("\r\n");
}
#else
typedef int hil_unused;      // keeps the translation unit non-empty
#endif
