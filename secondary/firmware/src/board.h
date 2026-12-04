// Rev N board and LaunchPad wiring, scaling and starting limits.
// Pins and CMPSS inputs: secondary/docs/interface-control.md. Limits: secondary/firmware/README.md.
#ifndef BOARD_H
#define BOARD_H

// Clocks. EPWMCLK = SYSCLK / 2, time-base prescale 1: 10 ns per count.
#define TBCLK_HZ        (DEVICE_SYSCLK_FREQ / 2UL)
#define MOTOR_PWM_HZ    20000UL
#define DAB_PWM_HZ      100000UL
#define CTRL_HZ         20000UL     // control ISR rate in both modes
#define CTRL_TS         (1.0F / (float)CTRL_HZ)
#define DEADTIME_NS     300UL       // adjust after viewing the switch node
#define DT_TICKS        ((uint16_t)(TBCLK_HZ / 1000000UL * DEADTIME_NS / 1000UL))
#define ADC_ACQ_CYCLES  100U        // 500 ns at 200 MHz; no RC at the LaunchPad end

// ePWM: primary legs A/B on ePWM1/2 (ePWM1 is the master time base),
// secondary legs A/B/C on ePWM5/6/7.
#define PIN_K_XFMR      23U         // ribbon 27: 0 motor (NC), 1 transformer (NO)
#define PIN_HALL_A      91U         // ribbon 34
#define PIN_HALL_B      92U         // ribbon 35
#define PIN_HALL_C      93U         // ribbon 36

// Analog. ADC uses the internal 3.3 V reference; the CMPSS DACs use VDDA (3.3 V).
#define ADC_VREF        3.3F
#define DAC_VREF        3.3F
#define ISENSE_ZERO_V   1.4348F     // nominal; measured at start-up
#define ISENSE_V_PER_A  0.043478F   // TMCS1133B2A through 150 ohm / 1 kohm
#define VBAT_DIV        17.9F       // 16.9 kohm / 1 kohm
#define ZERO_TOL_V      0.15F       // measured zero must be this close to nominal

// Hardware trips (CMPSS, about 2 us filter).
#define TRIP_I_LEG      8.0F        // I_LEG_A, I_LEG_B, both directions
#define TRIP_I_BAT      8.0F        // both directions
#define TRIP_V_SEC      45.0F
#define TRIP_V_PRI      48.0F

// Software limits, checked every control cycle while a bridge runs.
#define SOFT_OV_V       44.0F
#define UV_SEC_V        28.0F       // pack is 30 V empty
#define PRI_ON_V        20.0F       // primary supplies start at about 17 V
#define PRI_OFF_V       18.0F

// Motor (Stage 1).
#define MOTOR_I_MAX     5.0F        // winding current
#define DUTY_MAX        0.95F       // leaves low-side time for the bootstrap
#define MOTOR_KP        0.02F       // duty per A; start low, tune on the motor
#define MOTOR_KI        20.0F       // duty per A per s
#define CAL_I           2.0F
#define CAL_STEP_MS     500U
#define STALL_MS        3000U
#define TRANSFER_STILL_MS 500U      // Halls unchanged this long before a mode change
#define TRANSFER_I      0.3F
#define RELAY_SETTLE_MS 100U

// Open-loop sine drive (`ol`): bring-up only, no Halls, no current loop.
// Amplitude m is the per-leg sine amplitude as a fraction of half the bus
// (line-line peak = 0.866 m V_bus). Both ramp to their targets.
#define OL_M_MAX        0.20F
#define OL_HZ_MAX       60.0F       // electrical
#define OL_M_RAMP_S     0.05F       // amplitude per second
#define OL_HZ_RAMP_S    5.0F        // electrical Hz per second
#define OL_I_MAX        4.0F        // software trip on each sensed leg current

// DAB (Stage 2).
#define PHI_MAX_DEG     90.0F
#define PHI_RAMP_DEG_S  20.0F
#define CHG_I_MAX       1.5F        // charger rating until the pack limits are known
#define CHG_STOP_V      40.0F       // raise to 41 V after the first charging runs
#define CHG_TAPER_A_PER_V 1.0F      // charge target = this x (stop V - V_BAT)
#define CHG_DONE_A      0.1F
#define CHG_DONE_MS     2000U
#define CHG_KP          5.0F        // deg per A
#define CHG_KI          1000.0F     // deg per A per s
#define DAB_POLARITY    1           // -1 if power flows the wrong way (transformer orientation)

// Primary source for charging. SRC_MATRIX: the team's matrix converter (line-fed,
// no DC link; V_PRI is the rectified line voltage). SRC_DC: a DC-fed primary bridge.
#define SRC_DC          0
#define SRC_MATRIX      1
#ifdef HIL
#define DAB_SOURCE      SRC_MATRIX
#else
#define DAB_SOURCE      SRC_DC
#endif
#define LINE_HZ         60UL
#define LINE_ON_V       60.0F       // line peak needed to start (about 42 V rms; covers the 60 V prototype)
#define LINE_OFF_V      45.0F       // line peak below this while charging = line lost
#define MCHG_KP         0.1F        // matrix charge loop: crest drive u per A
#define MCHG_KI         20.0F       // per A per s (about 5 Hz crossover)

// Filled from the `cal` output. HALL_ALIGN maps a Hall code (index 0..7) to the
// alignment position 0..5 it was read at; -1 means not calibrated. SIGN_* is +1
// when the sensor reads positive for current flowing out of the leg into the motor;
// 0 means not calibrated. `run` is refused until both are set.
// From `cal`, 5 November 2026 (Hall codes at alignments 0..5: 5 4 6 2 3 1;
// I_LEG_A at A+ 2.08 A, I_LEG_B at B+ 2.14 A).
#define HALL_ALIGN      {-1, 5, 3, 4, 1, 0, 2, -1}
#define SIGN_IA         1
#define SIGN_IB         1

#endif
