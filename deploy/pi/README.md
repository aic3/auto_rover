# Setting up the rover's Pi

`setup.sh` turns a Pi 5 with Ubuntu 26.04 and ROS 2 Lyrical into a rover that starts by itself. You run it once, and again after a change here. It's written and tested on a PC, not yet on a Pi.

| What | How |
| --- | --- |
| **Starts on power-up** | `twinrover.service` runs bringup as your user, with the settings in `/etc/twinrover/twinrover.env`. It starts again 5 s after a crash. Its logs are in the journal and in `/var/log/twinrover`, where they're deleted after 3 days |
| **Fixed USB names** | udev rules name the ESP32 `/dev/twinrover-esp32` and the lidar's adapter `/dev/twinrover-lidar`, whatever order they're plugged in |
| **Clean shutdown** | A press on the Pi's power button shuts it down, which is Ubuntu Server's default. So does an empty battery, through `twinrover-poweroff.path` |
| **Clock** | chrony follows the network's time, and the service waits up to 20 s for it, once per power-up. Commands from another machine are dropped if its clock is more than 0.1 s ahead or 0.3 s behind ([ADR 0007](../../docs/adr/0007-stamped-velocity-commands.md)) |

## Set it up

Build the workspace first ([ros2_ws/README.md](../../ros2_ws/README.md)). Then, from the repo's root on the Pi:

```bash
sudo deploy/pi/setup.sh
sudo nano /etc/twinrover/twinrover.env    # the profile, and navigation:=true once the lidar is fitted
sudo reboot
```

The script leaves an existing `twinrover.env` alone, so you can run it again after a `git pull`.

If the rover drives where there's no internet, set `BASE_STATION` to the base station's address before you run it: `sudo BASE_STATION=192.168.1.10 deploy/pi/setup.sh`. chrony then follows that machine, which has to serve time too. Put `allow` in its chrony config, and `local stratum 10` if it has no internet either, or it won't hand out its own time.

## Use it

```bash
systemctl status twinrover        # is it running?
journalctl -fu twinrover          # what it says
sudo systemctl stop twinrover     # before you start bringup by hand
sudo systemctl disable twinrover  # don't start on power-up
```

**Turning the rover off:** press the power button once, wait until the Pi's LED turns red, about 10 s, then switch off the kill switch. Cutting the power while the Pi runs can damage its SD card. The Pi 5 has its button on the board's edge. If the shell hides it, solder a push button to the two J2 pads beside it.

**When the battery runs down,** `base_bridge` asks for a shutdown once the pack has been critical for 5 min, or once it's been too low for the ESP32 to drive the wheels for 30 s. That gives you time to drive the rover home by hand. It does that for bringup you start by hand too. It ignores readings under 6 V, so a Pi on bench power with the pack switched off stays on. The pack's own protection board would otherwise cut the power with the Pi running. The kill switch still has to go off afterward, because the 5 V converter keeps drawing a little current.

## If something's wrong

- **Another machine doesn't see the rover's topics:** the rover may have started before its Wi-Fi was up, and Fast DDS doesn't always notice a network that comes later. With the wheels off the ground or the e-stop on, run `sudo systemctl restart twinrover`. Check that `ROS_DOMAIN_ID` in `twinrover.env` matches too.
- **No `/dev/twinrover-esp32`:** check that the cable is in the DevKitC's **USB** connector, not **UART**. `lsusb` should list `303a:1001`.
- **`/dev/twinrover-lidar` is the ESP32's UART port:** both can use a CP2102 bridge. Unplug the UART cable, which you only need for flashing.
- **The rover doesn't move:** `ros2 topic echo /rover_1/diagnostics` says why the wheels are stopped.
