# Venus E Mini inverter and DC/DC boards — what the firmware tells about its hardware

`marsemu.plant.miniboards` runs the real firmware of the Venus E Mini's two
power boards on a model of their hardware.  This page lists where each part of
that model comes from, so that it can be checked and corrected.

Reference images: VNSEMINI-0 Micro 276 (270 behaves the same on it) and
VNSEMINI-0 DCDC 269.  Both boards carry an STM32G474 at 170 MHz with a
bare-metal application (a main loop of calls, everything else in interrupts).
Addresses below are for these images.

Kinds of evidence, as in [`venusd-micro.md`](venusd-micro.md):

* **trace** — register values the firmware writes while it boots here;
* **code** — read from the disassembly;
* **sweep** — an input was swept and the firmware's own reading recorded;
* **behaviour** — follows from the closed loop: with it the firmware runs its
  normal sequence without a fault, with the alternative it does not.

## DC/DC board

| what | value | evidence |
|---|---|---|
| ADC pacing | ADC1 on TIM1 TRGO, 25 kHz | trace |
| bus voltage, ADC1 IN6 | raw × 598.562 / 4096 V | code, sweep |
| battery voltage, ADC1 IN8 | raw × 9.0 / 4096 V | code, sweep |
| battery current, ADC1 IN9 / fine IN1 | ±450 A / ±115 A around mid-scale, + = charging | code, sweep; direction from the control's use |
| cells, ADC2 IN17 / IN13 | raw × 1.07698 mV | sweep |
| cell NTCs, ADC2 IN3/IN4 | 10 kΩ, 10 kΩ pull-up | sweep (curve fitted to the reported temperatures) |
| board NTCs, ADC2 IN5/11/12 | 100 kΩ, 30 kΩ pull-up | sweep (same) |
| strap PC13 | must read low, or the firmware stops at start-up | code |
| PA12 in | high = discharge (battery → bus), low = charge | code, behaviour |
| PB6 in | which of the control's two discharge permissions counts: high = the off-grid one | code |
| bridges | HRTIM timer A (PA8/PA9) battery side, timer B (PA10/PA11) bus side; output 1 from compare 1 to 2, output 2 from 3 to 4 | trace, behaviour |
| operating point | soft start by duty and period, then fixed: 66 kHz discharging, 58 kHz charging | behaviour |
| start from a dead bus | battery above 4.5 V, a tenth of the full duty until the bus passes 150 V | code, behaviour |
| links | USART3 115200 baud to the control, UART5 19200 baud to the inverter | trace |

## Inverter board

| what | value | evidence |
|---|---|---|
| bridge | HRTIM timers A and B, up-down counting, 19.2 kHz; one leg low, the other conducts for `PER − CMP1` | trace, behaviour |
| ADC pacing | HRTIM trigger 1, once per switching period | trace |
| bus voltage, ADC1 IN8 | raw × 567.0 / 4096 V | code, sweep |
| bridge current, ADC1 IN9 | ±26.4 A full scale | code |
| backup voltage ADC1 IN1; midpoint, bridge side, grid ADC2 IN3/4/5 | ±475.4 V full scale | code, sweep |
| backup current, ADC2 IN17 | ±20 A full scale | code |
| DC parts of current and voltage, ADC1 IN3, ADC2 IN13 | held at the reference | code |
| board NTCs, ADC3 IN12/IN1 | 100 kΩ, 30 kΩ pull-up | sweep |
| zero crossings | TIM2 channel 3 grid, channel 4 bridge side | code, behaviour |
| relays | PB13 and PB14 in series between grid and backup socket, PB15 between socket and bridge | behaviour (the firmware's relay self-test) |
| PA12 / PC8 out | the DC/DC's PA12 / PB6 | code on both sides, behaviour |
| PC14 out | set once connected; not connected to anything here | code |
| settings EEPROM | 24Cxx at 0x57, bit-banged on PC6/PC7 | trace; size and two-byte addresses are assumed |
| links | UART5 to the control, USART1 to the DC/DC, both 19200 baud (UART5 from HSI16) | trace |

After start-up the inverter waits about 20 s, tests the relays one by one,
and connects.  The bus follows the battery through the DC/DC (about 390 V at 60 %
SOC) in both directions; with the DC/DC idle the inverter lets it rise to 500 V.

## Not from the firmware (estimates)

* The DC/DC's ratio of 60: it puts the bus at 360 V, below which the inverter
  stops feeding in, with the cells at 3.0 V, and just under the 430 V at which
  the DC/DC pauses with full cells.  No image names the ratio.
* Its resistance (1 Ω seen from the bus), resonance (62 kHz, between the two
  operating frequencies), Lm/Lr, Q, efficiency; current rises with the square of
  the duty.
* 25 W taken from the DC bus while the bridge switches (5 W otherwise).  The
  amount is inferred: before charging, the inverter's regulator takes 20 W from
  the grid for some seconds while the DC/DC is still set to discharge.  Without
  a consumer on the bus that raises it to the 550 V protection.
* Bus capacitance, filter inductor and capacitor, resistances, heating.
* The two processes exchange bus voltage and battery current every 2 ms, so the
  DC/DC sees the 100 Hz ripple in steps and its fast protections are not tested.
* Hardware protection comparators, fan and LEDs: not modelled (never tripping).
