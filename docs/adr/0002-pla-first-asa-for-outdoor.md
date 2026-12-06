# 0002. PLA for iterations 0–6, ASA for outdoor

- **Status:** Accepted. Superseded by [0009](0009-pla-for-every-part-for-now.md) for the TPU parts, which print in PLA for now
- **Date:** 2026-11-28

## Context

The rover must eventually run outdoors, where UV and heat rule out PLA and favor ASA. But early iterations change parts often, ASA needs an enclosed printer, and most work is indoors.

## Decision

Print every rigid part in PLA for iterations 0–6 and keep those rovers indoors. Tires, bumper and seals are TPU throughout. In iteration 7, reprint exposed parts in ASA; parts inside the tub may stay PETG. One CAD model serves both materials, with per-material tolerance offsets stored in the robot profile.

## Consequences

- Faster, cheaper iteration early on.
- PLA softens around 55–65 °C: motor-pod temperature is logged in iteration 1, and P04 moves to PETG if it creeps.
- Load paths are designed for creep from the start (ribs and slots, never clamp preload), so the ASA reprint needs no redesign.
