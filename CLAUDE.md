# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`mars_lib` (MaRS, *A Modular and Robust Sensor-Fusion Framework*, RA-L 2021, AAU Klagenfurt CNS
group) is a header-heavy C++ library for recursive (error-state EKF) multi-sensor fusion. Its key
idea is covariance segmentation: the IMU-driven core (navigation) state is propagated alone, and
each update sensor keeps its own calibration state, covariance and core cross-covariance that are
merged in only when a measurement of that sensor arrives (with eigenvalue correction of the
stale blocks). Sensors can be added/removed at runtime, out-of-order measurements are handled by
re-processing the single chronological buffer. No ROS dependency (ROS wrappers live in separate
repos, e.g. `mars_ros`).

## Build

```bash
mkdir build && cd build
cmake -DCMAKE_BUILD_TYPE=Release [-DOPTION_BUILD_EXAMPLES=ON] [-DOPTION_BUILD_DOCS=OFF] ..
make -j
```

CMake downloads and builds its dependencies via ExternalProject (`cmake/EigenConfig.cmake`,
`Findyaml-cpp.cmake`, `BoostConfig.cmake` from archives.boost.io); googletest is vendored in
`source/tests/googletest`. Network access is needed at configure/build time. Docs (Doxygen +
graphviz, `OPTION_BUILD_DOCS`, default ON) take several minutes.

## Run / test

- `make test` (custom target, not ctest) builds and runs `mars-test` (99 unit tests on all
  classes) and `mars-e2e-test` (7 end-to-end tests: IMU propagation, IMU+pose update, outliers,
  out-of-order, perf) on data unpacked from `source/tests/test_data.tar.gz`.
- Examples (`OPTION_BUILD_EXAMPLES=ON`): `mars_thl` (IMU + 6-DoF pose sensor on the bundled
  simulated trajectory in `source/examples/mars_thl/sim_data/thl`, writes
  `/tmp/mars_core_state.csv`, `/tmp/mars_pose_state.csv`, `/tmp/mars_pose_meas.csv`),
  `mars_insane_dataset` (needs the external INSANE dataset), `mars_cmd` (prints a banner).
- `configure_file` writes generated headers into `include_local/` inside the source tree.

## Architecture

- `source/mars/include/mars/core_logic.h` (`CoreLogic::ProcessMeasurement`, propagation, update,
  out-of-order re-processing), `core_state.h` (IMU core state, propagation model),
  `buffer.h` (single chronological buffer with meta tags), `ekf.h`, `nearest_cov.h`.
- `sensors/<type>/`: `*_sensor_class.h` (update model, Jacobians), `*_measurement_type.h`,
  `*_sensor_state_type.h`; types: imu, pose, position, vision, gps, gps_w_vel, mag, pressure,
  attitude, velocity, bodyvel, empty.
- `data_utils/`: CSV readers for sim data / bags exported to CSV, `write_csv.h`.
- `source/tests/`, `source/examples/`, `deploy/` (packaging, PPA recipe, docker test script).

## Docker

- Upstream: lowercase `dockerfile` (Ubuntu 22.04 toolchain) + `deploy/scripts/docker_application_test.sh`;
  run with the source mounted read-only at `/source`; it copies, builds (incl. docs) and runs `make test`.
  ```bash
  docker build --progress=plain -f dockerfile -t osrr/aau-cns__mars_lib:upstream .
  docker run --rm --network=host -v "$(pwd)":/source:ro osrr/aau-cns__mars_lib:upstream
  ```
- Replication demo: `docker/Dockerfile.demo` (layered on the upstream image, bakes in and builds the
  source with examples, docs off) and `docker/demo/run_demo.bash` (unit tests, e2e tests, `mars_thl`
  scored against the bundled ground truth by `docker/demo/eval_thl.py`, prints `[demo] RESULT: PASS|FAIL`).
  ```bash
  docker build --progress=plain -f docker/Dockerfile.demo -t osrr/aau-cns__mars_lib:demo .
  docker run --rm --name osrr_mars_lib osrr/aau-cns__mars_lib:demo
  ```

<!-- osrr-prebuilt-image -->
- Prebuilt image (instead of building): the fork's GitHub Actions workflow (`.github/workflows/osrr-docker.yml`)
  builds this Dockerfile on every push to `osrr-replication` and publishes it as a public package (linux/amd64):
  `docker pull ghcr.io/opensourceroboticsrepos/aau-cns__mars_lib:demo`
  `docker tag ghcr.io/opensourceroboticsrepos/aau-cns__mars_lib:demo osrr/aau-cns__mars_lib:demo`
  then use the same `docker run` command as above. The demo itself still runs locally (data/GPU as noted above).
