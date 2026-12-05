#!/usr/bin/env bash
# Clone the ROS-TCP-Connector source that the Unity compile check builds
# against, and check it's the commit we expect, since a tag can move:
#
#   tools/fetch_ros_tcp_connector.sh [DIR]     # default /tmp/ros-tcp-connector
#
# The Unity project must use the same version (unity/README.md, Dependencies).
set -euo pipefail

TAG=v0.7.0
COMMIT=c27f00c6cf750d2d0564349b3039d19aa3925e7c
dir="${1:-/tmp/ros-tcp-connector}"

if [ ! -d "$dir/.git" ]; then
  git -c advice.detachedHead=false clone -q -b "$TAG" --depth 1 https://github.com/Unity-Technologies/ROS-TCP-Connector.git "$dir"
fi
actual="$(git -C "$dir" rev-parse HEAD)"
if [ "$actual" != "$COMMIT" ]; then
  echo "$dir is at $actual, but ROS-TCP-Connector $TAG should be $COMMIT. Remove it and run this again." >&2
  exit 1
fi
if [ -n "$(git -C "$dir" status --porcelain)" ]; then
  echo "$dir has local changes, so it isn't ROS-TCP-Connector $TAG as released. Remove it and run this again." >&2
  exit 1
fi
echo "ROS-TCP-Connector $TAG ($COMMIT) is in $dir"
