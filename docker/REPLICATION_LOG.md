---
venue: RAL
year: 2021
repo: aau-cns__mars_lib
url: https://github.com/aau-cns/mars_lib
commit: 2abe257
paper: "MaRS: A Modular and Robust Sensor-Fusion Framework"
languages: C++
ros: none
upstream_docker: "dockerfile works (lowercase `dockerfile`, Ubuntu 22.04 toolchain + deploy/scripts/docker_application_test.sh with source mounted at /source; builds lib + docs and runs make test: 99 + 7 gtests passed)"
replication_files: CLAUDE.md, docker/Dockerfile.demo, docker/demo/run_demo.bash, docker/demo/eval_thl.py
base_image: osrr/aau-cns__mars_lib:upstream (built from upstream `dockerfile`, FROM ubuntu:22.04)
gpu_required: "no"
data: bundled (gtest test_data.tar.gz, THL simulated flight in source/examples/mars_thl/sim_data)
demo: builds MaRS with examples, runs mars-test (unit) and mars-e2e-test (IMU prop / IMU+pose / OOO / outliers), then the mars_thl IMU+pose fusion example scored against the bundled ground-truth trajectory
run_command: docker build --progress=plain -f dockerfile -t osrr/aau-cns__mars_lib:upstream . && docker build --progress=plain -f docker/Dockerfile.demo -t osrr/aau-cns__mars_lib:demo . && docker run --rm --name osrr_mars_lib osrr/aau-cns__mars_lib:demo
result: success
result_detail: "mars-test 99/99 passed, mars-e2e-test 7/7 passed (final pose errors ~3e-6 m); THL 90 s IMU+pose fusion: position RMSE 0.017 m, attitude RMSE 0.72 deg after 10 s, pose-sensor calibration recovered to <2 mm; identical over 2 runs"
fixes: none needed upstream; demo layer bakes the source in, builds with OPTION_BUILD_EXAMPLES=ON and docs off; own evaluator against traj.csv because the GT constants hard-coded in mars_thl_example.cpp are stale
image_size: 2.1 GB (upstream image 0.75 GB)
build_minutes: 5 (upstream image <1, demo layer ~4; upstream run-time build incl. docs ~10)
work_minutes: 35
date: "2026-12-05"
---

## Summary

MaRS is a stand-alone C++ (no ROS) error-state EKF framework with covariance segmentation for
modular multi-sensor fusion. The repo's lowercase `dockerfile` (Ubuntu 22.04 toolchain) together
with `deploy/scripts/docker_application_test.sh` worked unchanged: with the source mounted at
`/source` it downloads Eigen/yaml-cpp/Boost, builds the library and Doxygen docs and runs the
gtest suites (99 unit + 7 end-to-end tests, all passed). A demo layer (`docker/Dockerfile.demo`)
bakes the source into the image, builds tests and examples (docs off), and the default command
runs the unit tests, the end-to-end tests and the `mars_thl` example (IMU + 6-DoF pose sensor on a
bundled 90 s simulated trajectory with initial-calibration estimation), scoring the latter against
the bundled ground truth. CPU only, ~1 min run time.

## Repository

- CMake (cginternals cmake-init template), C++; deps fetched via ExternalProject (Eigen from
  gitlab, yaml-cpp from GitHub, Boost from archives.boost.io); googletest vendored.
- `source/mars` library (core logic, buffer, core state, sensor modules: imu, pose, position,
  vision, gps, gps_w_vel, mag, pressure, attitude, velocity, bodyvel), `source/tests`
  (`mars-test`, `mars-e2e-test`, `test_data.tar.gz`), `source/examples` (`mars_thl`,
  `mars_insane_dataset` (external INSANE dataset), `mars_cmd`), `deploy/` (packaging, PPA recipe,
  docker test script), lowercase `dockerfile`.

## Steps

1. Read README, CMake files, `dockerfile`, `deploy/scripts/docker_application_test.sh`, examples.
2. Built the upstream `dockerfile` unchanged as `osrr/aau-cns__mars_lib:upstream` (<1 min).
3. Ran it as documented (`--network=host -v $PWD:/source:ro`): the script copies the source,
   builds (incl. Boost bootstrap and 426-graph Doxygen docs, ~10 min) and runs `make test`:
   `[  PASSED  ] 99 tests.` and `[  PASSED  ] 7 tests.` Only `-Wunused-variable` warnings.
4. Wrote `docker/Dockerfile.demo` (FROM the upstream image, adds python3-numpy, `COPY .`, cmake
   with `OPTION_BUILD_EXAMPLES=ON -DOPTION_BUILD_DOCS=OFF`, builds mars-test, mars-e2e-test,
   mars_thl, unTar), `docker/demo/run_demo.bash` and `docker/demo/eval_thl.py` (timestamp match
   of `/tmp/mars_core_state.csv` with `traj.csv`, position/velocity/attitude RMSE after 10 s of
   convergence, final pose-sensor calibration; PASS if position RMSE < 0.1 m). Built in ~4 min.
5. First run: PASS. Noticed `mars_thl` prints huge "p_wi error" values (~2e4 m): the final GT
   constants hard-coded in `mars_thl_example.cpp` do not belong to the bundled `traj.csv` (whose
   trajectory stays within a few metres; the estimate's final state matches traj.csv to 1 cm).
   Added a note line to the demo output; rebuilt and reran: identical metrics.

## Result

```
[demo] mars-test exit=0 [  PASSED  ] 99 tests.
[ RUN      ] mars_e2e_imu_pose_update.END_2_END_IMU_POSE_UPDATE
p_wi error [m]: [-0.0000001762 -0.0000006753  0.0000030950 ]
...
[==========] 7 tests from 5 test suites ran. (48434 ms total)
[  PASSED  ] 7 tests.
[demo] mars-e2e-test exit=0
[demo] mars_thl exit=0 wall=0.8 s
[eval] 18001 estimated core states, 18001 GT samples, 18001 matched
[eval] duration 90.0 s, GT path length 24.1 m
[eval] initial position error 5.000 m (filter initialised at p=(0,0,5))
[eval] after 10 s: position RMSE 0.0174 m, max 0.0843 m
[eval] after 10 s: velocity RMSE 0.0468 m/s
[eval] after 10 s: attitude RMSE 0.718 deg, max 3.895 deg
[eval] final errors: p 0.0116 m, v 0.0227 m/s, q 0.765 deg
[eval] final pose-sensor calibration (true p_ip=0, q_ip=I): p_ip [-0.0002 -0.002  -0.0004] q_ip(wxyz) [ 1.0000e+00  4.0583e-04 -1.5044e-05  2.1796e-05]
[eval] THL position RMSE 0.0174 m < 0.1 m -> OK
[demo] RESULT: PASS
```

## How to reproduce

```bash
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/aau-cns__mars_lib.git
cd aau-cns__mars_lib
docker build --progress=plain -f dockerfile -t osrr/aau-cns__mars_lib:upstream .
# upstream test workflow (builds at run time, incl. docs, ~10 min):
docker run --rm --name osrr_mars_lib_up --network=host -v "$(pwd)":/source:ro osrr/aau-cns__mars_lib:upstream
# replication demo (~1 min run):
docker build --progress=plain -f docker/Dockerfile.demo -t osrr/aau-cns__mars_lib:demo .
docker run --rm --name osrr_mars_lib osrr/aau-cns__mars_lib:demo
# options: -e DEMO_POS_RMSE_MAX=0.1  -v $PWD/out:/out (THL estimate CSVs)
```

## Limitations / notes

- All data is synthetic (the paper's real-world experiments are not bundled); the INSANE-dataset
  example needs external data and was not run. The paper's tables were not compared numerically.
- The checkout is MaRS v2.x (post-paper buffer redesign), not the exact RA-L 2020 code version.
- The THL demo scores only the core state against `traj.csv`; the "Chi Squared Detected" lines
  are the pose sensor's outlier gate firing on noisy measurements (expected).
- The 0.1 m threshold is a sanity bound chosen for the demo, not from the paper.
- Dependency archives are fetched at build time (gitlab Eigen, GitHub yaml-cpp, archives.boost.io);
  they resolved fine on 2026-12-05.
