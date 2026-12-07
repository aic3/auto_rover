# Bill of materials (one rover)

Prices are in USD and grouped by the iteration that first needs each item, so purchases follow the plan. We pick the cheapest listing that fits and prefer Amazon when its price is close to the cheapest.

How to read the cost column:

- **Checked** means we read the price on the seller's page between 2026-10-26 and 2026-12-07.
- **About** means an estimate. Our tools can't load Amazon listings, so most Amazon prices are typical street prices. Check the listing before you buy.
- Where an Amazon listing offers variants (color, RPM, voltage), the note says which one to pick.

| Item | Qty | Approx. cost | Iteration | Where to buy | Note |
| --- | --- | --- | --- | --- | --- |
| PLA filament | ~1.5 kg | about 28 | 0–1 | [Amazon: Elegoo PLA 2 × 1 kg](https://www.amazon.com/ELEGOO-Filament-Dimensional-Accuracy-Cardboard/dp/B0CP449DR1) | Coupons, chassis and tires. Every part prints in PLA for now ([ADR 0009](adr/0009-pla-for-every-part-for-now.md)) |
| TPU 95A filament | ~0.25 kg | about 22 | 7, or earlier if we switch the tires | [Amazon: Overture HS TPU 95A, 1 kg](https://www.amazon.com/OVERTURE-Filament-Flexible-Consumables-Dimensional/dp/B08BC654PS) | Seals in iteration 7, and tires and bumper once we switch from PLA. The smallest common spool is 1 kg |
| M3 heat-set inserts, 4.0 mm OD × 5.7 mm | 100 | 10, checked | 1 | [Amazon: ruthex RX-M3x5.7, 100 pcs](https://www.amazon.com/ruthex-M3-Threaded-Inserts-RX-M3x5-7/dp/B08BCRZZS3) | $9.99 on 2026-12-06. Joints A, C and D need about 42 |
| M3 screws and nuts | 1 kit | about 13 | 1 | [Amazon: SVLING M3 kit, 6–30 mm, 750 pcs](https://www.amazon.com/Socket-Screws-Bolts-Washers-Stainless/dp/B0GQZ79PND) | Includes the 12 × M3 × 8 for joint D and the M3 × 12 and × 16 for joints A and C |
| M3 × 8 cup-point set screws | 50 | about 8 | 1 | [Amazon: MonsterBolts, 50 pcs](https://www.amazon.com/50-M3-0-50-8mm-Stainless-MonsterBolts/dp/B079541R6D) | One per P05 hub |
| ESP32-S3 dev board | 1 | about 18 | 1 | [Amazon: ESP32-S3-DevKitC-1 N16R8, 2-pack](https://www.amazon.com/ESP32-S3-DevKitC-1-Development-Dual-Core-Bluetooth/dp/B0H7HYYL7G) | The 2-pack costs little more than one board and gives a bench spare |
| 12 V gearmotors with Hall encoders (JGA25-370 class) | 4 | 58, checked | 1 | [RobotShop: Aslong 25D 12 V 130 RPM](https://www.robotshop.com/products/aslong-motor-25d-12v-130rpm-1kgcm-brushed-dc-gear-motor-w-encoder) ($14.55 each) or [Amazon: JGA25-370](https://www.amazon.com/JGA25-370-Encoder-Torque-Electric-280rpm/dp/B0DJXL1B9Q) (pick 12 V, 130 RPM) | 130 RPM at no load on a 50 mm wheel radius gives about 0.68 m/s. Under load it will run slower, likely near or below our 0.6 m/s `max_speed`. 4 mm output shaft. Not yet confirmed: RPM against torque, and the shaft's D-flat for the P05 bore |
| Dual motor driver (TB6612 class) | 2 | about 9 | 1 | [Amazon: Teyleten TB6612FNG, 3-pack](https://www.amazon.com/Dual-Motor-Driver-Module-TB6612FNG/dp/B08J3S6G2N) | [Pololu](https://www.pololu.com/product/713) is $4.95 each, checked, plus shipping. Check stall current against the 1.2 A continuous rating |
| 9-axis IMU (BNO085 class) | 1 | 30, checked | 1 | [Adafruit 4754](https://www.adafruit.com/product/4754) or [Amazon: Adafruit 4754](https://www.amazon.com/Adafruit-Orientation-Fusion-Breakout-4754/dp/B0DXKNF7LW) | $29.50 at Adafruit. Cheaper unbranded BNO085 boards exist, but quality varies |
| 3S Li-ion pack with BMS | 1 | about 32 | 1 | [Amazon: 11.1 V 5200 mAh 3S2P 18650](https://www.amazon.com/AOSHITU-5200mAh-Lithium-Ion-Rechargeable-Replacement/dp/B0DDXDL76H) | Not yet confirmed: pack size. Check the BMS's continuous current covers four motors, and size P18 to the pack you buy |
| 12.6 V 2 A charger | 1 | about 13 | 1 | [Amazon: TalentCell 12.6 V 2 A](https://www.amazon.com/TalentCell-Lithium-Battery-Charger-Rechargeable/dp/B07P8DMSZ8) | Match the plug to the pack |
| 5 V 5 A buck, USB-C out | 1 | about 10 | 1 | [Amazon: PlusRoc 12/24 V to 5 V 5 A](https://www.amazon.com/dp/B0FD6M8D7K) | Feeds the Pi 5, lidar and logic. It can't tell the Pi it supplies 5 A, so set `usb_max_current_enable=1` in `config.txt`, or the Pi limits its USB ports to 600 mA in total. With 1.6 A of USB loads the Pi can draw close to 5 A on its own, so keep the lidar and logic small or give them their own regulator |
| INA219 current sensor | 1 | about 7 | 1 | [Amazon: HiLetgo INA219, 2-pack](https://www.amazon.com/HiLetgo-INA219-Bi-Directional-Current-Breakout/dp/B07VL8NY32) | |
| Inline blade fuse holder | 1 | about 8 | 1 | [Amazon: 14 AWG holders with 15 A fuses, 6 sets](https://www.amazon.com/Gaoekoius-Waterproof-Inline-kits-6pcs-connectors/dp/B0CYV2JV3S) | Swap in a fuse sized to the pack |
| Kill switch | 1 | about 8 | 1 | [Amazon: KCD4 rocker 20 A, 3 pcs](https://www.amazon.com/dp/B099J51RHR) | |
| E-stop button | 1 | about 8 | 1 | [Amazon: uxcell 22 mm latching NC](https://www.amazon.com/Uxcell-a14122300ux0109-Emergency-Latching-Mushroo/dp/B00W947PS0) | |
| Long-range RC receiver (ExpressLRS) | 1 | about 17 | 1 | [Amazon: RadioMaster RP1](https://www.amazon.com/RadioMaster-Receiver-ExpressLRS-Antenna-Transmitter/dp/B0BZY2M4BS) | CRSF output to the ESP32. Transmitter not included, and it must be ELRS 2.4 GHz |
| Raspberry Pi 5 (8 GB) | 1 | 175, checked | 2 | [PiShop.us](https://www.pishop.us/product/raspberry-pi-5-8gb/) | Raspberry Pi raised prices through 2026 because of memory costs. Amazon was $199.76 on 2026-11-15. 8 GB for voice models |
| Pi 5 Active Cooler | 1 | 14, checked | 2 | [Adafruit 5815](https://www.adafruit.com/product/5815) or [Amazon: official cooler](https://www.amazon.com/Official-Active-Cooler-Raspberry-Temperature-Controlled/dp/B0CNW52ZMC) | $13.50 at Adafruit |
| microSD card, 64 GB | 1 | about 20 | 2 | [Amazon: Samsung EVO Select 64 GB](https://amazon.com/SAMSUNG-Adapter-microSDXC-MB-ME64KA-AM/dp/B09B1F9L52) | SanDisk Extreme 64 GB was $30.51 on Amazon on 2026-12-06 |
| LDROBOT LD19 lidar kit | 1 | 104 | 2 | [RobotShop: Hiwonder LD19](https://www.robotshop.com/products/hiwonder-ld19-d500-lidar-developer-kit-360-dtof-laser-scanner-supports-ros1-2-raspberry-pi-jetson-nano) or [Amazon: Hiwonder LD19](https://www.amazon.com/LD19-Lidar-Developer-Omnidirectional-Raspberry/dp/B0BMXFCDRZ) | RobotShop price from an earlier check. Buy from Amazon if it's within a few dollars |
| VL53L5CX 8×8 ToF breakout | 2 | 40, checked | 3 | [Pololu 3417](https://www.pololu.com/product/3417) | $19.95 each. SparkFun's board is $32.50 and was on backorder |
| Bumper microswitches | 2 | about 7 | 3 | [Amazon: HiLetgo KW12-3 roller lever, 10 pcs](https://www.amazon.com/HiLetgo-KW12-3-Roller-Switch-Normally/dp/B07X142VGC) | |
| Mic array (ReSpeaker class) | 1 | 25, checked | 4 | [Seeed: ReSpeaker Lite](https://www.seeedstudio.com/ReSpeaker-Lite-p-5928.html) | $24.90. USB 2-mic array with onboard echo cancellation |
| I2S amp + 3 W speaker (MAX98357A class) | 1 | about 10 | 4 | [Amazon: NULLLAB MAX98357A + 3 W speaker kit](https://www.amazon.com/dp/B0FSZQRWSF) | |
| LED strip for light pipe | 1 m | about 10 | 4 | [Amazon: BTF-LIGHTING WS2812B, 1 m, 60 LED, IP30](https://www.amazon.com/BTF-LIGHTING-WS2812B1M60LW30-BTF-LIGHTING-WS2812B-IC-RGB-5050SMD-Pure-Gold-Individual-Addressable-LED-Strip-High-Quality-3-28FT-60LED-60LED-m-Flexible-Full-Color-IP30-DC5V-for-DIY-Chasing-Color-Project-No-Adapter-or-Controller/dp/B01CDTE9UC) | |
| Mesh for grilles | 1 pack | about 10 | 4 | [Amazon: 20-mesh stainless, 12 × 12 in, 4 sheets](https://www.amazon.com/dp/B0C5XB1GJ6) | |
| ASA filament | ~1 kg | about 25 | 7 | [Amazon: Overture ASA, 1 kg](https://www.amazon.com/OVERTURE-Filament-Consumables-Dimensional-Accuracy/dp/B08PF938JJ) | Needs an enclosure for the MK3 |
| Membrane vent | 1 pack | about 8 | 7 | [Amazon: M12 × 1.5 IP68 vent plugs, 5 pcs](https://www.amazon.com/Waterproof-Breather-Screw-Valve-M12x1-5/dp/B0H8K4VDM2) | |
| ToF cover windows | 1 pack | about 7 | 7 | [Amazon: 1 mm clear acrylic, 4 × 6 in, 2 pcs](https://www.amazon.com/Acrylic-Sheets-Plexiglass-Crafts-Picture/dp/B0F27V25VG) | Cut to size. Test for crosstalk, since plain acrylic isn't a tuned IR window |
| Sealed connectors | 1 pack | about 12 | 7 | [Amazon: GX12 4-pin, 5 pairs](https://www.amazon.com/DIYhz-Circular-Aviation-Connector-Waterproof/dp/B089YTG1SX) | |
| RTK GNSS board | 1 | 260, checked | Later: GNSS add-on | [SparkFun GPS-RTK2 (ZED-F9P)](https://www.sparkfun.com/sparkfun-gps-rtk2-board-zed-f9p-qwiic-gps-15136.html) | $259.95. Only needed for open outdoor areas ([ADR 0004](adr/0004-gnss-as-optional-add-on.md)). Needs NTRIP or your own base station for corrections |
| Multiband GNSS antenna | 1 | about 40 | Later: GNSS add-on | [Amazon: Meshnology G7 L1/L2/L5 helix](https://www.amazon.com/Meshnology-Active-GNSS-Helix-Antenna/dp/B0HB4V4KPM) | The board needs a U.FL-to-SMA pigtail |
| Pi Camera Module 3 | 1 | 29, checked | Later | [PiShop.us](https://www.pishop.us/product/raspberry-pi-camera-module-3/) | $29.25. Amazon showed it unavailable on 2026-11-18. Vision policies |

**Approximate total:** a v1 rover comes to about $766. That covers iterations 0–7, indoor and outdoor, with voice. The Raspberry Pi 5 accounts for most of the rise from our earlier $660 estimate, which also undercounted its own rows by $27. Adding the GNSS brings it to about $1,066, and the camera to about $1,095. Many packs hold spares, so a second rover costs less. The RC transmitter and gamepad aren't included. The base station is any laptop or mini PC running ROS 2.
