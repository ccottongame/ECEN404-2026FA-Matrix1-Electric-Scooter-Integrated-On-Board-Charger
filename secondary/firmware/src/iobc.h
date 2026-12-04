// Shared declarations for the Rev N CPU1 firmware.
#ifndef IOBC_H
#define IOBC_H

#include "driverlib.h"
#include "device.h"
#include "board.h"

typedef enum { MODE_MOTOR, MODE_DAB } Mode;
typedef enum { ST_IDLE, ST_FAULT, ST_TRANSFER, ST_MOTOR, ST_CAL, ST_DAB_OPEN, ST_DAB_CHG, ST_OL } State;

// ePWM modules, in pwm.c order. Secondary legs A/B/C are LEG_A..LEG_C.
enum { PWM_PA, PWM_PB, LEG_A, LEG_B, LEG_C, PWM_COUNT };
#define MASK_MOTOR ((1U << LEG_A) | (1U << LEG_B) | (1U << LEG_C))
#define MASK_DAB   ((1U << PWM_PA) | (1U << PWM_PB) | (1U << LEG_A) | (1U << LEG_B))

typedef enum { LEG_OFF, LEG_LOW, LEG_PWM } LegState;

typedef struct {
    float ia, ib, ibat, vsec, vpri; // A, A, A (+ = discharge), V, V
    uint16_t hall;                  // HALL_A | HALL_B << 1 | HALL_C << 2
} Meas;

// main.c
extern volatile Meas meas, meas_f;  // latest and low-pass filtered (telemetry)
extern volatile State state;
extern volatile Mode mode;
extern volatile uint32_t ticks;     // control cycles since boot (CTRL_HZ)
extern volatile uint32_t hall_change_tick;
void fault(const char *why);        // trip everything, latch the cause, ST_FAULT
void stop_run(const char *why);     // trip everything, ST_IDLE, report why
const char *mode_request(Mode m);
const char *clear_fault(void);
const char *zero_start(void);
extern volatile uint16_t telemetry_on;
extern volatile uint32_t isr_cycles, isr_max;   // control ISR run time, SYSCLK cycles
extern volatile float ipk_a, ipk_b, ipk_c;      // largest |leg current| since last asked, A

// pwm.c
void pwm_init(void);
void pwm_trip_all(void);
void pwm_release(uint16_t mask);
uint16_t pwm_hw_tripped(void);
void pwm_clear_hw_flags(void);
void pwm_configure(Mode m);
void pwm_leg(uint16_t leg, LegState s, float duty);
void pwm_dab_phase(float deg);

// sense.c
void sense_init(void);
void sense_read(Meas *m);
void sense_set_zero(float za, float zb, float zbat);
void sense_get_zero(float *za, float *zb, float *zbat);
void sense_primary_trip(bool on);
uint16_t sense_trip_latched(void);
uint16_t sense_trip_live(void);
void sense_clear_latches(void);
const char *sense_set_level(uint16_t n, float v);  // test only: lower a trip level
float sense_level(uint16_t n);
extern const char *const level_names[4];
void sense_use_ia(bool on);         // false: I_LEG_A ignored (trips and checks)
extern volatile uint16_t ia_used;
extern const char *const trip_names[8];

// motor.c
extern float motor_kp, motor_ki;
const char *motor_start(float amps);
const char *cal_start(void);
void motor_isr(void);
void cal_isr(void);
void cal_poll(void);
void motor_idle(void);
extern volatile float motor_duty, motor_hz;
const char *ol_start(float m, float hz);
void ol_isr(void);
extern volatile float ol_m, ol_hz;

// dab.c
extern float chg_kp, chg_ki;
extern int16_t dab_pol, dab_src, dab_emu;
extern volatile float dab_phi_tel, line_pk, dab_iavg, dab_vavg;   // crest phase (telemetry); line peak, V
void dab_track(float vpri);
const char *dab_start_open(float deg);
const char *dab_start_charge(float amps);
void dab_isr(void);
extern volatile float dab_phi;

#ifdef HIL
// hil.c
void hil_step(Meas *m);
void hil_cmd(const char *what, float v);
extern volatile float hil_phi;
#endif

// cli.c
void cli_init(void);
void cli_poll(void);
void cli_text(const char *s);
void cli_num(float x, uint16_t decimals);
void cli_int(int32_t x);

#endif
