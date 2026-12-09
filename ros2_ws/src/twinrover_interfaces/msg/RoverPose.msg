# One rover's pose in the fleet's shared map, on /fleet/poses (contract 2.4).
# Each rover's fleet_member publishes its own at 2 Hz. Every rover reads all of
# them, so its costmaps see the others (issue 37).

std_msgs/Header header      # frame_id = map, the map every rover shares; stamp = when the pose was looked up
string rover                # the rover's namespace, such as rover_1
geometry_msgs/Pose pose     # base_footprint in map
float32 radius              # meters: the rover's circumscribed radius, from its profile's footprint
