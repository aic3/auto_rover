// Generated from the robot profile by twinrover_description.profile --cad. Don't edit.
// Source: twinrover_v1_outdoor.yaml. Lengths in mm, angles in degrees.

profile_name = "twinrover_v1_outdoor";
environment = "outdoor";

// Geometry. base_link sits on the axle plane, centered between the wheels.
wheel_radius = 50;
wheel_width = 36;
wheelbase = 140;  // front-to-rear axle distance
track = 202;  // left-to-right wheel center distance
ground_clearance = 40;
lid_thickness = 4;
tub = [190, 160, 50];  // [length, width, height]
shell = [205, 176, 60];  // [length, width, height]
shell_z_bottom = 62;  // from the ground

// Materials, and the fits measured with cad/coupons (undef until measured).
rigid_material = "ASA";
flexible_material = "TPU95A";
tol_ASA_hole_offset = undef;
tol_ASA_insert_bore = undef;
tol_ASA_latch_clearance = undef;
tol_PLA_hole_offset = undef;
tol_PLA_insert_bore = undef;
tol_PLA_latch_clearance = undef;
tol_TPU95A_key_clearance = undef;

// Sensor poses in base_link: xyz in mm, rpy in degrees.
sensor_bumper_enabled = true;
sensor_bumper_xyz = [105, 0, -15];
sensor_bumper_rpy = [0, 0, 0];
sensor_gnss_enabled = false;
sensor_gnss_xyz = [46, 41, 60];
sensor_gnss_rpy = [0, 0, 0];
sensor_imu_enabled = true;
sensor_imu_xyz = [0, 0, 10];
sensor_imu_rpy = [0, 0, 0];
sensor_lidar_enabled = true;
sensor_lidar_xyz = [0, 0, 95];
sensor_lidar_rpy = [0, 0, 0];
sensor_mic_enabled = true;
sensor_mic_xyz = [-48, 45, 60];
sensor_mic_rpy = [0, 0, 0];
sensor_speaker_enabled = true;
sensor_speaker_xyz = [0, 75, 35];
sensor_speaker_rpy = [0, 0, 90.0002];
sensor_tof_left_enabled = true;
sensor_tof_left_xyz = [100, 49, 20];
sensor_tof_left_rpy = [0, 9.7403, 19.9962];
sensor_tof_right_enabled = true;
sensor_tof_right_xyz = [100, -49, 20];
sensor_tof_right_rpy = [0, 9.7403, -19.9962];
