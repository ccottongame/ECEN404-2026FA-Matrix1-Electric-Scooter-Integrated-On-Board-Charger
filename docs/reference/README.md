# Engineering reference library

**23 September 2026 (Rev N):** the TRACO TSR 1WI and RECOM R-78E module datasheets are in `modules/`. Rev N part choices and the datasheet checks behind them are listed in [`hardware/secondary_v3/README.md`](../../hardware/secondary_v3/README.md). Everything below describes the original 5 September collection.


Collected September 5, 2026 for Connor's individual secondary-board, independent DAB and later carrier/platform work. **Initial September 5 collection: 70 local files: 63 TI sources, two Plexim documents, two Panasonic documents, one Vishay document, one Nichicon document and one Segway manual, approximately 301 MiB.** The retained scooter-converter paper is additional. This is a focused working library, not a claim to contain every relevant TI publication. Add sources when a specific design decision needs them.

Files are manufacturer originals. Downloaded PDFs were opened and checked for page count and identifying text; downloaded ZIPs passed archive integrity checks. Four docking-station files were copied from the installed C2000Ware 6.00.01.00. These checks confirm retrieval and file identity, not the engineering suitability of every circuit or part. Documents have not all been reviewed in full.

The [catalog](catalog.json) records source URLs, any original local paths, retrieval date, sizes, SHA-256 hashes, PDF titles and download failures. Revision suffixes below come from PDF metadata where available; check the title block, silicon revision and actual board revision before use. Do not overwrite a referenced revision when refreshing the library.

## Current use and reference status

14 September 2026 review: retain manufacturer originals unchanged. These are sources, not the PCB specification. The [document register](../planning/DOCUMENT_REGISTER.csv) gives a disposition for each local reference asset; the [baseline](../planning/SECONDARY_BOARD_BASELINE.md) and [Rev M ICD](<../hardware/Matrix 1 ICD revised.docx>) define the current design.

Priority sources are the selected CSD19535KCS, UCC27282 SOIC and TMCS1133 pin/package data; C2000 hardware trips and ADC/connector mappings; gate/power layout; Hall interface and DAB principles. Chopper references are historical comparison material; Rev M omits the circuit. DRV8350/8353, alternative FETs/shunt amplifiers, discrete diagnostic logic and LM5164/LMR36520 examples remain comparison material only. Their extra features and hidden-pad packages are not adopted. Rev M selects TSR 1-48120WI and three G2RL-1-E DC12 SPDT relays; see the active BOM and local component references. Do not infer a final BOM from the directory name `selected_candidates`.

No manufacturer PDF was rewritten to fit our design. Documents are triaged for relevance, not claimed to have every page revalidated in this cleanup. Existing source hashes and revision provenance remain in catalog.json. Add a newer manufacturer revision only when needed for an exact part/design check.

## Start with the board decision

Use only the references needed for the current question. The [active baseline](../planning/SECONDARY_BOARD_BASELINE.md) owns requirements; the documents below support choices.

| Decision | Start here | Required result |
|---|---|---|
| Gate-driver architecture and MOSFET choice | [High-power motor-driver design](ti/power_stage_design/SLVAF66_High_power_motor_driver_system_design.pdf); [Gate-driver fundamentals](ti/power_stage_design/SLUA618_MOSFET_and_IGBT_gate_drive_fundamentals.pdf); [Bidirectional half-bridge issues](ti/power_stage_design/SLUAAT9_Half_bridge_drivers_in_bidirectional_DC_DC.pdf) | Compare both motor and DAB current, frequency, gate-drive loss, timing and off/fault behavior. |
| PCB power and gate loops | [Motor-driver board layout](ti/power_stage_design/SLVA959_Motor_driver_PCB_layout_best_practices.pdf); [DRV8353 EVM circuits/layout](ti/motor_reference/SLVUB79_DRV8353Rx_EVM_guide.pdf) | A schematic and placement/routing plan for the selected devices and package. |
| Current measurements and local protection | [Inline sensing](ti/sensing/SBOA172_Inline_motor_current_sensing.pdf); [Sense grounding](ti/sensing/SBOA536_Grounding_for_current_sensing.pdf); [Window-comparator example](ti/sensing/SNOAA40_Bidirectional_sensing_with_window_comparator.pdf) | Existing TMCS1133 measurements and OC outputs, C2000 CMPSS, noise/settling and complete trip delay; no added discrete window-comparator subsystem. |
| LaunchPad interface and future carrier | [LaunchPad schematic](ti/launchpad/SPRR480_F28P65x_LaunchPad_schematic.pdf); [controlCARD schematic](ti/controlcard/SPRR478_F28P65x_controlCARD_schematic.pdf); [ADC input evaluation](ti/c2000/SPRACT6_C2000_ADC_input_circuit_evaluation.pdf) | Verified signal map, reference levels, returns and partial-power behavior. |
| DAB stress and board reuse | [TIDA-010054 guide](ti/dab_reference/TIDUES0_TIDA010054_DAB_design_guide.pdf); [Vendor PLECS models](ti/dab_reference/TIDMAX5_TIDA010054_PLECS_models.zip) | A small model of our actual circuit that changes a component or protection decision. |

## C2000 device and peripheral documentation

The F28P65x datasheet, TRM and applicable silicon errata govern. Generic C2000 notes do not replace them. Peripheral programming material is available when needed; it is not a reason to defer the PCB.

| Local source | Document / file | Use |
|---|---|---|
| [TMS320F28P65x datasheet](ti/c2000/F28P65x_datasheet_TMS320F28P65x_datasheet.pdf) | F28P65x_datasheet / Rev D / PDF | Exact package, electrical limits and pin multiplexing. |
| [F28P65x technical reference manual](ti/c2000/SPRUIZ1_F28P65x_technical_reference_manual.pdf) | SPRUIZ1 / Rev B / PDF | Clock, GPIO, ADC, ePWM, CMPSS, XBAR and fault behavior. |
| [F28P65x silicon errata](ti/c2000/SPRZ545_F28P65x_silicon_errata.pdf) | SPRZ545 / Rev D / PDF | Check applicable silicon advisories before peripheral or PCB decisions. |
| [C2000 control peripheral reference guide](ti/c2000/SPRU566_C2000_control_peripheral_reference_guide.pdf) | SPRU566 / Rev V / PDF | Locate device-specific peripheral differences; F28P65x TRM governs. |
| [C2000 ePWM developers guide](ti/c2000/SPRAD12_C2000_ePWM_developers_guide.pdf) | SPRAD12 / Rev A / PDF | PWM, dead band, synchronization and trip implementation. |
| [C2000 ADC input circuit evaluation](ti/c2000/SPRACT6_C2000_ADC_input_circuit_evaluation.pdf) | SPRACT6 / Rev A / PDF | Analog acquisition settling and input-drive design. |
| [C2000 ADC charge sharing input circuits](ti/c2000/SPRACZ0_C2000_ADC_charge_sharing_input_circuits.pdf) | SPRACZ0 / Rev A / PDF | Sensor interface and sample-and-hold loading. |
| [Essential guide for developing with C2000](ti/c2000/SPRACN0_Essential_guide_for_developing_with_C2000.pdf) | SPRACN0 / Rev F / PDF | Toolchain and development orientation. |
| [Getting started with C2000](ti/c2000/SPRUIV6_Getting_started_with_C2000.pdf) | SPRUIV6 / Rev C / PDF | Setup reference when a concrete bring-up task needs it. |
| [Hardware design guide for F2800x C2000](ti/c2000/SPRACZ9_Hardware_design_guide_for_F2800x_C2000.pdf) | SPRACZ9 / Rev A / PDF | Generic schematic/layout principles only; this is not the F28P65x device guide. |
| [Getting started with MCAN CAN FD](ti/c2000/SPRACU9_Getting_started_with_MCAN_CAN_FD.pdf) | SPRACU9 / PDF | Stage 3 if the actual pack or platform uses CAN; derive the protocol from that hardware. |

## LaunchPad hardware

| Local source | Document / file | Use |
|---|---|---|
| [F28P65x LaunchPad user guide](ti/launchpad/SPRUJ71_F28P65x_LaunchPad_user_guide.pdf) | SPRUJ71 / PDF | Power/reference jumpers, headers and test-board setup. |
| [F28P65x LaunchPad schematic](ti/launchpad/SPRR480_F28P65x_LaunchPad_schematic.pdf) | SPRR480 / PDF | Trace actual package-to-header nets and shared circuitry. |
| [F28P65x LaunchPad design files](ti/launchpad/SPRR477_F28P65x_LaunchPad_design_files.zip) | SPRR477 / ZIP | Native manufacturer board files, BOM and fabrication references. |

## controlCARD and HSEC carrier hardware

SPRR483 contains multiple revisions. Match the board in hand, not simply the first folder in the ZIP. The MCU047F docking files are copied from the TI SDK; their exact installed source paths are in the catalog. Vendor native CAD and manufacturing files are references, not a verified KiCad carrier design.

| Local source | Document / file | Use |
|---|---|---|
| [F28P65x controlCARD user guide](ti/controlcard/SPRUJ90_F28P65x_controlCARD_user_guide.pdf) | SPRUJ90 / Rev B / PDF | Card power/reference settings and carrier requirements. |
| [F28P65x controlCARD pinout](ti/controlcard/SPRUJA5_F28P65x_controlCARD_pinout.pdf) | SPRUJA5 / PDF | HSEC contact assignments for the shared ICD. |
| [F28P65x controlCARD schematic](ti/controlcard/SPRR478_F28P65x_controlCARD_schematic.pdf) | SPRR478 / Rev A / PDF | Verify HSEC routes, ADC front end and onboard conflicts. |
| [F28P65x controlCARD design files](ti/controlcard/SPRR483_F28P65x_controlCARD_design_files.zip) | SPRR483 / ZIP | Manufacturer layout/BOM reference for the later carrier. |
| [HSEC180 docking station guide](ti/controlcard/SPRUIJ6_HSEC180_docking_station_guide.pdf) | SPRUIJ6 / Rev A / PDF | Carrier socket and breakout reference. |
| [HSEC docking station rev F schematic](ti/controlcard/MCU047F%28001%29_Sch.pdf) | MCU047F / Rev F / PDF | Official installed C2000Ware carrier/socket reference; preserve native source format. |
| [HSEC docking station rev F connector map](ti/controlcard/180_HSEC8_DV_pinout_Rev_F.pdf) | MCU047F / Rev F / PDF | Official installed C2000Ware carrier/socket reference; preserve native source format. |
| [HSEC docking station rev F BOM](ti/controlcard/MCU047F%28001%29_BOM.xls) | MCU047F / Rev F / XLS | Official installed C2000Ware carrier/socket reference; preserve native source format. |
| [HSEC docking station rev F Altium CAD](ti/controlcard/MCU047F_Altium.zip) | MCU047F / Rev F / ZIP | Official installed C2000Ware carrier/socket reference; preserve native source format. |

## Gate drive, power layout and thermal design

| Local source | Document / file | Use |
|---|---|---|
| [Motor driver PCB layout best practices](ti/power_stage_design/SLVA959_Motor_driver_PCB_layout_best_practices.pdf) | SLVA959 / Rev B / PDF | Gate loops, power loops, decoupling, grounding and thermal layout. |
| [High power motor driver system design](ti/power_stage_design/SLVAF66_High_power_motor_driver_system_design.pdf) | SLVAF66 / PDF | FET/drive-current selection and protection design. |
| [Brushless DC gate drive architectures](ti/power_stage_design/SLVA999_Brushless_DC_gate_drive_architectures.pdf) | SLVA999 / Rev A / PDF | Compare three-phase driver and discrete bridge architectures. |
| [Understanding smart gate drive](ti/power_stage_design/SLVA714_Understanding_smart_gate_drive.pdf) | SLVA714 / Rev D / PDF | Gate-current settings, switching and protection tradeoffs. |
| [MOSFET and IGBT gate drive fundamentals](ti/power_stage_design/SLUA618_MOSFET_and_IGBT_gate_drive_fundamentals.pdf) | SLUA618 / Rev A / PDF | Gate charge, average/peak current and switching design. |
| [Bootstrap circuitry selection](ti/power_stage_design/SLUA887_Bootstrap_circuitry_selection.pdf) | SLUA887 / Rev A / PDF | Bootstrap sizing, refresh and operating limits. |
| [External gate resistor selection](ti/power_stage_design/SLLA385_External_gate_resistor_selection.pdf) | SLLA385 / Rev A / PDF | Gate-resistor choice and timing/loss tradeoff. |
| [Half bridge drivers in bidirectional DC DC](ti/power_stage_design/SLUAAT9_Half_bridge_drivers_in_bidirectional_DC_DC.pdf) | SLUAAT9 / PDF | Evaluate bridge-driver behavior for bidirectional operation. |
| [High side operation at 100 percent duty](ti/power_stage_design/SLUAAV9_High_side_operation_at_100_percent_duty.pdf) | SLUAAV9 / PDF | Static/high-duty operation implications for motor commutation. |
| [DRV835x split supply topology](ti/power_stage_design/SLVAE45_DRV835x_split_supply_topology.pdf) | SLVAE45 / PDF | Separate gate-drive and power-bus supply design as comparison material; this family is not selected. |
| [Sensored brushless DC motor control](ti/power_stage_design/SLVA980_Sensored_brushless_DC_motor_control.pdf) | SLVA980 / Rev C / PDF | Hall interface and six-step commutation fundamentals. |
| [Semiconductor and IC package thermal metrics](ti/power_stage_design/SPRA953_Semiconductor_and_IC_package_thermal_metrics.pdf) | SPRA953 / Rev D / PDF | Interpret thermal data and board-dependent temperature estimates. |

## Current sensing and local thresholds

| Local source | Document / file | Use |
|---|---|---|
| [Inline motor current sensing](ti/sensing/SBOA172_Inline_motor_current_sensing.pdf) | SBOA172 / PDF | Compare sensing location and PWM common-mode behavior. |
| [Current sensing in an H bridge](ti/sensing/SBOA174_Current_sensing_in_an_H_bridge.pdf) | SBOA174 / Rev D / PDF | Measurement paths and switching-state visibility. |
| [Grounding for current sensing](ti/sensing/SBOA536_Grounding_for_current_sensing.pdf) | SBOA536 / PDF | Kelvin sense and analog return layout. |
| [Bidirectional sensing with window comparator](ti/sensing/SNOAA40_Bidirectional_sensing_with_window_comparator.pdf) | SNOAA40 / Rev A / PDF | Example threshold/fault circuit; verify full latency independently. |
| [Driving current sensor reference pins](ti/sensing/SBOA551_Driving_current_sensor_reference_pins.pdf) | SBOA551 / PDF | Zero-current reference impedance and bias design. |
| [Current sense amplifier output swing limits](ti/sensing/SBOA519_Current_sense_amplifier_output_swing_limits.pdf) | SBOA519 / PDF | Avoid assuming rail-to-rail measurement headroom. |

## Component comparison examples

**These are examples for comparison, not a shortlist, chosen BOM, inherited preference or board voltage rating.** Select from the actual design envelope, including non-TI alternatives where appropriate. Exact ordering suffixes, package pinouts, ratings, supply behavior and availability must be checked during selection. Additional MOSFET, capacitor, shunt, connector and supply datasheets belong here once their candidates have a specific rationale.

| Local source | Document / file | Use |
|---|---|---|
| [DRV8353 three phase gate driver](ti/component_datasheets/DRV8353_DRV8353_three_phase_gate_driver.pdf) | DRV8353 / Rev A / PDF | Smart three-phase architecture candidate; compare H/S variants and complete fault behavior. |
| [UCC27282 half bridge gate driver](ti/component_datasheets/UCC27282_UCC27282_half_bridge_gate_driver.pdf) | UCC27282 / Rev B / PDF | Independent half-bridge architecture candidate; assess bootstrap and external protection. |
| [INA240 current sense amplifier](ti/component_datasheets/INA240_INA240_current_sense_amplifier.pdf) | INA240 / Rev C / PDF | Earlier inline sensing comparison; measurement bandwidth is not a fast-trip guarantee. |
| [CSD19536KCS power MOSFET](ti/component_datasheets/CSD19536KCS_CSD19536KCS_power_MOSFET.pdf) | CSD19536KCS / Rev C / PDF | 100 V through-hole comparison example; not a selection or board voltage rating. |
| [CSD19531Q5A power MOSFET](ti/component_datasheets/CSD19531Q5A_CSD19531Q5A_power_MOSFET.pdf) | CSD19531Q5A / Rev B / PDF | 100 V surface-mount comparison example; compare gate charge, hot loss and assembly. |
| [LM5164 auxiliary buck regulator](ti/component_datasheets/LM5164_LM5164_auxiliary_buck_regulator.pdf) | LM5164 / Rev D / PDF | Wide-input auxiliary-supply comparison example; calculate load and startup first. |
| [LMR36520 auxiliary buck regulator](ti/component_datasheets/LMR36520_LMR36520_auxiliary_buck_regulator.pdf) | LMR36520 / Rev C / PDF | Alternative auxiliary-supply comparison example; input margin may exclude it. |
| [TLV3201 comparator](ti/component_datasheets/TLV3201_TLV3201_comparator.pdf) | TLV3201 / Rev C / PDF | Fast local-threshold comparison example; validate input range and full trip path. |

## Sources retained from the earlier component shortlist

These supported earlier MOSFET, passive, driver and sensing comparisons (kept in the local archive, not in git). Five manufacturer PDFs were originally saved under `selected_candidates/`; each passed PDF parsing, identifying-text, page-count and SHA-256 checks. Engineering review is limited to the candidate fields listed in the catalog. Existing DRV8353, UCC27282, INA240, CSD19536KCS, CSD19531Q5A and LM5164 datasheets are reused in place.

| Local source | Revision / extent | Candidate decision |
|---|---|---|
| [INA241x current-sense amplifier](selected_candidates/INA241x_SBOSA30D_2024-12.pdf) | SBOSA30D, December 2024; 44 pages | A2/A3 gains, common-mode limits, settling and SOIC pinout. |
| [WSL3637 four-terminal shunt](selected_candidates/WSL3637_30099.pdf) | Document 30099, December 7, 2023; 5 pages including legal appendix | 1 mΩ candidate rating, derating, Kelvin connection and land pattern. |
| [TLV3201/TLV3202 family comparator](ti/component_datasheets/TLV3201_TLV3201_comparator.pdf) | SBOS561C, May 2024; existing 40-page file | The TLV3202 URL returned the identical family PDF already stored under the TLV3201 filename. No duplicate saved; includes dual-channel SOIC data. |
| [Panasonic FR radial capacitors](selected_candidates/Panasonic_FR_ABA0000C1259.pdf) | ABA0000C1259; September 1, 2025; 13 pages | EEUFR1J471 voltage, ripple-frequency factors, impedance and geometry. |
| [Nichicon UPM radial capacitors](selected_candidates/Nichicon_UPM_CAT8100M.pdf) | CAT.8100M; 9 pages; explicit issue date not identified | UPM2A471MHD ripple and geometry. PDF gives 2.2 A at 10–200 kHz /105°C and 1.76 A at 120 Hz; the manufacturer's webpage differs and needs reconciliation before release. |
| [Panasonic ECWF(A) film capacitors](selected_candidates/Panasonic_ECWF_A_2016-02-01.pdf) | February 1, 2016; 4 pages | Optional ECW-F2105JA bypass footprint. Pulse/ripple-current limit review remains open. |

Two primary documents remain **online references only** after bounded download retries: [Infineon IPP023N10N5, Rev. 2.3](https://www.infineon.com/dgdl/Infineon-IPP023N10N5-DS-v02_03-EN.pdf?fileId=5546d461454603990145d5a675f86494) and [TDK C3216X7R2A105K160AA characterization](https://product.tdk.com/info/en/documents/chara_sheet/C3216X7R2A105K160AA.pdf). Browser research exposed their content, but the local downloads returned a certificate-chain/non-PDF response and HTTP 403 respectively. No invalid PDF was saved, no certificate checks were disabled, and existing revisions were preserved. Failed attempts are recorded in the catalog.

## Motor-inverter reference designs

TIDA-00913 is a GaN inverter with a C2000 LaunchPad interface; its power devices and example controller differ from this project. Use its layout/measurement methods selectively, not as a requirement to copy its sensing or PWM buffer. DRV8353 EVM material explains that driver implementation and does not validate it for our DAB.

| Local source | Document / file | Use |
|---|---|---|
| [DRV8353Rx EVM guide](ti/motor_reference/SLVUB79_DRV8353Rx_EVM_guide.pdf) | SLVUB79 / Rev A / PDF | Driver/FET/shunt/auxiliary schematic and layout example; not a DAB validation. |
| [UCC27282 EVM guide](ti/motor_reference/SLUUBM2_UCC27282_EVM_guide.pdf) | SLUUBM2 / Rev A / PDF | Single half-bridge driver test/layout reference. |
| [TIDA00913 design guide](ti/motor_reference/TIDUCE8_TIDA00913_design_guide.pdf) | TIDUCE8 / Rev A / PDF | Inline phase-sensing and compact inverter layout example; GaN, rating and controller differ. |
| [TIDA00913 schematic](ti/motor_reference/TIDROJ7_TIDA00913_schematic.pdf) | TIDROJ7 / PDF | Inline phase-sensing and compact inverter layout example; GaN, rating and controller differ. |
| [TIDA00913 BOM](ti/motor_reference/TIDROJ8_TIDA00913_BOM.pdf) | TIDROJ8 / PDF | Inline phase-sensing and compact inverter layout example; GaN, rating and controller differ. |
| [TIDA00913 PCB layout](ti/motor_reference/TIDROK0_TIDA00913_PCB_layout.pdf) | TIDROK0 / PDF | Inline phase-sensing and compact inverter layout example; GaN, rating and controller differ. |
| [TIDA00913 CAD files](ti/motor_reference/TIDROK1_TIDA00913_CAD_files.zip) | TIDROK1 / ZIP | Inline phase-sensing and compact inverter layout example; GaN, rating and controller differ. |

## DAB reference design and models

TIDA-010054 is a 10 kW reference design with different hardware and controller. Its ratings, BOM, efficiency and tuning do not transfer to our board. Downloaded PLECS models have not been run or validated for this project. Verify guide/CAD/model revision compatibility before borrowing a circuit or equation.

| Local source | Document / file | Use |
|---|---|---|
| [TIDA010054 DAB design guide](ti/dab_reference/TIDUES0_TIDA010054_DAB_design_guide.pdf) | TIDUES0 / Rev F / PDF | Stage 2 DAB structure, stress/timing or layout reference; 10 kW hardware and controller differ. |
| [TIDA010054 schematic](ti/dab_reference/TIDRZW0_TIDA010054_schematic.pdf) | TIDRZW0 / Rev C / PDF | Stage 2 DAB structure, stress/timing or layout reference; 10 kW hardware and controller differ. |
| [TIDA010054 BOM](ti/dab_reference/TIDRZW1_TIDA010054_BOM.pdf) | TIDRZW1 / Rev B / PDF | Stage 2 DAB structure, stress/timing or layout reference; 10 kW hardware and controller differ. |
| [TIDA010054 PCB layout](ti/dab_reference/TIDRZW3_TIDA010054_PCB_layout.zip) | TIDRZW3 / ZIP | Stage 2 DAB structure, stress/timing or layout reference; 10 kW hardware and controller differ. |
| [TIDA010054 CAD files](ti/dab_reference/TIDRZW4_TIDA010054_CAD_files.zip) | TIDRZW4 / ZIP | Stage 2 DAB structure, stress/timing or layout reference; 10 kW hardware and controller differ. |
| [TIDA010054 PLECS models](ti/dab_reference/TIDMAX5_TIDA010054_PLECS_models.zip) | TIDMAX5 / ZIP | Stage 2 DAB structure, stress/timing or layout reference; 10 kW hardware and controller differ. |

## PLECS local documentation

| Local source | Document / file | Use |
|---|---|---|
| [PLECS 5.0 user manual](tools/PLECS_5_0_manual_PLECS_5_0_user_manual.pdf) | PLECS_5_0_manual / PDF | Installed simulation tool, component descriptions and RPC scripting. |
| [PLECS RPC controller design tutorial](tools/PLECS_RPC_tutorial_PLECS_RPC_controller_design_tutorial.pdf) | PLECS_RPC_tutorial / PDF | External automation reference; local scripted simulation verified September 5, 2026. |

## Scooter design reference

The [active baseline](../planning/SECONDARY_BOARD_BASELINE.md) records the 36 V nominal / 350 W motor-class reference envelope and actual procurement uncertainties. The manufacturer material below establishes product ratings; motor resistance/inductance, phase-current limits, Hall mapping and pack/BMS integration still require exact-unit evidence.

| Source | Use |
|---|---|
| [G30P/G30 User Manual V1.0](segway/G30P_G30_User_Manual_V1_0.pdf) | Local manufacturer manual; 36 V nominal, 42 V maximum charging voltage, 350 W motor class. |
| [Segway G30P support](https://support.segway.com/support_product.php?segcatid=7) | Official ratings and motor/battery replacement guidance; 551 Wh pack and 2.9 A stock charger. |
| [Segway G30LP support](https://support.segway.com/support_product.php?segcatid=8) | Smaller 367 Wh / 10.2 Ah pack and 1.7 A stock charger; keep its specifications distinct from G30P. |
| [Segway commercial MAX Plus brochure](https://b2b.segway.com/wp-content/uploads/2021/03/20_Segway_MaxPlusBrochure.pdf) | Confirms a 36 V / 350 W commercial sharing platform exists; does not establish G30 battery or firmware interchangeability. Linked, not downloaded. |

No community firmware or BMS emulator has been adopted as a reference implementation.

## Software access and automation

| Tool | Checked locally | Official automation reference |
|---|---|---|
| KiCad | CLI runs and reports 9.0.8. Installed under `/Applications/KiCad/KiCad.app`. Use it for checks and manufacturing exports alongside schematic/layout work. Earlier P2 CAD/reviews exist; the agreed V2 revision still needs schematic/BOM and later routing review. | [KiCad 9 CLI](https://docs.kicad.org/9.0/en/cli/cli.html); [schematic editor](https://docs.kicad.org/9.0/en/eeschema/eeschema.html); [PCB editor](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html). Online 9.x documentation can describe a later patch than the installed executable. |
| PLECS | PLECS 5.0.6 opens. With Connor's approval, the local RPC interface is enabled on port 1080. Three scripted vendor-example simulations completed successfully. C2000 TSP 2.3.3 includes F28P65x LaunchPad/controlCARD targets; Coder licensing, generated-code build and deployment remain untested. | [Simulation scripts and RPC](https://docs.plexim.com/plecs/latest/scripting/); [C2000 code generation](https://www.plexim.com/download/tsp_c2000); local manual/tutorial above. |
| MATLAB / Simulink | MATLAB R2026a and R2025b installations are present. Simulink license/toolbox availability and model execution have not been tested. | [Programmatic modeling](https://www.mathworks.com/help/simulink/programmatic-modeling.html); [create/open/save models](https://www.mathworks.com/help/simulink/ug/create-load-open-save-and-close-models-programmatically.html); [run simulations](https://www.mathworks.com/help/simulink/ug/using-the-sim-command.html). |

No dedicated KiCad, PLECS or Simulink MCP tool was callable in this session. CLI/API access offers an automation route; it does not establish that every design operation or licensed feature is available. Prefer one PLECS model for the current switching/stress question and use Simulink only for a distinct decision.

The September 5 PLECS automation check used a scratch copy of the installed `buck_converter_with_parameter_sweep` example, with inductance values 50, 100 and 200 µH. Each run returned two output channels at 1,001 requested times over 2 ms, with finite values. Only the scratch model was closed afterward. This verifies scripted loading, parameter overrides, simulation and result retrieval; it is not a scooter model, component-stress validation or code-generation test. The temporary runner and raw results are `/private/tmp/iobc-plecs-smoke-runner.py` and `/private/tmp/iobc-plecs-check/results.json`.

## Known download gap and other sources

- **SLVC742, DRV8353 EVM native design files:** TI returned HTTP 401; no local copy is claimed. [Official download](https://www.ti.com/tool/download/SLVC742). The public EVM user guide is already stored above, including circuit/layout information.
- [TI motor-drive MOSFET loss calculator](https://www.ti.com/tool/MOTOR-DRIVE-FET-LOSS-CALC) can support motor comparisons. Check its assumptions; it does not automatically evaluate DAB loss. Linked only, not installed or run.
- [Original scooter converter paper](A_New_Integrated_Onboard_Battery_Charger_For_Electric_Scooters.pdf) is preserved as primary topology context. It does not make Matrix development part of the active individual plan.
- Installed SDK: `/Applications/ti/c2000/C2000Ware_26_02_00_00`. Use its F28P65x device support when implementing a measured board function. The reference library deliberately does not duplicate the entire SDK.

## Using this library without inheriting assumptions

For each chosen part or circuit, record the exact source revision and the parameter, equation or figure used in the single board decision record. Mark assumptions explicitly. A downloaded reference, manufacturer example BOM or successful model run is not evidence that our PCB meets its requirements. Keep vendor files unchanged; place project calculations, KiCad files and measured results in the active design work, linked back to these sources.
