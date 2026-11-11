// ADC sampling and CMPSS trips.
//
// ADC (triggered by ePWM5 SOCA, ISR on ADCA INT1):
//   ADCA SOC0 A4  I_LEG_A       ADCA SOC1 A10 I_BAT
//   ADCB SOC0 B7  I_LEG_B
//   ADCC SOC0 C6  V_BAT (sec)   ADCC SOC1 C14 V_BAT (primary, pin A14/B14/C14)
// CMPSS (pin mux from the F28P65x CMPSS input table):
//   CMPSS2 HP0/LP0 I_LEG_A, CMPSS7 HP2/LP2 I_LEG_B, CMPSS8 HP1/LP1 I_BAT,
//   CMPSS10 HP1 V_BAT (sec), CMPSS4 HP0 V_BAT (primary; DAB mode only, since
//   the pin floats when the primary ribbon is not connected).
#include "iobc.h"

typedef struct { uint32_t base; float trip; } Comp;
static const Comp comp[5] = {
    {CMPSS2_BASE, TRIP_I_LEG}, {CMPSS7_BASE, TRIP_I_LEG}, {CMPSS8_BASE, TRIP_I_BAT},
    {CMPSS10_BASE, TRIP_V_SEC}, {CMPSS4_BASE, TRIP_V_PRI}};
// Levels in use: ileg (both legs), ibat, vsec, vpri. Start at the board.h
// values; `set trip` can only lower them, for testing, and reset restores them.
static float level[4] = {TRIP_I_LEG, TRIP_I_BAT, TRIP_V_SEC, TRIP_V_PRI};
static const float level_max[4] = {TRIP_I_LEG, TRIP_I_BAT, TRIP_V_SEC, TRIP_V_PRI};
const char *const level_names[4] = {"ileg", "ibat", "vsec", "vpri"};

const char *const trip_names[8] = {
    "I_LEG_A+", "I_LEG_A-", "I_LEG_B+", "I_LEG_B-", "I_BAT+", "I_BAT-", "V_SEC", "V_PRI"};

static float zero[3] = {ISENSE_ZERO_V, ISENSE_ZERO_V, ISENSE_ZERO_V};
volatile uint16_t ia_used = 1U;

static uint16_t dac(float v)
{
    float c = v * (4096.0F / DAC_VREF) + 0.5F;
    if (c < 0.0F) c = 0.0F;
    if (c > 4095.0F) c = 4095.0F;
    return (uint16_t)c;
}

static void comparator(uint32_t b, bool low)
{
    CMPSS_configHighComparator(b, CMPSS_INSRC_DAC);
    CMPSS_configDAC(b, CMPSS_DACREF_VDDA | CMPSS_DACVAL_SYSCLK | CMPSS_DACSRC_SHDW);
    // Sample every 20 SYSCLK (100 ns); 15 of 20 samples: about 1.5-2 us.
    // Stands in for the RC filter left off the LaunchPad end, and rejects the
    // <= 50 ns glitch TI notes on pins shared between ADC and CMPSS. Lengthened
    // from 0.5 us on 5 Nov 2026: about 1 us of ringing at each switching edge
    // false-tripped a 2 A leg-current level on the first edge.
    CMPSS_configFilterHigh(b, 19U, 20U, 15U);
    CMPSS_configOutputsHigh(b, CMPSS_TRIP_FILTER);
    if (low) {
        CMPSS_configLowComparator(b, CMPSS_INSRC_DAC | CMPSS_INV_INVERTED);
        CMPSS_configFilterLow(b, 19U, 20U, 15U);
        CMPSS_configOutputsLow(b, CMPSS_TRIP_FILTER);
    }
    CMPSS_enableModule(b);
    CMPSS_initFilterHigh(b);
    if (low) CMPSS_initFilterLow(b);
}

// Current thresholds follow the measured zeros.
static void set_thresholds(void)
{
    uint16_t i;
    for (i = 0U; i < 3U; ++i) {
        float t = level[i < 2U ? 0U : 1U];
        CMPSS_setDACValueHigh(comp[i].base, dac(zero[i] + t * ISENSE_V_PER_A));
        CMPSS_setDACValueLow(comp[i].base, dac(zero[i] - t * ISENSE_V_PER_A));
    }
    CMPSS_setDACValueHigh(CMPSS10_BASE, dac(level[2] / VBAT_DIV));
    CMPSS_setDACValueHigh(CMPSS4_BASE, dac(level[3] / VBAT_DIV));
}

// Test only: lower trip level n (0 ileg, 1 ibat, 2 vsec, 3 vpri). Values above
// the board.h default or not positive are refused.
const char *sense_set_level(uint16_t n, float v)
{
    if (n > 3U) return "unknown trip";
    if (!(v > 0.0F) || v > level_max[n]) return "level must be above 0 and at most the board.h default";
    level[n] = v;
    set_thresholds();
    return 0;
}

float sense_level(uint16_t n)
{
    return level[n];
}

void sense_set_zero(float za, float zb, float zbat)
{
    zero[0] = za; zero[1] = zb; zero[2] = zbat;
    set_thresholds();
}

void sense_get_zero(float *za, float *zb, float *zbat)
{
    *za = zero[0]; *zb = zero[1]; *zbat = zero[2];
}

void sense_primary_trip(bool on)
{
    if (on) XBAR_enableEPWMMux(XBAR_TRIP4, XBAR_MUX06);
    else    XBAR_disableEPWMMux(XBAR_TRIP4, XBAR_MUX06);
}

// Bit n set = trip_names[n]. Currents use two bits each, voltages one.
static uint16_t trip_bits(uint16_t hi, uint16_t lo)
{
    uint16_t i, bits = 0U;
    for (i = 0U; i < 5U; ++i) {
        uint16_t s = CMPSS_getStatus(comp[i].base);
        if (s & hi) bits |= 1U << (i < 3U ? 2U * i : i + 3U);
        if (i < 3U && (s & lo)) bits |= 1U << (2U * i + 1U);
    }
    if (mode != MODE_DAB) bits &= ~(1U << 7);  // primary input floats
    if (!ia_used) bits &= ~3U;
    return bits;
}

// Fired since the last sense_clear_latches().
uint16_t sense_trip_latched(void)
{
    return trip_bits(CMPSS_STS_HI_LATCHFILTOUT, CMPSS_STS_LO_LATCHFILTOUT);
}

// Still active now.
uint16_t sense_trip_live(void)
{
    return trip_bits(CMPSS_STS_HI_FILTOUT, CMPSS_STS_LO_FILTOUT);
}

// Takes CMPSS2 (I_LEG_A) off the trip path, for a board with that sensor out
// of action. Leg A then has no hardware current trip.
void sense_use_ia(bool on)
{
    ia_used = on ? 1U : 0U;
    if (on) XBAR_enableEPWMMux(XBAR_TRIP4, XBAR_MUX02 | XBAR_MUX03);
    else    XBAR_disableEPWMMux(XBAR_TRIP4, XBAR_MUX02 | XBAR_MUX03);
}

void sense_clear_latches(void)
{
    uint16_t i;
    for (i = 0U; i < 5U; ++i) {
        CMPSS_clearFilterLatchHigh(comp[i].base);
        if (i < 3U) CMPSS_clearFilterLatchLow(comp[i].base);
    }
}

void sense_read(Meas *m)
{
    const float k = ADC_VREF / 4096.0F;
    float va = (float)ADC_readResult(ADCARESULT_BASE, ADC_SOC_NUMBER0) * k;
    float vbat = (float)ADC_readResult(ADCARESULT_BASE, ADC_SOC_NUMBER1) * k;
    float vb = (float)ADC_readResult(ADCBRESULT_BASE, ADC_SOC_NUMBER0) * k;
    m->ia = (va - zero[0]) * (1.0F / ISENSE_V_PER_A);
    m->ib = (vb - zero[1]) * (1.0F / ISENSE_V_PER_A);
    m->ibat = (vbat - zero[2]) * (1.0F / ISENSE_V_PER_A);
    m->vsec = (float)ADC_readResult(ADCCRESULT_BASE, ADC_SOC_NUMBER0) * k * VBAT_DIV;
    m->vpri = (float)ADC_readResult(ADCCRESULT_BASE, ADC_SOC_NUMBER1) * k * VBAT_DIV;
}

void sense_init(void)
{
    uint16_t i;
    const uint32_t adc[3] = {ADCA_BASE, ADCB_BASE, ADCC_BASE};
    // Analog pins shared with GPIOs start in digital mode and read wrong until
    // switched: A4 = AIO231, A10 = GPIO213, B7 = GPIO208, C6 = GPIO203,
    // C14 = AIO225 (datasheet pin attributes).
    const uint32_t apin[5] = {231U, 213U, 208U, 203U, 225U};

    for (i = 0U; i < 5U; ++i) GPIO_setAnalogMode(apin[i], GPIO_ANALOG_ENABLED);
    for (i = 0U; i < 3U; ++i) {
        // Despite its header note, ADC_setVREF only sets the ADC it is given.
        // Internal 3.3 V: with the external reference selected, this LaunchPad
        // reads 0 on every channel (VREFHI not driven).
        ADC_setVREF(adc[i], ADC_REFERENCE_INTERNAL, ADC_REFERENCE_3_3V);
        ADC_setPrescaler(adc[i], ADC_CLK_DIV_4_0);
        ADC_setMode(adc[i], ADC_RESOLUTION_12BIT, ADC_MODE_SINGLE_ENDED);
        ADC_setInterruptPulseMode(adc[i], ADC_PULSE_END_OF_CONV);
        ADC_enableConverter(adc[i]);
    }
    DEVICE_DELAY_US(1000U);
    ADC_setupSOC(ADCA_BASE, ADC_SOC_NUMBER0, ADC_TRIGGER_EPWM5_SOCA, ADC_CH_ADCIN4, ADC_ACQ_CYCLES);
    ADC_setupSOC(ADCA_BASE, ADC_SOC_NUMBER1, ADC_TRIGGER_EPWM5_SOCA, ADC_CH_ADCIN10, ADC_ACQ_CYCLES);
    ADC_setupSOC(ADCB_BASE, ADC_SOC_NUMBER0, ADC_TRIGGER_EPWM5_SOCA, ADC_CH_ADCIN7, ADC_ACQ_CYCLES);
    ADC_setupSOC(ADCC_BASE, ADC_SOC_NUMBER0, ADC_TRIGGER_EPWM5_SOCA, ADC_CH_ADCIN6, ADC_ACQ_CYCLES);
    ADC_setupSOC(ADCC_BASE, ADC_SOC_NUMBER1, ADC_TRIGGER_EPWM5_SOCA, ADC_CH_ADCIN14, ADC_ACQ_CYCLES);
    // ADCA and ADCC both finish after their second conversion; the ISR runs on
    // ADCA and waits for the ADCC flag.
    ADC_setInterruptSource(ADCA_BASE, ADC_INT_NUMBER1, ADC_SOC_NUMBER1);
    ADC_setInterruptSource(ADCC_BASE, ADC_INT_NUMBER1, ADC_SOC_NUMBER1);
    ADC_enableInterrupt(ADCA_BASE, ADC_INT_NUMBER1);
    ADC_enableInterrupt(ADCC_BASE, ADC_INT_NUMBER1);
    ADC_clearInterruptStatus(ADCA_BASE, ADC_INT_NUMBER1);
    ADC_clearInterruptStatus(ADCC_BASE, ADC_INT_NUMBER1);

    ASysCtl_selectCMPHPMux(ASYSCTL_CMPHPMUX_SELECT_2, 0U);
    ASysCtl_selectCMPLPMux(ASYSCTL_CMPLPMUX_SELECT_2, 0U);
    ASysCtl_selectCMPHPMux(ASYSCTL_CMPHPMUX_SELECT_7, 2U);
    ASysCtl_selectCMPLPMux(ASYSCTL_CMPLPMUX_SELECT_7, 2U);
    ASysCtl_selectCMPHPMux(ASYSCTL_CMPHPMUX_SELECT_8, 1U);
    ASysCtl_selectCMPLPMux(ASYSCTL_CMPLPMUX_SELECT_8, 1U);
    ASysCtl_selectCMPHPMux(ASYSCTL_CMPHPMUX_SELECT_10, 1U);
    ASysCtl_selectCMPHPMux(ASYSCTL_CMPHPMUX_SELECT_4, 0U);
    for (i = 0U; i < 5U; ++i) comparator(comp[i].base, i < 3U);
    set_thresholds();

    XBAR_setEPWMMuxConfig(XBAR_TRIP4, XBAR_EPWM_MUX02_CMPSS2_CTRIPH);
    XBAR_setEPWMMuxConfig(XBAR_TRIP4, XBAR_EPWM_MUX03_CMPSS2_CTRIPL);
    XBAR_setEPWMMuxConfig(XBAR_TRIP4, XBAR_EPWM_MUX12_CMPSS7_CTRIPH);
    XBAR_setEPWMMuxConfig(XBAR_TRIP4, XBAR_EPWM_MUX13_CMPSS7_CTRIPL);
    XBAR_setEPWMMuxConfig(XBAR_TRIP4, XBAR_EPWM_MUX14_CMPSS8_CTRIPH);
    XBAR_setEPWMMuxConfig(XBAR_TRIP4, XBAR_EPWM_MUX15_CMPSS8_CTRIPL);
    XBAR_setEPWMMuxConfig(XBAR_TRIP4, XBAR_EPWM_MUX60_CMPSS10_CTRIPH);
    XBAR_setEPWMMuxConfig(XBAR_TRIP4, XBAR_EPWM_MUX06_CMPSS4_CTRIPH);
    XBAR_enableEPWMMux(XBAR_TRIP4, XBAR_MUX02 | XBAR_MUX03 | XBAR_MUX12 | XBAR_MUX13 |
                                   XBAR_MUX14 | XBAR_MUX15 | XBAR_MUX60);
}
