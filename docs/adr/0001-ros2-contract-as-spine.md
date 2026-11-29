# 0001. One ROS 2 contract for sim, rover and replay

- **Status:** Accepted
- **Date:** 2026-11-28

## Context

Navigation and learned policies are developed in Unity and must run on the real rover unchanged. Recorded runs must also play back into the same tools. Most similar projects use Unity either as a training sim or as a visualizer, and code written against one doesn't run on the other.

## Decision

Sim, rover and replay publish the same ROS 2 topics, message types, frames and units, defined in [docs/ros2-contract.md](../ros2-contract.md). Unity reaches ROS 2 only through an `IRosBridge` interface. The contract is versioned: additive changes bump the minor version; breaking changes bump the major version and need an ADR.

## Consequences

- Nav2, the policy runtime and tooling never branch on "sim or real".
- Every new sensor needs a contract entry, a real driver and a Unity twin before it is used.
- The bridge library can be replaced (ROS-TCP-Connector is in maintenance) by changing one Unity folder.
