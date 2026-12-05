# One frame from a multizone time-of-flight imager (e.g. ST VL53L5CX), real or simulated.
# Contract v1. Ranges are row-major from the sensor's top-left zone as seen from behind it.

std_msgs/Header header      # frame_id = <sensor>_link
uint8 rows                  # 8 for 8x8 mode, 4 for 4x4
uint8 cols
float32 fov_deg             # square field of view
float32 range_max           # meters
float32[] ranges            # meters, length rows*cols; NaN = no valid target
uint8[] status              # per-zone status from the driver; 0 = valid, 255 = no target within range_max (contract 2.2)
