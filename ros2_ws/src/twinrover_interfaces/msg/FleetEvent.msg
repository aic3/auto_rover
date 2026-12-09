# Something a rover or the coordinator tells the fleet, on /fleet/events
# (contract 2.4).

uint8 FOUND_OBJECT = 1      # the rover found what it was asked to look for
uint8 NEED_HELP = 2         # the rover asks a person to step in
uint8 BLOCKED = 3           # Nav2 aborted the rover's goal
uint8 LOST_CONTACT = 4      # the coordinator heard no pose from the rover for a while
uint8 BACK_IN_CONTACT = 5   # the coordinator hears the rover's poses again

std_msgs/Header header      # frame_id = map when position is set
string rover                # the namespace of the rover the event is about
uint8 kind                  # one of the constants above
string detail               # a short sentence for people, such as Nav2's error message
bool has_position           # false when the event has no place, such as LOST_CONTACT
geometry_msgs/Point position
