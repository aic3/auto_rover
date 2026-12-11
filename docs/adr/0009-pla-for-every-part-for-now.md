# 0009. Every part prints in PLA for now

- **Status:** Accepted
- **Date:** 2026-12-06
- **Amended:** 2026-12-11. The printer is an MK3S, not an MK3, as its firmware (Prusa-Firmware 3.14.1) reports. The build volume is the same.

## Context

[ADR 0002](0002-pla-first-asa-for-outdoor.md) prints rigid parts in PLA for iterations 0–6 and the tires, bumper and seals in TPU 95A throughout. The owner's printer is a Prusa i3 MK3S, with a 250 × 210 × 210 mm build volume and an open frame. On 2026-12-06 the owner asked for every part to print in PLA for now, with other materials later.

The parts this touches before iteration 7 are P06 tires (iteration 1), P11 bumper (iteration 3) and the P15 mic pod's isolators (iteration 4). P18, P19 (PETG) and P23 (translucent PETG) print in PLA with no design change. The seals, P03, P13's ring and P22, are only for iteration 7.

## Decision

Every part prints in PLA on the MK3S until we decide to switch. The profile says so: `materials.flexible` is `PLA` in `base.yaml`, so `cad/params` gives `flexible_material = "PLA"` and the part CAD draws the PLA version. The outdoor profile sets it back to `TPU95A`. Each part is still designed so its target material can replace PLA later without changing the other side of its joint:

- **P06 tire:** a rigid PLA ring with the same lug tread, keyed onto the hub at `latch_clearance` instead of the TPU's `key_clearance`, and held by the same side ring (joint D). Two shallow grooves take O-rings or rubber bands if it slips.
- **P11 bumper:** PLA flexure tabs, thinner and longer than the TPU ones, sized for the microswitches' travel. We propose 2 mm until we pick the switch. They use the same slots in P01 (joint H).
- **P15 isolators:** foam pads until TPU.
- **Seals:** not printed until iteration 7. A PLA gasket can't seal.

Every part must fit the MK3S's build volume.

## Consequences

- One printer and one filament cover iterations 1–6, and only the PLA tolerance coupon is needed now.
- Rigid tires grip less and transmit more vibration than TPU. The iteration 1 system identification measures wheel slip on our floors with PLA tires, and the sim's friction is set from that, not from a TPU guess. If PLA tires slip too much, we add O-rings or move to TPU early.
- A PLA bumper flexure creeps and can crack after many hits. Check the bumper's return after iteration 3's tests.
- Iteration 7 still needs ASA, which needs an enclosure, and the MK3S is open. We plan to add an enclosure to the MK3S rather than buy a second printer. The owner can change that before iteration 7.
