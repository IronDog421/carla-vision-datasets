"""Cost per tick of each camera blueprint listed in the config.

Settings live in benchmark_cameras_config.py.

Usage: python benchmark_cameras.py [out_dir]     (server: CARLA_HOST / CARLA_PORT env)
"""
import csv
import os
import queue
import statistics
import sys
import time

import carla

from benchmark_cameras_config import (CAMERAS, CAMS, DELTA, HEIGHT, HOST, PORT, ROTATE_DEG, SETTLE, TICKS,
                                      TIMEOUT, WARMUP, WIDTH, WRITE_CSV, WRITE_LAST_IMAGE)

OUT_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.getcwd(), "benchmark")
REMOTE_CLIENT = HOST not in ("127.0.0.1", "localhost", "::1")

client = carla.Client(HOST, PORT)
client.set_timeout(120.0)
world = client.get_world()
original = world.get_settings()
bp_lib = world.get_blueprint_library()

# (name, blueprint id, attributes); blueprint None = no camera at all
CONFIGS = [("baseline_no_camera", None, {})]
available = {bp.id for bp in bp_lib.filter("sensor.camera.*")}
for bp_id in CAMERAS:
    if bp_id in available:
        CONFIGS.append((bp_id.replace("sensor.camera.", ""), bp_id, {}))
    else:
        print(f"WARNING: {bp_id} is not offered by this server, skipped")

settings = world.get_settings()
settings.synchronous_mode = True
settings.fixed_delta_seconds = DELTA
world.apply_settings(settings)


def payload_mb(img):
    try:
        return len(img.raw_data) / 1e6
    except (AttributeError, RuntimeError):
        return 0.0  # e.g. event cameras deliver event arrays, not a pixel buffer


vehicle = None
mount = carla.Transform(carla.Location(x=1.5, z=2.4))


def instantiate_camera(bp_id, attrs):
    """Spawn one camera of blueprint `bp_id` on the ego with `attrs`; returns (camera, queue)."""
    bp = bp_lib.find(bp_id)
    for key, val in (("image_size_x", WIDTH), ("image_size_y", HEIGHT), ("fov", 90)):
        if bp.has_attribute(key):
            bp.set_attribute(key, str(val))
    for k, v in attrs.items():
        bp.set_attribute(k, str(v))
    cam = world.spawn_actor(bp, mount, attach_to=vehicle)
    q = queue.Queue()
    cam.listen(q.put)
    return cam, q


def rotate_cameras(cams, yaw):
    """Turn the cameras `yaw` degrees from the ego heading. set_transform takes world coordinates."""
    base = vehicle.get_transform()
    location = base.transform(carla.Location(mount.location.x, mount.location.y, mount.location.z))
    rotation = carla.Rotation(base.rotation.pitch, base.rotation.yaw + yaw, base.rotation.roll)
    for cam in cams:
        cam.set_transform(carla.Transform(location, rotation))


results = []
try:
    car_bp = bp_lib.find("vehicle.tesla.model3")
    car_bp.set_attribute("role_name", "hero")
    for sp in world.get_map().get_spawn_points():
        vehicle = world.try_spawn_actor(car_bp, sp)
        if vehicle is not None:
            break
    if vehicle is None:
        raise RuntimeError("no free spawn point for the ego vehicle")
    print(f"ego vehicle id={vehicle.id}; {WIDTH}x{HEIGHT}, {CAMS} camera(s) per config, "
          f"{WARMUP} warm-up + {TICKS} timed ticks, {len(CONFIGS)} configurations; "
          f"remote client: {REMOTE_CLIENT}")

    for _ in range(SETTLE):  # let the world and the car settle before any camera exists
        world.tick()

    for name, bp_id, attrs in CONFIGS:
        cams, queues = [], []
        try:
            if bp_id is not None:
                for _ in range(CAMS):
                    cam, q = instantiate_camera(bp_id, attrs)
                    cams.append(cam)
                    queues.append(q)

            times = []
            mb = 0.0
            img = None
            i = 0
            while i < WARMUP + TICKS:
                if ROTATE_DEG:  # outside the timing; a new view every tick
                    rotate_cameras(cams, ROTATE_DEG * (i + 1))
                t0 = time.perf_counter()
                frame = world.tick()
                for q in queues:
                    img = q.get(timeout=TIMEOUT)
                    while img.frame < frame:
                        img = q.get(timeout=TIMEOUT)
                    mb += payload_mb(img) if i >= WARMUP else 0.0
                dt = time.perf_counter() - t0
                if i >= WARMUP:
                    times.append(dt)
                i += 1
            mb_per_frame = mb / (len(times) * max(CAMS, 1)) if times and cams else 0.0
            mean = statistics.mean(times)
            med = statistics.median(times)
            results.append((name, mean, med, min(times), max(times), mb_per_frame, len(times)))
            print(f"{name:34s} mean {mean * 1000:8.0f} ms  median {med * 1000:8.0f} ms  "
                  f"min {min(times) * 1000:8.0f}  max {max(times) * 1000:8.0f}  "
                  f"{mb_per_frame:6.1f} MB/frame", flush=True)
            # Outside the timed loop, so writing does not affect the measurements.
            if WRITE_LAST_IMAGE and img is not None and hasattr(img, "save_to_disk"):
                img.save_to_disk(os.path.join(OUT_DIR, f"{name}.png"))
        except (RuntimeError, queue.Empty) as e:
            print(f"WARNING: {name} failed or delivered no data: {e!r}", flush=True)
        finally:
            for c in cams:
                c.stop()
            if cams:
                client.apply_batch([carla.command.DestroyActor(c.id) for c in cams])
                world.tick()  # let the server drop them before the next config

    ref = next((r for r in results if r[0] == "rgb"), None)
    print(f"\n{'config':34s} median ms   MB/frame   vs {ref[0] if ref else '-'}")
    for name, mean, med, lo, hi, mb, n in results:
        rel = f"{med / ref[2]:.2f}x" if ref else "-"
        print(f"{name:34s} {med * 1000:9.0f}   {mb:8.1f}   {rel}")
    if results and WRITE_CSV:
        os.makedirs(OUT_DIR, exist_ok=True)
        path = os.path.join(OUT_DIR, "results.csv")
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["config", "width", "height", "cams", "timed_ticks", "mb_per_frame",
                        "remote_client", "mean_s", "median_s", "min_s", "max_s"])
            for name, mean, med, lo, hi, mb, n in results:
                w.writerow([name, WIDTH, HEIGHT, CAMS, n, f"{mb:.2f}", int(REMOTE_CLIENT),
                            f"{mean:.4f}", f"{med:.4f}", f"{lo:.4f}", f"{hi:.4f}"])
        print(f"results saved to {path}")
finally:
    world.apply_settings(original)
    print(f"world settings restored (synchronous_mode={original.synchronous_mode})")
    if vehicle is not None:
        client.apply_batch([carla.command.DestroyActor(vehicle.id)])
        print(f"destroyed ego vehicle {vehicle.id}")
