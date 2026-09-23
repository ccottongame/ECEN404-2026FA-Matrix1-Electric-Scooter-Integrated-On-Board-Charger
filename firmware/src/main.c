// IOBC P2, CPU1 RAM increment 1. No bridge-enable or trip-clear command exists.
// Device startup and peripheral APIs come from installed C2000Ware 6.00.01.00.
#include "driverlib.h"
#include "device.h"

#define PWM_HZ 20000UL
#define TBCLK_HZ (DEVICE_SYSCLK_FREQ / 2UL)
#define DEADTIME_TICKS (TBCLK_HZ / 2000000UL) // 500 ns at full-cycle DB clock
#define ADC_ACQ_CYCLES (DEVICE_SYSCLK_FREQ / 400000UL) // 2.5 us, <=512

static const uint32_t pwm[] = {EPWM5_BASE, EPWM6_BASE, EPWM7_BASE};
volatile uint16_t raw_adc[5]; // I_A, I_B, I_C, I_BAT, V_BUS
volatile uint32_t heartbeat;
volatile uint16_t external_fault;

static void serial_text(const char *s)
{
    while (*s) SCI_writeCharBlockingFIFO(SCIA_BASE, (uint16_t)*s++);
}

static void serial_uint(uint16_t x)
{
    char digits[6]; uint16_t n = 0U;
    do { digits[n++] = (char)('0' + x % 10U); x /= 10U; } while (x);
    while (n) SCI_writeCharBlockingFIFO(SCIA_BASE, (uint16_t)digits[--n]);
}

static void serial_init(void)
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

static void pwm_init_disabled(void)
{
    uint16_t i;
    SysCtl_disablePeripheral(SYSCTL_PERIPH_CLK_TBCLKSYNC);
    SysCtl_setEPWMClockDivider(SYSCTL_EPWMCLK_DIV_2);
    GPIO_setPinConfig(GPIO_18_GPIO18);
    GPIO_writePin(18U, 0U);
    GPIO_setDirectionMode(18U, GPIO_DIR_MODE_OUT);
    GPIO_setPinConfig(GPIO_32_GPIO32);
    GPIO_setDirectionMode(32U, GPIO_DIR_MODE_IN);
    GPIO_setPadConfig(32U, GPIO_PIN_TYPE_PULLUP);
    GPIO_setQualificationMode(32U, GPIO_QUAL_ASYNC);
    XBAR_setInputPin(INPUTXBAR_BASE, XBAR_INPUT1, 32U);
    for (i = 0U; i < 3U; ++i) {
        uint32_t p = pwm[i];
        EPWM_setTimeBaseCounterMode(p, EPWM_COUNTER_MODE_UP_DOWN);
        EPWM_setClockPrescaler(p, EPWM_CLOCK_DIVIDER_1, EPWM_HSCLOCK_DIVIDER_1);
        EPWM_setTimeBasePeriod(p, (uint16_t)(TBCLK_HZ / (2UL * PWM_HZ)));
        EPWM_setTimeBaseCounter(p, 0U);
        EPWM_disablePhaseShiftLoad(p);
        EPWM_setCounterCompareValue(p, EPWM_COUNTER_COMPARE_A,
                                   (uint16_t)(TBCLK_HZ / (4UL * PWM_HZ)));
        EPWM_setActionQualifierAction(p, EPWM_AQ_OUTPUT_A, EPWM_AQ_OUTPUT_HIGH,
                                     EPWM_AQ_OUTPUT_ON_TIMEBASE_UP_CMPA);
        EPWM_setActionQualifierAction(p, EPWM_AQ_OUTPUT_A, EPWM_AQ_OUTPUT_LOW,
                                     EPWM_AQ_OUTPUT_ON_TIMEBASE_DOWN_CMPA);
        EPWM_setRisingEdgeDeadBandDelayInput(p, EPWM_DB_INPUT_EPWMA);
        EPWM_setFallingEdgeDeadBandDelayInput(p, EPWM_DB_INPUT_EPWMA);
        EPWM_setDeadBandDelayMode(p, EPWM_DB_RED, true);
        EPWM_setDeadBandDelayMode(p, EPWM_DB_FED, true);
        EPWM_setDeadBandDelayPolarity(p, EPWM_DB_RED, EPWM_DB_POLARITY_ACTIVE_HIGH);
        EPWM_setDeadBandDelayPolarity(p, EPWM_DB_FED, EPWM_DB_POLARITY_ACTIVE_LOW);
        EPWM_setDeadBandCounterClock(p, EPWM_DB_COUNTER_CLOCK_FULL_CYCLE);
        EPWM_setRisingEdgeDelayCount(p, DEADTIME_TICKS);
        EPWM_setFallingEdgeDelayCount(p, DEADTIME_TICKS);
        EPWM_setTripZoneAction(p, EPWM_TZ_ACTION_EVENT_TZA, EPWM_TZ_ACTION_LOW);
        EPWM_setTripZoneAction(p, EPWM_TZ_ACTION_EVENT_TZB, EPWM_TZ_ACTION_LOW);
        EPWM_enableTripZoneSignals(p, EPWM_TZ_SIGNAL_OSHT1 | EPWM_TZ_SIGNAL_DCAEVT1);
        EPWM_selectDigitalCompareTripInput(p, EPWM_DC_TRIP_TRIPIN4,
                                          EPWM_DC_TYPE_DCAH);
        EPWM_setTripZoneDigitalCompareEventCondition(p, EPWM_TZ_DC_OUTPUT_A1,
                                                    EPWM_TZ_EVENT_DCXH_HIGH);
        EPWM_setDigitalCompareEventSource(p, EPWM_DC_MODULE_A, EPWM_DC_EVENT_1,
                                         EPWM_DC_EVENT_SOURCE_ORIG_SIGNAL);
        EPWM_setDigitalCompareEventSyncMode(p, EPWM_DC_MODULE_A, EPWM_DC_EVENT_1,
                                           EPWM_DC_EVENT_INPUT_NOT_SYNCED);
        EPWM_forceTripZoneEvent(p, EPWM_TZ_FORCE_EVENT_OST);
    }
    // Trip is asserted before the pins are handed to ePWM.
    GPIO_setPinConfig(GPIO_8_EPWM5_A); GPIO_setPinConfig(GPIO_9_EPWM5_B);
    GPIO_setPinConfig(GPIO_10_EPWM6_A); GPIO_setPinConfig(GPIO_11_EPWM6_B);
    GPIO_setPinConfig(GPIO_12_EPWM7_A); GPIO_setPinConfig(GPIO_13_EPWM7_B);
    SysCtl_enablePeripheral(SYSCTL_PERIPH_CLK_TBCLKSYNC);
}

static uint16_t current_dac(float amps)
{
    // Provisional nominal calibration; replace only with recorded measurements.
    float v = (1.65F + 0.025F * amps) * (1000.0F / 1150.0F);
    return (uint16_t)(v * (4096.0F / 3.3F) + 0.5F);
}

static void comparator_window(uint32_t base, float amps)
{
    CMPSS_configHighComparator(base, CMPSS_INSRC_DAC);
    CMPSS_configLowComparator(base, CMPSS_INSRC_DAC | CMPSS_INV_INVERTED);
    CMPSS_configDAC(base, CMPSS_DACREF_VDDA | CMPSS_DACVAL_SYSCLK |
                         CMPSS_DACSRC_SHDW);
    CMPSS_setDACValueHigh(base, current_dac(amps));
    CMPSS_setDACValueLow(base, current_dac(-amps));
    // TI warns that shared ADC/CMPSS pins can produce a <=50 ns sample glitch.
    // Four of five 20 ns samples reject that pulse; steady fault delay <=80 ns.
    CMPSS_configFilterHigh(base, 3U, 5U, 4U);
    CMPSS_configFilterLow(base, 3U, 5U, 4U);
    CMPSS_enableModule(base);
    CMPSS_initFilterHigh(base);
    CMPSS_initFilterLow(base);
    CMPSS_configOutputsHigh(base, CMPSS_TRIP_FILTER);
    CMPSS_configOutputsLow(base, CMPSS_TRIP_FILTER);
}

static void current_trip_init(void)
{
    GPIO_setAnalogMode(231U, GPIO_ANALOG_ENABLED); // A4
    GPIO_setAnalogMode(208U, GPIO_ANALOG_ENABLED); // B7
    GPIO_setAnalogMode(198U, GPIO_ANALOG_ENABLED); // C7
    GPIO_setAnalogMode(213U, GPIO_ANALOG_ENABLED); // A10
    GPIO_setAnalogMode(203U, GPIO_ANALOG_ENABLED); // C6
    // F28P65x pin/mux table: A4=2P0, B7=7P2, C7=11P1, A10=8P1.
    ASysCtl_selectCMPHPMux(ASYSCTL_CMPHPMUX_SELECT_2, 0U);
    ASysCtl_selectCMPLPMux(ASYSCTL_CMPLPMUX_SELECT_2, 0U);
    ASysCtl_selectCMPHPMux(ASYSCTL_CMPHPMUX_SELECT_7, 2U);
    ASysCtl_selectCMPLPMux(ASYSCTL_CMPLPMUX_SELECT_7, 2U);
    ASysCtl_selectCMPHPMux(ASYSCTL_CMPHPMUX_SELECT_11, 1U);
    ASysCtl_selectCMPLPMux(ASYSCTL_CMPLPMUX_SELECT_11, 1U);
    ASysCtl_selectCMPHPMux(ASYSCTL_CMPHPMUX_SELECT_8, 1U);
    ASysCtl_selectCMPLPMux(ASYSCTL_CMPLPMUX_SELECT_8, 1U);
    comparator_window(CMPSS2_BASE, 20.0F);
    comparator_window(CMPSS7_BASE, 20.0F);
    comparator_window(CMPSS11_BASE, 20.0F);
    comparator_window(CMPSS8_BASE, 15.0F);
    XBAR_setEPWMMuxConfig(XBAR_TRIP4, XBAR_EPWM_MUX02_CMPSS2_CTRIPH);
    XBAR_setEPWMMuxConfig(XBAR_TRIP4, XBAR_EPWM_MUX03_CMPSS2_CTRIPL);
    XBAR_setEPWMMuxConfig(XBAR_TRIP4, XBAR_EPWM_MUX12_CMPSS7_CTRIPH);
    XBAR_setEPWMMuxConfig(XBAR_TRIP4, XBAR_EPWM_MUX13_CMPSS7_CTRIPL);
    XBAR_setEPWMMuxConfig(XBAR_TRIP4, XBAR_EPWM_MUX62_CMPSS11_CTRIPH);
    XBAR_setEPWMMuxConfig(XBAR_TRIP4, XBAR_EPWM_MUX63_CMPSS11_CTRIPL);
    XBAR_setEPWMMuxConfig(XBAR_TRIP4, XBAR_EPWM_MUX14_CMPSS8_CTRIPH);
    XBAR_setEPWMMuxConfig(XBAR_TRIP4, XBAR_EPWM_MUX15_CMPSS8_CTRIPL);
    XBAR_enableEPWMMux(XBAR_TRIP4, XBAR_MUX02 | XBAR_MUX03 | XBAR_MUX12 |
                      XBAR_MUX13 | XBAR_MUX62 | XBAR_MUX63 | XBAR_MUX14 | XBAR_MUX15);
}

static void adc_init(void)
{
    uint16_t i; const uint32_t adc[] = {ADCA_BASE, ADCB_BASE, ADCC_BASE};
    for (i = 0U; i < 3U; ++i) {
        ADC_setPrescaler(adc[i], ADC_CLK_DIV_4_0);
        ADC_setMode(adc[i], ADC_RESOLUTION_12BIT, ADC_MODE_SINGLE_ENDED);
        ADC_setInterruptPulseMode(adc[i], ADC_PULSE_END_OF_CONV);
        ADC_enableConverter(adc[i]);
    }
    ADC_setupSOC(ADCA_BASE, ADC_SOC_NUMBER0, ADC_TRIGGER_SW_ONLY, ADC_CH_ADCIN4, ADC_ACQ_CYCLES);
    ADC_setupSOC(ADCA_BASE, ADC_SOC_NUMBER1, ADC_TRIGGER_SW_ONLY, ADC_CH_ADCIN10, ADC_ACQ_CYCLES);
    ADC_setupSOC(ADCB_BASE, ADC_SOC_NUMBER0, ADC_TRIGGER_SW_ONLY, ADC_CH_ADCIN7, ADC_ACQ_CYCLES);
    ADC_setupSOC(ADCC_BASE, ADC_SOC_NUMBER0, ADC_TRIGGER_SW_ONLY, ADC_CH_ADCIN7, ADC_ACQ_CYCLES);
    ADC_setupSOC(ADCC_BASE, ADC_SOC_NUMBER1, ADC_TRIGGER_SW_ONLY, ADC_CH_ADCIN6, ADC_ACQ_CYCLES);
    DEVICE_DELAY_US(500000U);
}

int main(void)
{
    uint16_t i;
    Device_init(); Device_initGPIO();
    Interrupt_initModule(); Interrupt_initVectorTable();
    pwm_init_disabled(); current_trip_init(); adc_init(); serial_init();
    serial_text("IOBC P2 CPU1 RAM: ENABLE=0, all PWM one-shot trips held; raw ADC only\r\n");
    for (;;) {
        ADC_forceSOC(ADCA_BASE, ADC_SOC_NUMBER0);
        ADC_forceSOC(ADCA_BASE, ADC_SOC_NUMBER1);
        ADC_forceSOC(ADCB_BASE, ADC_SOC_NUMBER0);
        ADC_forceSOC(ADCC_BASE, ADC_SOC_NUMBER0);
        ADC_forceSOC(ADCC_BASE, ADC_SOC_NUMBER1);
        DEVICE_DELAY_US(100U); // Increment 1 telemetry, not synchronized current control.
        raw_adc[0] = ADC_readResult(ADCARESULT_BASE, ADC_SOC_NUMBER0);
        raw_adc[1] = ADC_readResult(ADCBRESULT_BASE, ADC_SOC_NUMBER0);
        raw_adc[2] = ADC_readResult(ADCCRESULT_BASE, ADC_SOC_NUMBER0);
        raw_adc[3] = ADC_readResult(ADCARESULT_BASE, ADC_SOC_NUMBER1);
        raw_adc[4] = ADC_readResult(ADCCRESULT_BASE, ADC_SOC_NUMBER1);
        external_fault = (uint16_t)!GPIO_readPin(32U);
        ++heartbeat; serial_text("ADC ");
        for (i = 0U; i < 5U; ++i) { serial_uint(raw_adc[i]); serial_text(" "); }
        serial_text("FAULT="); serial_uint(external_fault); serial_text(" OFF\r\n");
        DEVICE_DELAY_US(100000U);
    }
}
