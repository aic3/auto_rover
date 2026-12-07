#!/usr/bin/env bash
# Get the ROS image for CI's Nav2 drive (the `sim` job in
# .github/workflows/unity.yml) onto this runner, and print its name:
#
#   tools/ros_ci_image.sh ghcr.io/aic3/auto_rover/ros-ci
#
# The image is ROS_IMAGE (ros:lyrical-ros-base by default) with everything
# rosdep says ros2_ws/src needs to build and run, and colcon. Installing that
# took about 2 min of every run, so we keep the result in the GitHub container
# registry and pull it instead.
#
# The tag is a hash of what decides those packages: the base image's name,
# every package.xml under ros2_ws/src (ROS-TCP-Endpoint's too, so clone it
# first), this script, and the ISO week. So a dependency change gets a new
# image, and the packages are at most a week behind the ROS apt repo. When the
# tag isn't in the registry yet, this builds it the way the job used to and
# pushes it. A failed push only warns, since this run still has the image.
#
# Run from the repo root, logged in to the registry. Progress goes to stderr,
# and the image name is the only line on stdout.
set -euo pipefail

repo="${1:?usage: tools/ros_ci_image.sh REGISTRY/NAME}"
base="${ROS_IMAGE:-ros:lyrical-ros-base}"
distro="${ROS_DISTRO_NAME:-lyrical}"

tag="$({
  echo "$base"
  date -u +%G-W%V
  find ros2_ws/src -name package.xml -print0 | LC_ALL=C sort -z | xargs -0 sha256sum
  sha256sum < "${BASH_SOURCE[0]}"
} | sha256sum | cut -c1-16)"
image="$repo:$tag"

if docker pull -q "$image" >&2 2>/dev/null; then
  echo "pulled $image" >&2
  echo "$image"
  exit 0
fi

echo "building $image from $base" >&2
name="ros-ci-image-build-$$"
trap 'docker rm -f "$name" >/dev/null 2>&1 || true' EXIT
docker run --name "$name" -v "$PWD/ros2_ws/src:/ws/src:ro" -w /ws "$base" bash -c "
  set -eo pipefail
  echo force-unsafe-io > /etc/dpkg/dpkg.cfg.d/ci-unsafe-io
  printf 'path-exclude=/usr/share/doc/*\npath-exclude=/usr/share/man/*\n' > /etc/dpkg/dpkg.cfg.d/ci-no-docs
  apt-get update -q
  rosdep update --rosdistro $distro > /dev/null
  # What the nodes need to build and run, without the test dependencies. As in
  # checks.yml, one apt-get call and no Recommends.
  packages=\"\$(rosdep install --from-paths src --ignore-src --simulate --rosdistro $distro \
    -t build -t buildtool -t build_export -t buildtool_export -t exec | awk '/apt-get install/ {print \$NF}')\"
  apt-get install -y -q --no-install-recommends python3-colcon-common-extensions \$packages
  rm -rf /var/lib/apt/lists/*" >&2
docker commit -q \
  --change "LABEL org.opencontainers.image.source=https://github.com/${GITHUB_REPOSITORY:-aic3/auto_rover}" \
  --change 'CMD ["bash"]' --change 'WORKDIR /' \
  "$name" "$image" >&2
docker push -q "$image" >&2 || echo "::warning::Couldn't push $image, so the next run builds it again" >&2
echo "$image"
