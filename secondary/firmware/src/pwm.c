// ePWM set-up, legs, phase shift and trips.
//
// Each leg is a complementary pair made from two compares in up-down count:
// high side on while CTR > CMPA, low side on while CTR < CMPB = CMPA - dead time.
// The deadband module is not used, so a leg can also be held low-side-on or
// fully off with the action-qualifier continuous force (loaded at CTR = 0, where
// both of those states match the running PWM, so no transition can overlap).
// At CTR = 0 every running leg has its low side on; a debugger halt stops each
// counter there (EPWM_EMULATION_STOP_AFTER_FULL_CYCLE).
//
// Trips: every CMPSS output reaches ePWM X-BAR TRIP4 -> DCAEVT1 -> one-shot trip
// on all five modules, outputs low. pwm_release() clears the one-shot only on
// the modules the mode needs.
#include "iobc.h"

static const uint32_t base[PWM_COUNT] = {
    EPWM1_BASE, EPWM2_BASE, EPWM5_BASE, EPWM6_BASE, EPWM7_BASE};
static uint16_t prd;                // TBPRD for the current mode
static uint16_t cmpa[PWM_COUNT];

static void set_compare(uint16_t i, float duty)
{
    uint32_t b = base[i];
    uint16_t a;
    if (duty > DUTY_MAX) duty = DUTY_MAX;
    a = (uint16_t)((float)prd * (1.0F - duty));
    // Pulses shorter than about two dead times are dropped (CMPA above TBPRD
    // never matches, so the high side stays off).
    if (duty <= 0.0F || a + DT_TICKS > prd) a = prd + 1U;
    if (a < DT_TICKS + 1U) a = DT_TICKS + 1U;
    // Both compares load at CTR = 0. Write in the order that only ever widens
    // the gap, in case the two writes straddle a load.
    if (a < cmpa[i]) {
        EPWM_setCounterCompareValue(b, EPWM_COUNTER_COMPARE_B, a - DT_TICKS);
        EPWM_setCounterCompareValue(b, EPWM_COUNTER_COMPARE_A, a);
    } else {
        EPWM_setCounterCompareValue(b, EPWM_COUNTER_COMPARE_A, a);
        EPWM_setCounterCompareValue(b, EPWM_COUNTER_COMPARE_B, a - DT_TICKS);
    }
    cmpa[i] = a;
}

void pwm_leg(uint16_t leg, LegState s, float duty)
{
    // AQCSFRC: CSFA bits 1:0, CSFB bits 3:2; 0 = no force, 1 = low, 2 = high.
    // One 16-bit write so A and B change on the same CTR = 0 load.
    static const uint16_t force[3] = {0x5U, 0x9U, 0x0U}; // OFF, LOW, PWM
    set_compare(leg, s == LEG_PWM ? duty : 0.0F);
    HWREGH(base[leg] + EPWM_O_AQCSFRC) = force[s];
}

// Lag of a module behind ePWM1 in time-base counts (0 .. 2*TBPRD-1). In up-down
// count, a lag L <= TBPRD is TBPHS = L counting down after sync; a larger lag is
// a lead of 2*TBPRD - L counting up. (The ~2-count sync delay is not
// compensated: 0.7 deg at 100 kHz.)
static void set_lag(uint32_t b, uint16_t lag)
{
    if (lag == 0U) {
        EPWM_setPhaseShift(b, 0U);
        EPWM_setCountModeAfterSync(b, EPWM_COUNT_MODE_UP_AFTER_SYNC);
    } else if (lag <= prd) {
        EPWM_setPhaseShift(b, lag);
        EPWM_setCountModeAfterSync(b, EPWM_COUNT_MODE_DOWN_AFTER_SYNC);
    } else {
        EPWM_setPhaseShift(b, (uint16_t)(2U * prd - lag));
        EPWM_setCountModeAfterSync(b, EPWM_COUNT_MODE_UP_AFTER_SYNC);
    }
}

// Secondary bridge lag in degrees (0..PHI_MAX_DEG). Leg A lags by phi, leg B by
// phi + 180 deg. Lags are kept away from 0 and TBPRD so the count direction of
// each leg never changes while running (TBPHS and the direction are separate
// writes).
void pwm_dab_phase(float deg)
{
    uint16_t c;
    if (deg < 0.0F) deg = 0.0F;
    if (deg > PHI_MAX_DEG) deg = PHI_MAX_DEG;
    c = (uint16_t)(deg * (float)prd / 180.0F);
    if (c < 1U) c = 1U;
    if (c > prd / 2U) c = prd / 2U;
    if (dab_pol > 0) {
        set_lag(EPWM5_BASE, c);
        set_lag(EPWM6_BASE, (uint16_t)(prd + c));
    } else {
        set_lag(EPWM5_BASE, (uint16_t)(2U * prd - c));
        set_lag(EPWM6_BASE, (uint16_t)(prd - c));
    }
}

void pwm_trip_all(void)
{
    uint16_t i;
    for (i = 0U; i < PWM_COUNT; ++i)
        EPWM_forceTripZoneEvent(base[i], EPWM_TZ_FORCE_EVENT_OST);
}

void pwm_release(uint16_t mask)
{
#ifdef HIL
    (void)mask;             // HIL: phase registers update, outputs stay tripped
#else
    uint16_t i;
    for (i = 0U; i < PWM_COUNT; ++i)
        if (mask & (1U << i))
            EPWM_clearTripZoneFlag(base[i], EPWM_TZ_FLAG_OST | EPWM_TZ_INTERRUPT);
#endif
}

// True when a CMPSS trip has reached the ePWMs since the last clear.
uint16_t pwm_hw_tripped(void)
{
    return (EPWM_getTripZoneFlagStatus(EPWM5_BASE) & EPWM_TZ_FLAG_DCAEVT1) != 0U;
}

void pwm_clear_hw_flags(void)
{
    uint16_t i;
    for (i = 0U; i < PWM_COUNT; ++i)
        EPWM_clearTripZoneFlag(base[i], EPWM_TZ_FLAG_DCAEVT1 | EPWM_TZ_INTERRUPT);
}

// Period, phases and leg states for a mode. Only call with every module tripped.
void pwm_configure(Mode m)
{
    uint16_t i;
    uint32_t hz = (m == MODE_DAB) ? DAB_PWM_HZ : MOTOR_PWM_HZ;
    SysCtl_disablePeripheral(SYSCTL_PERIPH_CLK_TBCLKSYNC);
    prd = (uint16_t)(TBCLK_HZ / (2UL * hz));
    for (i = 0U; i < PWM_COUNT; ++i) {
        EPWM_setTimeBasePeriod(base[i], prd);
        EPWM_setTimeBaseCounter(base[i], 0U);
        cmpa[i] = prd + 1U;
        pwm_leg(i, LEG_OFF, 0.0F);
        if (i != PWM_PA) set_lag(base[i], 0U);
    }
    if (m == MODE_DAB) {
        // Fixed ~50 % legs: CMPA and CMPB straddle TBPRD/2 by half a dead time.
        for (i = 0U; i < PWM_COUNT; ++i) {
            EPWM_setCounterCompareValue(base[i], EPWM_COUNTER_COMPARE_A,
                                       (uint16_t)(prd / 2U + DT_TICKS / 2U));
            EPWM_setCounterCompareValue(base[i], EPWM_COUNTER_COMPARE_B,
                                       (uint16_t)(prd / 2U - DT_TICKS / 2U));
            HWREGH(base[i] + EPWM_O_AQCSFRC) = 0U;
        }
        HWREGH(EPWM7_BASE + EPWM_O_AQCSFRC) = 0x5U;    // leg C unused in DAB
        set_lag(EPWM2_BASE, prd);                       // primary leg B: 180 deg
        pwm_dab_phase(0.0F);
    }
    // Control ISR at CTRL_HZ in both modes: ADC SOC every Nth ePWM5 zero.
    EPWM_setADCTriggerEventPrescale(EPWM5_BASE, EPWM_SOC_A,
                                    (uint16_t)(hz / CTRL_HZ));
    SysCtl_enablePeripheral(SYSCTL_PERIPH_CLK_TBCLKSYNC);
}

void pwm_init(void)
{
    uint16_t i;
    SysCtl_disablePeripheral(SYSCTL_PERIPH_CLK_TBCLKSYNC);
    SysCtl_setEPWMClockDivider(SYSCTL_EPWMCLK_DIV_2);
    for (i = 0U; i < PWM_COUNT; ++i) {
        uint32_t b = base[i];
        EPWM_setEmulationMode(b, EPWM_EMULATION_STOP_AFTER_FULL_CYCLE);
        EPWM_setTimeBaseCounterMode(b, EPWM_COUNTER_MODE_UP_DOWN);
        EPWM_setClockPrescaler(b, EPWM_CLOCK_DIVIDER_1, EPWM_HSCLOCK_DIVIDER_1);
        EPWM_setPeriodLoadMode(b, EPWM_PERIOD_DIRECT_LOAD);
        EPWM_setCounterCompareShadowLoadMode(b, EPWM_COUNTER_COMPARE_A,
                                             EPWM_COMP_LOAD_ON_CNTR_ZERO);
        EPWM_setCounterCompareShadowLoadMode(b, EPWM_COUNTER_COMPARE_B,
                                             EPWM_COMP_LOAD_ON_CNTR_ZERO);
        EPWM_setActionQualifierContSWForceShadowMode(b, EPWM_AQ_SW_SH_LOAD_ON_CNTR_ZERO);
        EPWM_setActionQualifierAction(b, EPWM_AQ_OUTPUT_A, EPWM_AQ_OUTPUT_HIGH,
                                      EPWM_AQ_OUTPUT_ON_TIMEBASE_UP_CMPA);
        EPWM_setActionQualifierAction(b, EPWM_AQ_OUTPUT_A, EPWM_AQ_OUTPUT_LOW,
                                      EPWM_AQ_OUTPUT_ON_TIMEBASE_DOWN_CMPA);
        EPWM_setActionQualifierAction(b, EPWM_AQ_OUTPUT_B, EPWM_AQ_OUTPUT_LOW,
                                      EPWM_AQ_OUTPUT_ON_TIMEBASE_UP_CMPB);
        EPWM_setActionQualifierAction(b, EPWM_AQ_OUTPUT_B, EPWM_AQ_OUTPUT_HIGH,
                                      EPWM_AQ_OUTPUT_ON_TIMEBASE_DOWN_CMPB);
        // Trip: both outputs low on the one-shot and while DCAEVT1 is active.
        EPWM_setTripZoneAction(b, EPWM_TZ_ACTION_EVENT_TZA, EPWM_TZ_ACTION_LOW);
        EPWM_setTripZoneAction(b, EPWM_TZ_ACTION_EVENT_TZB, EPWM_TZ_ACTION_LOW);
        EPWM_setTripZoneAction(b, EPWM_TZ_ACTION_EVENT_DCAEVT1, EPWM_TZ_ACTION_LOW);
        EPWM_setTripZoneAction(b, EPWM_TZ_ACTION_EVENT_DCAEVT2, EPWM_TZ_ACTION_DISABLE);
        EPWM_setTripZoneAction(b, EPWM_TZ_ACTION_EVENT_DCBEVT1, EPWM_TZ_ACTION_DISABLE);
        EPWM_setTripZoneAction(b, EPWM_TZ_ACTION_EVENT_DCBEVT2, EPWM_TZ_ACTION_DISABLE);
        EPWM_selectDigitalCompareTripInput(b, EPWM_DC_TRIP_TRIPIN4, EPWM_DC_TYPE_DCAH);
        EPWM_setTripZoneDigitalCompareEventCondition(b, EPWM_TZ_DC_OUTPUT_A1,
                                                     EPWM_TZ_EVENT_DCXH_HIGH);
        EPWM_setDigitalCompareEventSource(b, EPWM_DC_MODULE_A, EPWM_DC_EVENT_1,
                                          EPWM_DC_EVENT_SOURCE_ORIG_SIGNAL);
        EPWM_setDigitalCompareEventSyncMode(b, EPWM_DC_MODULE_A, EPWM_DC_EVENT_1,
                                            EPWM_DC_EVENT_INPUT_NOT_SYNCED);
        EPWM_enableTripZoneSignals(b, EPWM_TZ_SIGNAL_DCAEVT1);
        EPWM_forceTripZoneEvent(b, EPWM_TZ_FORCE_EVENT_OST);
        if (i == PWM_PA) {
            EPWM_setSyncInPulseSource(b, EPWM_SYNC_IN_PULSE_SRC_DISABLE);
            EPWM_enableSyncOutPulseSource(b, EPWM_SYNC_OUT_PULSE_ON_CNTR_ZERO);
            EPWM_disablePhaseShiftLoad(b);
        } else {
            EPWM_setSyncInPulseSource(b, EPWM_SYNC_IN_PULSE_SRC_SYNCOUT_EPWM1);
            EPWM_enablePhaseShiftLoad(b);
        }
    }
    EPWM_setADCTriggerSource(EPWM5_BASE, EPWM_SOC_A, EPWM_SOC_TBCTR_ZERO);
    EPWM_enableADCTrigger(EPWM5_BASE, EPWM_SOC_A);
    pwm_configure(MODE_MOTOR);      // also re-enables TBCLKSYNC

    // Outputs reach the pins only after the one-shot trip is set.
    GPIO_setPinConfig(GPIO_0_EPWM1_A);  GPIO_setPinConfig(GPIO_1_EPWM1_B);
    GPIO_setPinConfig(GPIO_2_EPWM2_A);  GPIO_setPinConfig(GPIO_3_EPWM2_B);
    GPIO_setPinConfig(GPIO_8_EPWM5_A);  GPIO_setPinConfig(GPIO_9_EPWM5_B);
    GPIO_setPinConfig(GPIO_10_EPWM6_A); GPIO_setPinConfig(GPIO_11_EPWM6_B);
    GPIO_setPinConfig(GPIO_12_EPWM7_A); GPIO_setPinConfig(GPIO_13_EPWM7_B);
}
