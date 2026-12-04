// IOBC Rev N, CPU1. Secondary board (motor inverter and DAB secondary) and, in
// DAB mode, a second Rev N board as the DAB primary, both from one LaunchPad.
// Design and limits: secondary/firmware/README.md.
//
// Every bridge starts tripped. The control ISR runs at CTRL_HZ from the ADC
// (triggered by ePWM5); the main loop handles serial commands, telemetry and
// mode transfer. Hardware trips (CMPSS -> ePWM one-shot) work without either.
#include "iobc.h"

volatile Meas meas, meas_f;
volatile State state = ST_IDLE;
volatile Mode mode = MODE_MOTOR;
volatile uint32_t ticks, hall_change_tick;
volatile uint16_t telemetry_on = 1U;
volatile uint32_t isr_cycles, isr_max;
volatile float ipk_a, ipk_b, ipk_c;

static volatile const char *fault_why, *note;
static volatile uint16_t fault_trips, fault_shown = 1U;
static volatile uint16_t zeroing;   // 1 = summing, 2 = done
static float zsum[3];
static uint16_t zn;
static uint32_t transfer_t;
static Mode transfer_to;

#define ZERO_SAMPLES 2048U

static const char *const state_names[] = {
    "IDLE", "FAULT", "TRANSFER", "MOTOR", "CAL", "DAB_OPEN", "DAB_CHG", "OPENLOOP"};

uint16_t hall_read(void)
{
    return (uint16_t)(GPIO_readPin(PIN_HALL_A) | (GPIO_readPin(PIN_HALL_B) << 1) |
                      (GPIO_readPin(PIN_HALL_C) << 2));
}

// After a trip, put the outputs in a neutral state so that the next start
// never runs a cycle of the old duty or phase (compares load at CTR = 0).
static void outputs_idle(void)
{
    if (mode == MODE_MOTOR) motor_idle();
    else pwm_dab_phase(0.0F);
}

void fault(const char *why)
{
    pwm_trip_all();
    outputs_idle();
    if (state == ST_FAULT) return;
    state = ST_FAULT;
    fault_why = why;
    fault_trips = sense_trip_latched();
    fault_shown = 0U;
}

void stop_run(const char *why)
{
    pwm_trip_all();
    outputs_idle();
    if (state != ST_FAULT && state != ST_TRANSFER) state = ST_IDLE;
    note = why;
}

__interrupt void control_isr(void)
{
    static uint16_t last_hall = 0xFFFFU;
    const float a = 0.01F;              // telemetry low-pass, ~5 ms
    uint32_t t0 = CPUTimer_getTimerCount(CPUTIMER1_BASE);  // counts down at SYSCLK
    uint16_t n = 0U;
    Meas m;

    while (!ADC_getInterruptStatus(ADCC_BASE, ADC_INT_NUMBER1) && ++n < 200U) {}
    sense_read(&m);
    m.hall = hall_read();
#ifdef HIL
    hil_step(&m);
#endif
    meas = m;
    dab_track(m.vpri);
    ++ticks;
    {   // peak hold for `ipk`, every cycle; leg C from KCL (no sensor)
        float c = -(m.ia + m.ib);
        float aa = m.ia < 0.0F ? -m.ia : m.ia, ab = m.ib < 0.0F ? -m.ib : m.ib;
        if (c < 0.0F) c = -c;
        if (aa > ipk_a) ipk_a = aa;
        if (ab > ipk_b) ipk_b = ab;
        if (c > ipk_c) ipk_c = c;
    }

    if (m.hall != last_hall) {
        uint32_t dt = ticks - hall_change_tick;
        motor_hz = (last_hall != 0xFFFFU && dt) ? (float)CTRL_HZ / (6.0F * (float)dt) : 0.0F;
        hall_change_tick = ticks;
        last_hall = m.hall;
    } else if (ticks - hall_change_tick > CTRL_HZ / 2UL) {
        motor_hz = 0.0F;
    }
    meas_f.ia += a * (m.ia - meas_f.ia);
    meas_f.ib += a * (m.ib - meas_f.ib);
    meas_f.ibat += a * (m.ibat - meas_f.ibat);
    meas_f.vsec += a * (m.vsec - meas_f.vsec);
    meas_f.vpri += a * (m.vpri - meas_f.vpri);
    meas_f.hall = m.hall;

    if (zeroing == 1U) {
        zsum[0] += m.ia; zsum[1] += m.ib; zsum[2] += m.ibat;
        if (++zn >= ZERO_SAMPLES) zeroing = 2U;
    }

#ifndef HIL
    if (pwm_hw_tripped()) fault("hardware trip");
#endif
    if (state >= ST_MOTOR) {
        if (m.vsec > SOFT_OV_V) fault("V_BAT above SOFT_OV_V");
        else if (m.vsec < UV_SEC_V) fault("V_BAT below UV_SEC_V");
    }
    switch (state) {
    case ST_MOTOR:    motor_isr(); break;
    case ST_CAL:      cal_isr(); break;
    case ST_OL:       ol_isr(); break;
    case ST_DAB_OPEN:
    case ST_DAB_CHG:  dab_isr(); break;
    default: break;
    }

    ADC_clearInterruptStatus(ADCA_BASE, ADC_INT_NUMBER1);
    ADC_clearInterruptStatus(ADCC_BASE, ADC_INT_NUMBER1);
    if (ADC_getInterruptOverflowStatus(ADCA_BASE, ADC_INT_NUMBER1)) {
        ADC_clearInterruptOverflowStatus(ADCA_BASE, ADC_INT_NUMBER1);
        ADC_clearInterruptStatus(ADCA_BASE, ADC_INT_NUMBER1);
    }
    Interrupt_clearACKGroup(INTERRUPT_ACK_GROUP1);
    isr_cycles = t0 - CPUTimer_getTimerCount(CPUTIMER1_BASE);
    if (isr_cycles > isr_max) isr_max = isr_cycles;
}

// Current-sensor zeros, measured with the bridges off.
const char *zero_start(void)
{
    if (state != ST_IDLE && state != ST_FAULT) return "stop first";
    zsum[0] = zsum[1] = zsum[2] = 0.0F; zn = 0U;
    zeroing = 1U;
    return 0;
}

static void zero_finish(void)
{
    static const char *const names[3] = {"I_LEG_A", "I_LEG_B", "I_BAT"};
    float z[3];
    uint16_t i;
    sense_get_zero(&z[0], &z[1], &z[2]);
    zeroing = 0U;
    cli_text("zero (V):");
    for (i = 0U; i < 3U; ++i) {
        float v = z[i] + zsum[i] / (float)ZERO_SAMPLES * ISENSE_V_PER_A;
        float e = v - ISENSE_ZERO_V;
        cli_text(" "); cli_text(names[i]); cli_text(" "); cli_num(v, 4);
        if (e > ZERO_TOL_V || e < -ZERO_TOL_V) {
            cli_text(" (out of range, nominal kept)");
            v = ISENSE_ZERO_V;
        }
        z[i] = v;
    }
    cli_text("\r\n");
    sense_set_zero(z[0], z[1], z[2]);
    sense_clear_latches();
    pwm_clear_hw_flags();
}

// Relays move only with both bridges off, the motor stopped and currents near
// zero. K_XFMR_CMD: 0 = motor (NC), 1 = transformer (NO).
const char *mode_request(Mode m)
{
    if (state != ST_IDLE) return "stop (and clear any fault) first";
    if (m == mode) return "already in that mode";
    if (ticks - hall_change_tick < (uint32_t)TRANSFER_STILL_MS * (CTRL_HZ / 1000UL))
        return "motor still turning (Halls changing)";
    if ((ia_used && (meas_f.ia > TRANSFER_I || meas_f.ia < -TRANSFER_I)) ||
        meas_f.ib > TRANSFER_I || meas_f.ib < -TRANSFER_I)
        return "leg current not settled";
    pwm_trip_all();
    GPIO_writePin(PIN_K_XFMR, m == MODE_DAB ? 1U : 0U);
    transfer_to = m;
    transfer_t = ticks;
    state = ST_TRANSFER;
    return 0;
}

static void transfer_poll(void)
{
    if (state != ST_TRANSFER ||
        ticks - transfer_t < (uint32_t)RELAY_SETTLE_MS * (CTRL_HZ / 1000UL)) return;
    pwm_configure(transfer_to);
    mode = transfer_to;
    sense_primary_trip(mode == MODE_DAB);
    sense_clear_latches();
    pwm_clear_hw_flags();
    state = ST_IDLE;
    cli_text(mode == MODE_DAB ? "mode: DAB (relays on transformer)\r\n"
                              : "mode: motor (relays on motor)\r\n");
}

const char *clear_fault(void)
{
    uint16_t live, i;
    if (state != ST_FAULT) return "no fault";
#ifdef HIL
    live = 0U;              // comparator inputs float without the board
#else
    live = sense_trip_live();
#endif
    if (live) {
        cli_text("still active:");
        for (i = 0U; i < 8U; ++i)
            if (live & (1U << i)) { cli_text(" "); cli_text(trip_names[i]); }
        cli_text("\r\n");
        return "fault not cleared";
    }
    sense_clear_latches();
    pwm_clear_hw_flags();
    outputs_idle();
    // A fault during a transfer leaves the relay command ahead of the mode.
    GPIO_writePin(PIN_K_XFMR, mode == MODE_DAB ? 1U : 0U);
    state = ST_IDLE;
    return 0;
}

static void report(void)
{
    uint16_t i;
    if (!fault_shown) {
        fault_shown = 1U;
        cli_text("\r\nFAULT: "); cli_text((const char *)fault_why);
        for (i = 0U; i < 8U; ++i)
            if (fault_trips & (1U << i)) { cli_text(" "); cli_text(trip_names[i]); }
        cli_text("\r\n");
    }
    if (note) {
        cli_text("\r\n"); cli_text((const char *)note); cli_text("\r\n");
        note = 0;
    }
}

static void telemetry(void)
{
    static uint32_t last;
    if (!telemetry_on || ticks - last < CTRL_HZ / 5UL) return;
    last = ticks;
    cli_text(mode == MODE_DAB ? "DAB " : "MOT ");
    cli_text(state_names[state]);
    cli_text(" V="); cli_num(meas_f.vsec, 2);
    if (mode == MODE_DAB) { cli_text(" VP="); cli_num(meas_f.vpri, 2); }
    if (ia_used) { cli_text(" IA="); cli_num(meas_f.ia, 2); }
    else cli_text(" IA=off");
    cli_text(" IB="); cli_num(meas_f.ib, 2);
    cli_text(" IBAT="); cli_num(meas_f.ibat, 2);
    if (mode == MODE_MOTOR) {
        cli_text(" H="); cli_int(meas_f.hall);
        cli_text(" HZ="); cli_num(motor_hz, 1);
        if (state == ST_OL) {
            cli_text(" OLHZ="); cli_num(ol_hz, 1);
            cli_text(" M="); cli_num(ol_m, 3);
        } else {
            cli_text(" D="); cli_num(motor_duty, 3);
        }
    } else {
        cli_text(" PH="); cli_num(dab_phi_tel, 1);
        if (dab_src == SRC_MATRIX) {
            cli_text(" LPK="); cli_num(line_pk, 1);
            cli_text(" IAVG="); cli_num(dab_iavg, 3);
            cli_text(" VAVG="); cli_num(dab_vavg, 2);
        }
    }
    cli_text("\r\n");
}

static void gpio_init(void)
{
    static const uint32_t hall_cfg[3] = {GPIO_91_GPIO91, GPIO_92_GPIO92, GPIO_93_GPIO93};
    static const uint16_t hall_pin[3] = {PIN_HALL_A, PIN_HALL_B, PIN_HALL_C};
    uint16_t i;
    GPIO_writePin(PIN_K_XFMR, 0U);              // motor
    GPIO_setPadConfig(PIN_K_XFMR, GPIO_PIN_TYPE_STD);
    GPIO_setPinConfig(GPIO_23_GPIO23);
    GPIO_setDirectionMode(PIN_K_XFMR, GPIO_DIR_MODE_OUT);
    // Halls are push-pull (SN74LV14A through 2.2 kohm): no pull-up.
    // 3 samples 200 ns apart on top of the board's 1 kohm / 4.7 nF filter.
    for (i = 0U; i < 3U; ++i) {
        GPIO_setPinConfig(hall_cfg[i]);
        GPIO_setDirectionMode(hall_pin[i], GPIO_DIR_MODE_IN);
        GPIO_setPadConfig(hall_pin[i], GPIO_PIN_TYPE_STD);
        GPIO_setQualificationMode(hall_pin[i], GPIO_QUAL_3SAMPLE);
        GPIO_setQualificationPeriod(hall_pin[i], 40U);
    }
}

int main(void)
{
    Device_init();
    Device_initGPIO();
    Interrupt_initModule();
    Interrupt_initVectorTable();
    gpio_init();
    sense_init();
    pwm_init();                     // all modules tripped; starts the time bases
    sense_primary_trip(false);
    cli_init();
    // CPU timer 1 free-runs at SYSCLK to time the control ISR.
    CPUTimer_setPreScaler(CPUTIMER1_BASE, 0U);
    CPUTimer_setPeriod(CPUTIMER1_BASE, 0xFFFFFFFFUL);
    CPUTimer_reloadTimerCounter(CPUTIMER1_BASE);
    CPUTimer_startTimer(CPUTIMER1_BASE);

    Interrupt_register(INT_ADCA1, &control_isr);
    ADC_clearInterruptOverflowStatus(ADCA_BASE, ADC_INT_NUMBER1);
    ADC_clearInterruptStatus(ADCA_BASE, ADC_INT_NUMBER1);
    ADC_clearInterruptStatus(ADCC_BASE, ADC_INT_NUMBER1);
    Interrupt_enable(INT_ADCA1);
    EINT;
    ERTM;

    cli_text("\r\nIOBC Rev N CPU1. All bridges off, motor mode. Type h for help.\r\n");
#ifdef HIL
    cli_text("HIL BUILD: battery and DAB readings are simulated; gates stay off; motor commands disabled.\r\n");
#endif
    zero_start();
    while (zeroing != 2U) {}
    zero_finish();
    // Comparators can latch while they start up; clear that unless still active.
    if (state == ST_FAULT && clear_fault() == 0) fault_shown = 1U;

    for (;;) {
        cli_poll();
        if (zeroing == 2U) zero_finish();
        transfer_poll();
        cal_poll();
        report();
        telemetry();
    }
}
