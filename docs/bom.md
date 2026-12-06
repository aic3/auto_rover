# Bill of materials (one rover)

Prices are approximate estimates in USD unless a source is linked; check current listings before buying. Grouped by the iteration that first needs each item, so purchases follow the plan.

| Item | Qty | Approx. cost | Iteration | Note |
| --- | --- | --- | --- | --- |
| PLA filament | ~1.5 kg | 35 | 0–1 | Coupons, chassis and tires. Every part prints in PLA for now ([ADR 0009](adr/0009-pla-for-every-part-for-now.md)) |
| TPU 95A filament | ~0.25 kg | 20 | 7, or earlier if we switch the tires | Seals in iteration 7, and tires and bumper once we switch from PLA |
| M3 screws, ~40 heat-set inserts, captive nuts | 1 set | 15 | 1 | |
| ESP32-S3 dev board | 1 | 15 | 1 | |
| 12 V gearmotors with Hall encoders (JGA25-370 class) | 4 | 60 | 1 | |
| Dual motor driver (TB6612 / DRV8833 class) | 2 | 16 | 1 | |
| 9-axis IMU (BNO085 class) | 1 | 25 | 1 | |
| 3S Li-ion pack with BMS + charger | 1 | 60 | 1 | |
| 5 V buck, INA219, fuse, kill switch, e-stop button | 1 set | 30 | 1 | |
| Long-range RC receiver | 1 | 20 | 1 | Transmitter not included |
| Raspberry Pi 5 (8 GB) + cooler + microSD | 1 | 110 | 2 | 8 GB for voice models |
| LDROBOT LD19 lidar kit | 1 | 104 | 2 | [RobotShop](https://www.robotshop.com/products/hiwonder-ld19-d500-lidar-developer-kit-360-dtof-laser-scanner-supports-ros1-2-raspberry-pi-jetson-nano) |
| VL53L5CX 8×8 ToF breakout | 2 | 65 | 3 | $32.50 each at [SparkFun](https://www.sparkfun.com/sparkfun-qwiic-tof-imager-vl53l5cx.html) |
| Bumper microswitches | 2 | 5 | 3 | |
| Mic array | 1 | 35 | 4 | ReSpeaker class |
| I2S amp + 3 W speaker | 1 | 12 | 4 | MAX98357A class |
| LED strip for light pipe, mesh for grilles | 1 | 10 | 4 | |
| ASA filament | ~1 kg | 30 | 7 | Needs an enclosure for the MK3 |
| Membrane vent, ToF cover windows, sealed connectors | 1 set | 20 | 7 | |
| RTK GNSS board + antenna | 1 | 250 | Later: GNSS add-on | Only needed for open outdoor areas ([ADR 0004](adr/0004-gnss-as-optional-add-on.md)). Needs NTRIP or your own base station for corrections |
| Pi Camera Module 3 | 1 | 25 | Later | Vision policies |

**Approximate total:** a v1 rover comes to about $660. That covers iterations 0–7, indoor and outdoor, with voice. Adding the GNSS brings it to about $910, and the camera to about $935. The RC transmitter and gamepad aren't included. The base station is any laptop or mini PC running ROS 2.
