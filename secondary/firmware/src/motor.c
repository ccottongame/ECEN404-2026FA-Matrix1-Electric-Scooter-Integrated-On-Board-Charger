// Stage 1: Hall six-step motor drive and Hall calibration.
//
// Two-phase vectors k = 0..5 sit at -30 + 60k electrical degrees
// (A+B-, A+C-, B+C-, B+A-, C+A-, C+B-). With standard 120 deg Halls the Hall
// edges fall on those positions, so calibration aligns the rotor with the
// three-phase vectors j = 0..5 at 60j deg (A+, AB+, B+, BC+, C+, CA+; the rest
// low side on), which sit in the middle of a Hall sector. A rotor read at
// alignment j is driven forward with k = j + 2 (field 90 deg ahead) and in
// reverse with k = j - 1.
//
// The command is winding current. The PI output is clamped at zero duty and the
// reference is never negative, so the drive does not brake (coast only).
#include <math.h>
#include "iobc.h"

float motor_kp = MOTOR_KP, motor_ki = MOTOR_KI;
volatile float motor_duty, motor_hz;
volatile uint16_t cal_done;

static int16_t align[8] = HALL_ALIGN;
static int16_t sign_a = SIGN_IA, sign_b = SIGN_IB;
static int16_t dir;                 // +1 forward, -1 reverse
static float iref, integ;
static uint16_t cal_step, cal_code[6];
static uint32_t step_t;
static float cal_ia, cal_ib;

static const uint16_t vec2[6][3] = {
    {LEG_PWM, LEG_LOW, LEG_OFF}, {LEG_PWM, LEG_OFF, LEG_LOW}, {LEG_OFF, LEG_PWM, LEG_LOW},
    {LEG_LOW, LEG_PWM, LEG_OFF}, {LEG_LOW, LEG_OFF, LEG_PWM}, {LEG_OFF, LEG_LOW, LEG_PWM}};
static const uint16_t vec3[6][3] = {
    {LEG_PWM, LEG_LOW, LEG_LOW}, {LEG_PWM, LEG_PWM, LEG_LOW}, {LEG_LOW, LEG_PWM, LEG_LOW},
    {LEG_LOW, LEG_PWM, LEG_PWM}, {LEG_LOW, LEG_LOW, LEG_PWM}, {LEG_PWM, LEG_LOW, LEG_PWM}};

static void apply(const uint16_t *v, float duty)
{
    uint16_t i;
    for (i = 0U; i < 3U; ++i) pwm_leg(LEG_A + i, (LegState)v[i], duty);
}

static float pi_step(float err)
{
    float d;
    integ += motor_ki * CTRL_TS * err;
    if (integ < 0.0F) integ = 0.0F;
    if (integ > DUTY_MAX) integ = DUTY_MAX;
    d = motor_kp * err + integ;
    if (d < 0.0F) d = 0.0F;
    if (d > DUTY_MAX) d = DUTY_MAX;
    motor_duty = d;
    return d;
}

void motor_idle(void)
{
    uint16_t i;
    for (i = 0U; i < 3U; ++i) pwm_leg(LEG_A + i, LEG_OFF, 0.0F);
    motor_duty = 0.0F;
}

const char *motor_start(float amps)
{
    int16_t d = amps < 0.0F ? -1 : 1;
    if (mode != MODE_MOTOR) return "not in motor mode";
    if (amps < 0.0F) amps = -amps;
    if (amps > MOTOR_I_MAX) return "current above MOTOR_I_MAX";
    if (state == ST_MOTOR) {
        if (d != dir) return "stop before reversing";
        iref = amps;
        return 0;
    }
    if (state != ST_IDLE) return "not idle";
    if (sign_a == 0 || sign_b == 0) return "not calibrated: run cal";
    if (align[meas.hall] < 0) return "Hall code not in table (or Halls not connected)";
    if (meas.vsec < UV_SEC_V) return "V_BAT below UV_SEC_V";
    dir = d; iref = amps; integ = 0.0F;
    hall_change_tick = ticks;       // stall timer starts now
    state = ST_MOTOR;
    pwm_release(MASK_MOTOR);
    return 0;
}

void motor_isr(void)
{
    int16_t j = align[meas.hall];
    uint16_t k;
    float a = (float)sign_a * meas.ia, b = (float)sign_b * meas.ib, i;
    if (j < 0) { fault("Hall code not in table"); return; }
    if (ticks - hall_change_tick > (uint32_t)STALL_MS * (CTRL_HZ / 1000UL)) {
        fault("stall: no Hall change");
        return;
    }
    k = (uint16_t)(dir > 0 ? (j + 2) % 6 : (j + 5) % 6);
    // Current out of the high leg (k / 2 = A, A, B, B, C, C); leg C from KCL.
    i = (k < 2U) ? a : (k < 4U) ? b : -(a + b);
    apply(vec2[k], pi_step(iref - i));
}

const char *cal_start(void)
{
    if (mode != MODE_MOTOR) return "not in motor mode";
    if (state != ST_IDLE) return "not idle";
    if (meas.vsec < UV_SEC_V) return "V_BAT below UV_SEC_V";
    cal_step = 0U; cal_done = 0U; integ = 0.0F; step_t = ticks;
    state = ST_CAL;
    pwm_release(MASK_MOTOR);
    return 0;
}

// Two passes round the six alignments, CAL_STEP_MS each; the second pass is
// recorded. Signs are taken unknown, so the regulated quantity is the current
// magnitude in the single leg on its own side (A, A+B, B, A, A+B, B).
void cal_isr(void)
{
    uint16_t j = cal_step % 6U;
    float ia = meas.ia < 0.0F ? -meas.ia : meas.ia;
    float ib = meas.ib < 0.0F ? -meas.ib : meas.ib;
    float i = (j == 0U || j == 3U) ? ia : (j == 2U || j == 5U) ? ib : ia + ib;
    apply(vec3[j], pi_step(CAL_I - i));
    if (ticks - step_t >= (uint32_t)CAL_STEP_MS * (CTRL_HZ / 1000UL)) {
        if (cal_step >= 6U) {
            cal_code[j] = meas.hall;
            if (j == 0U) cal_ia = meas.ia;   // A+: current flows out of leg A
            if (j == 2U) cal_ib = meas.ib;   // B+: current flows out of leg B
        }
        step_t = ticks;
        if (++cal_step == 12U) {
            pwm_trip_all();
            motor_idle();
            state = ST_IDLE;
            cal_done = 1U;
        }
    }
}

static uint16_t bits(uint16_t x) { return (x & 1U) + ((x >> 1) & 1U) + ((x >> 2) & 1U); }

// Main loop: check and report a finished calibration.
void cal_poll(void)
{
    uint16_t j, ok = 1U, seen = 0U;
    if (!cal_done) return;
    cal_done = 0U;
    cli_text("\r\ncal Hall codes at alignments 0..5:");
    for (j = 0U; j < 6U; ++j) {
        uint16_t c = cal_code[j];
        cli_text(" "); cli_int(c);
        if (c == 0U || c == 7U || (seen & (1U << c))) ok = 0U;
        if (bits(c ^ cal_code[(j + 1U) % 6U]) != 1U) ok = 0U;
        seen |= 1U << c;
    }
    cli_text("\r\ncal I_LEG_A at A+: "); cli_num(cal_ia, 2);
    cli_text(" A, I_LEG_B at B+: "); cli_num(cal_ib, 2); cli_text(" A\r\n");
    if (!ok) {
        cli_text("cal FAILED: codes must be six distinct values 1..6, one bit apart in order.\r\n"
                 "Check the Hall wiring and that the wheel turns freely; table unchanged.\r\n");
        return;
    }
    if ((cal_ia < 0.0F ? -cal_ia : cal_ia) < 0.5F * CAL_I ||
        (cal_ib < 0.0F ? -cal_ib : cal_ib) < 0.5F * CAL_I) {
        cli_text("cal FAILED: current too small to read sensor polarity.\r\n");
        return;
    }
    for (j = 0U; j < 8U; ++j) align[j] = -1;
    for (j = 0U; j < 6U; ++j) align[cal_code[j]] = (int16_t)j;
    sign_a = cal_ia > 0.0F ? 1 : -1;
    sign_b = cal_ib > 0.0F ? 1 : -1;
    cli_text("cal OK, table active until reset. To keep it, put in board.h:\r\n#define HALL_ALIGN {");
    for (j = 0U; j < 8U; ++j) { cli_int(align[j]); cli_text(j < 7U ? ", " : "}\r\n"); }
    cli_text("#define SIGN_IA "); cli_int(sign_a);
    cli_text("\r\n#define SIGN_IB "); cli_int(sign_b); cli_text("\r\n");
}

// Open-loop sine drive for bring-up: all three legs switch at 20 kHz with
// duty 0.5 + 0.5 m sin(theta - 120 k deg). No Halls and no current loop, so
// the winding current is set only by m, the motor and the bus; keep m small.
// Amplitude and frequency ramp to the targets; stop (s or space) coasts.
volatile float ol_m, ol_hz;
static float ol_m_ref, ol_hz_ref, ol_theta;

const char *ol_start(float m, float hz)
{
    float hm = hz < 0.0F ? -hz : hz;
    uint16_t i;
    if (mode != MODE_MOTOR) return "not in motor mode";
    if (m < 0.0F || m > OL_M_MAX) return "amplitude outside 0..OL_M_MAX";
    if (hm > OL_HZ_MAX) return "frequency above OL_HZ_MAX";
    if (state == ST_OL) {
        if (hz * ol_hz < 0.0F) return "stop before reversing";
        ol_m_ref = m; ol_hz_ref = hz;
        return 0;
    }
    if (state != ST_IDLE) return "not idle";
    if (meas.vsec < UV_SEC_V) return "V_BAT below UV_SEC_V";
    ol_m_ref = m; ol_hz_ref = hz;
    ol_m = 0.0F; ol_hz = 0.0F; ol_theta = 0.0F;
    for (i = 0U; i < 3U; ++i) pwm_leg(LEG_A + i, LEG_PWM, 0.5F);
    state = ST_OL;
    pwm_release(MASK_MOTOR);
    return 0;
}

static float toward(float x, float ref, float step)
{
    if (x < ref - step) return x + step;
    if (x > ref + step) return x - step;
    return ref;
}

void ol_isr(void)
{
    const float two_pi = 6.2831853F, third = 2.0943951F;
    float ia = meas.ia < 0.0F ? -meas.ia : meas.ia;
    float ib = meas.ib < 0.0F ? -meas.ib : meas.ib;
    uint16_t i;
    if ((ia_used && ia > OL_I_MAX) || ib > OL_I_MAX) {
        fault("open loop: leg current above OL_I_MAX");
        return;
    }
    ol_m = toward(ol_m, ol_m_ref, OL_M_RAMP_S * CTRL_TS);
    ol_hz = toward(ol_hz, ol_hz_ref, OL_HZ_RAMP_S * CTRL_TS);
    ol_theta += two_pi * ol_hz * CTRL_TS;
    if (ol_theta >= two_pi) ol_theta -= two_pi;
    else if (ol_theta < 0.0F) ol_theta += two_pi;
    for (i = 0U; i < 3U; ++i)
        pwm_leg(LEG_A + i, LEG_PWM, 0.5F + 0.5F * ol_m * sinf(ol_theta - third * (float)i));
}
