// Stage 2: single-phase-shift DAB. Primary legs on ePWM1/2, secondary legs on
// ePWM5/6, all ~50 % at 100 kHz; power is set by the secondary phase lag.
//   open: phase commanded directly, ramped (bench set-up A, dummy load)
//   charge: PI on charge current sets the phase, tapering to CHG_STOP_V (set-up B)
// I_BAT is + for discharge, so DAB power into the secondary bus reads negative.
#include "iobc.h"

float chg_kp = CHG_KP, chg_ki = CHG_KI;
int16_t dab_pol = DAB_POLARITY;
volatile float dab_phi;

static float target_phi, chg_cmd, integ, ichg_f, v_f;
static uint32_t done_t, wrong_t;

static const char *start_checks(void)
{
    if (mode != MODE_DAB) return "not in DAB mode";
    if (state != ST_IDLE) return "not idle";
    if (meas.vpri < PRI_ON_V) return "primary V_BAT below PRI_ON_V";
    if (meas.vsec < UV_SEC_V) return "secondary V_BAT below UV_SEC_V";
    return 0;
}

static void start(State s)
{
    dab_phi = 0.0F; integ = 0.0F;
    ichg_f = -meas.ibat; v_f = meas.vsec;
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

void dab_isr(void)
{
    const float a = CTRL_TS / 0.002F;   // 2 ms low-pass
    const uint32_t ms = CTRL_HZ / 1000UL;
    if (meas.vpri < PRI_OFF_V) { fault("primary V_BAT below PRI_OFF_V"); return; }
    ichg_f += a * (-meas.ibat - ichg_f);
    v_f += a * (meas.vsec - v_f);

    if (state == ST_DAB_OPEN) {
        float step = PHI_RAMP_DEG_S * CTRL_TS, d = target_phi - dab_phi;
        dab_phi += d > step ? step : d < -step ? -step : d;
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
        if (v_f >= CHG_STOP_V) { stop_run("charge done: CHG_STOP_V reached"); return; }
        if (tgt >= CHG_DONE_A || ichg_f >= CHG_DONE_A) done_t = ticks;
        else if (ticks - done_t > (uint32_t)CHG_DONE_MS * ms) {
            stop_run("charge done: current tapered out");
            return;
        }
    }
    // Power flowing out of the secondary bus at a real phase shift means the
    // transformer is the other way round.
    if (dab_phi < 15.0F || ichg_f > -0.3F) wrong_t = ticks;
    else if (ticks - wrong_t > 100UL * ms) {
        fault("power flows the wrong way: set pol to the other sign");
        return;
    }
    pwm_dab_phase(dab_phi);
}
