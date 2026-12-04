// Stage 2: single-phase-shift DAB. Primary legs on ePWM1/2, secondary legs on
// ePWM5/6, all ~50 % at 100 kHz; power is set by the secondary phase lag.
//   open: phase commanded directly, ramped (bench set-up A, dummy load)
//   charge: PI on charge current sets the phase, tapering to CHG_STOP_V (set-up B)
// I_BAT is + for discharge, so DAB power into the secondary bus reads negative.
//
// Two primary sources (dab_src):
//   DC     - a DC-fed primary bridge (bench). V_PRI is constant; one phase.
//   MATRIX - the team's matrix converter: 120 V, 60 Hz turned straight into
//            100 kHz with no DC link, so the transformer voltage follows the
//            rectified line and falls to zero 120 times a second. V_PRI is the
//            instantaneous rectified line voltage (the primary's line sense).
//            The phase is modulated every control cycle so that
//            phi (pi - phi) = u * v_line / v_peak. Average power then follows
//            v_line^2: the charger draws a sinusoidal, in-phase line current
//            (resistor emulation, unity power factor). A PI on the line-cycle
//            average of the charge current sets u. Line presence uses the
//            peak of the last line half-cycle, not the instantaneous value.
#include <math.h>
#include "iobc.h"

float chg_kp = CHG_KP, chg_ki = CHG_KI;
int16_t dab_pol = DAB_POLARITY;
int16_t dab_src = DAB_SOURCE;
int16_t dab_emu = 1;                // matrix: 1 = line-synchronous phase, 0 = fixed over the line cycle
volatile float dab_phi, dab_phi_tel, line_pk, dab_iavg, dab_vavg;

static float target_phi, chg_cmd, integ, ichg_f, v_f;
static uint32_t done_t, wrong_t;

// Averages over one rectified-line period (1/120 s: the ripple period of the
// charge current), and the line peak tracker.
#define AVG_N ((uint16_t)(CTRL_HZ / (2UL * LINE_HZ)))
// (166 samples at 20 kHz: 1/120.5 s, close enough for a 120 Hz notch)
static float buf_i[AVG_N], buf_v[AVG_N], sum_i, sum_v;
static uint16_t avg_k;
static float pk_run;
static uint16_t pk_n;

// Every control cycle, all states: line peak over each half-cycle window.
void dab_track(float vpri)
{
    if (vpri > pk_run) pk_run = vpri;
    if (++pk_n >= (uint16_t)(CTRL_HZ / (2UL * LINE_HZ)) + 8U) {
        line_pk = pk_run;
        pk_run = 0.0F;
        pk_n = 0U;
    }
}

static const char *start_checks(void)
{
    if (mode != MODE_DAB) return "not in DAB mode";
    if (state != ST_IDLE) return "not idle";
    if (dab_src == SRC_MATRIX) {
        if (line_pk < LINE_ON_V) return "line peak below LINE_ON_V (no primary)";
    } else if (meas.vpri < PRI_ON_V) return "primary V_BAT below PRI_ON_V";
    if (meas.vsec < UV_SEC_V) return "secondary V_BAT below UV_SEC_V";
    return 0;
}

static void start(State s)
{
    uint16_t k;
    dab_phi = 0.0F; integ = 0.0F;
    ichg_f = -meas.ibat; v_f = meas.vsec;
    for (k = 0U; k < AVG_N; ++k) { buf_i[k] = ichg_f; buf_v[k] = v_f; }
    sum_i = ichg_f * (float)AVG_N; sum_v = v_f * (float)AVG_N; avg_k = 0U;
    done_t = wrong_t = ticks;
    pwm_dab_phase(0.0F);
    state = s;
    pwm_release(MASK_DAB);
}

const char *dab_start_open(float deg)
{
    const char *e;
    if (deg < 0.0F || deg > PHI_MAX_DEG) return "phase outside 0..PHI_MAX_DEG";
    if (state == ST_DAB_OPEN) { target_phi = deg; return 0; }
    if ((e = start_checks()) != 0) return e;
    target_phi = deg;
    start(ST_DAB_OPEN);
    return 0;
}

const char *dab_start_charge(float amps)
{
    const char *e;
    if (amps < 0.0F || amps > CHG_I_MAX) return "current outside 0..CHG_I_MAX";
    if (state == ST_DAB_CHG) { chg_cmd = amps; return 0; }
    if ((e = start_checks()) != 0) return e;
    if (meas.vsec >= CHG_STOP_V) return "V_BAT already at CHG_STOP_V";
    chg_cmd = amps;
    start(ST_DAB_CHG);
    return 0;
}

// phi (pi - phi) = g, 0 <= g <= pi^2 / 4, phi in degrees.
static float phase_for(float g)
{
    const float pi = 3.14159265F, gmax = pi * pi / 4.0F;
    if (g <= 0.0F) return 0.0F;
    if (g > gmax) g = gmax;
    return (pi - sqrtf(pi * pi - 4.0F * g)) * (90.0F / pi);
}

static void charge_matrix(void)
{
    const float gmax = 3.14159265F * 3.14159265F / 4.0F;
    float i_avg = sum_i / (float)AVG_N, v_avg = sum_v / (float)AVG_N;
    dab_iavg = i_avg; dab_vavg = v_avg;
    float tgt = CHG_TAPER_A_PER_V * (CHG_STOP_V - v_avg), err, u, s;
    const uint32_t ms = CTRL_HZ / 1000UL;
    if (tgt > chg_cmd) tgt = chg_cmd;
    if (tgt < 0.0F) tgt = 0.0F;
    err = tgt - i_avg;
    integ += MCHG_KI * CTRL_TS * err;
    if (integ < 0.0F) integ = 0.0F;
    if (integ > gmax) integ = gmax;
    u = MCHG_KP * err + integ;
    u = u < 0.0F ? 0.0F : u > gmax ? gmax : u;
    // Line-synchronous: g follows the instantaneous line; fixed: g = u all cycle.
    s = line_pk > 1.0F ? meas.vpri / line_pk : 0.0F;
    if (s > 1.0F) s = 1.0F;
    if (s < 0.0F) s = 0.0F;
    dab_phi = phase_for(dab_emu ? u * s : 0.5F * u);
    dab_phi_tel = phase_for(dab_emu ? u : 0.5F * u);
    if (v_avg >= CHG_STOP_V) { stop_run("charge done: CHG_STOP_V reached"); return; }
    if (tgt >= CHG_DONE_A || i_avg >= CHG_DONE_A) done_t = ticks;
    else if (ticks - done_t > (uint32_t)CHG_DONE_MS * ms) {
        stop_run("charge done: current tapered out");
        return;
    }
    ichg_f = i_avg;
}

void dab_isr(void)
{
    const float a = CTRL_TS / 0.002F;   // 2 ms low-pass
    const uint32_t ms = CTRL_HZ / 1000UL;
    float ic = -meas.ibat;
    if (dab_src == SRC_MATRIX) {
        if (line_pk < LINE_OFF_V) { fault("line lost: peak below LINE_OFF_V"); return; }
    } else if (meas.vpri < PRI_OFF_V) { fault("primary V_BAT below PRI_OFF_V"); return; }
    sum_i += ic - buf_i[avg_k]; buf_i[avg_k] = ic;
    sum_v += meas.vsec - buf_v[avg_k]; buf_v[avg_k] = meas.vsec;
    if (++avg_k >= AVG_N) avg_k = 0U;
    ichg_f += a * (ic - ichg_f);
    v_f += a * (meas.vsec - v_f);

    if (state == ST_DAB_OPEN) {
        float step = PHI_RAMP_DEG_S * CTRL_TS, d = target_phi - dab_phi;
        dab_phi += d > step ? step : d < -step ? -step : d;
        dab_phi_tel = dab_phi;
        if (dab_src == SRC_MATRIX) ichg_f = sum_i / (float)AVG_N;
    } else if (dab_src == SRC_MATRIX) {
        charge_matrix();
        if (state != ST_DAB_CHG) return;
    } else {
        float tgt = CHG_TAPER_A_PER_V * (CHG_STOP_V - v_f), err, phi;
        if (tgt > chg_cmd) tgt = chg_cmd;
        if (tgt < 0.0F) tgt = 0.0F;
        err = tgt - ichg_f;
        integ += chg_ki * CTRL_TS * err;
        if (integ < 0.0F) integ = 0.0F;
        if (integ > PHI_MAX_DEG) integ = PHI_MAX_DEG;
        phi = chg_kp * err + integ;
        dab_phi = phi < 0.0F ? 0.0F : phi > PHI_MAX_DEG ? PHI_MAX_DEG : phi;
        dab_phi_tel = dab_phi;
        if (v_f >= CHG_STOP_V) { stop_run("charge done: CHG_STOP_V reached"); return; }
        if (tgt >= CHG_DONE_A || ichg_f >= CHG_DONE_A) done_t = ticks;
        else if (ticks - done_t > (uint32_t)CHG_DONE_MS * ms) {
            stop_run("charge done: current tapered out");
            return;
        }
    }
    // Power flowing out of the secondary bus at a real phase shift means the
    // transformer is the other way round.
    if (dab_phi_tel < 15.0F || ichg_f > -0.3F) wrong_t = ticks;
    else if (ticks - wrong_t > 100UL * ms) {
        fault("power flows the wrong way: set pol to the other sign");
        return;
    }
    pwm_dab_phase(dab_phi);
}
