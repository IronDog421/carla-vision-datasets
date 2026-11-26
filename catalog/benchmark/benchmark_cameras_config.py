"""Settings for benchmark_cameras.py. Edit the values here.

Only the server address can also come from the environment (CARLA_HOST, CARLA_PORT),
because it changes from machine to machine and not from run to run.
"""
import os

# --- Server ---------------------------------------------------------------------
HOST = os.environ.get("CARLA_HOST", "127.0.0.1")
PORT = int(os.environ.get("CARLA_PORT", "2000"))

# --- Cameras --------------------------------------------------------------------
WIDTH = 1920
HEIGHT = 1080
CAMS = 1            # identical cameras spawned at once in each configuration

# --- Measurement ----------------------------------------------------------------
DELTA = 0.05        # elapse time between ticks
SETTLE = 40         # ticks run ONCE after spawning the car, before any camera exists
                    # (car settles on its suspension); 40 ticks = 2 s of simulation
                    # considering DELTA = 0.05
WARMUP = 10         # ticks run per configuration, with the camera, not timed
                    # (exposure, DLSS history, caches)
TICKS = 10          # timed ticks per configuration
ROTATE_DEG = 0.5    # camera yaw added each tick; with a static view the path tracer
                    # (rt_lens) seems to reuse samples and looks far cheaper than it is;
                    # 0 = static
TIMEOUT = 180.0     # seconds waiting for an image; cameras that never deliver
                    # (e.g. an event camera in a static scene) are reported and skipped

# --- What to measure ------------------------------------------------------------
# Blueprints to measure, each with default attributes (plus a no-camera baseline, always
# run). Comment out a line to skip it, e.g. rt_lens, which is very slow at 4K. Ids the
# server does not offer are skipped with a warning.
CAMERAS = [
    "sensor.camera.rgb",
    "sensor.camera.rgb_fisheye",
    "sensor.camera.depth",
    "sensor.camera.depth_fisheye",
    "sensor.camera.normals",
    "sensor.camera.optical_flow",
    "sensor.camera.semantic_segmentation",
    "sensor.camera.semantic_segmentation_fisheye",
    "sensor.camera.instance_segmentation",
    "sensor.camera.instance_segmentation_fisheye",
    "sensor.camera.rt_lens",
    "sensor.camera.rt_lens_distance",
    "sensor.camera.rt_lens_instance",
    # Event camera: sends nothing while the scene is static, so it would wait
    # TIMEOUT seconds and be skipped. Uncomment only if you add movement.
    # "sensor.camera.dvs",
]

# --- Output ---------------------------------------------------------------------
WRITE_CSV = True        # False: only print the table, write no file
WRITE_LAST_IMAGE = True # False: last capture from every sensor will not be written
