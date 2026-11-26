# benchmark_cameras

Cost per tick of each CARLA 1.0 camera, one at a time, in synchronous mode.

## What it measures

    simulation tick + render + (GPU to CPU readback) + image transfer to the client

Saving to disk is NOT included.

## How to run

With the CARLA server running and the python `carla` package installed, from the repo root:

```bash
python catalog/benchmark/benchmark_cameras.py results/my-gpu
```

If the server runs on another machine (or the client runs in WSL), set its IP with
`CARLA_HOST=<ip>`. All other settings are in
[`benchmark_cameras_config.py`](benchmark_cameras_config.py). The output folder gets
`results.csv` and the last image of every camera that can be saved.

## Results

1920×1080, fov 90, default attributes, 10 warm-up and 40 timed ticks, `ROTATE_DEG = 0.5`.
RTX 4090 Laptop (16 GB), i9-13900HX, 64 GB RAM, driver 621.24. Server on Windows 11,
client in WSL2 on the same machine. Single run.

| Camera (`sensor.camera.*`) | Median (ms) | Mean (ms) | MB/frame | vs `rgb` |
|---|---:|---:|---:|---:|
| no camera | 1.5 | 1.5 | 0 | 0.04× |
| `rgb` | 34.6 | 35.3 | 8.3 | 1.00× |
| `rgb_fisheye` | 455.8 | 458.9 | 8.3 | 13.17× |
| `depth` | 40.9 | 43.0 | 8.3 | 1.18× |
| `depth_fisheye` | 76.3 | 79.4 | 8.3 | 2.21× |
| `normals` | 19.2 | 19.3 | 8.3 | 0.55× |
| `optical_flow` | 34.8 | 34.9 | 16.6 | 1.01× |
| `semantic_segmentation` | 22.2 | 22.2 | 8.3 | 0.64× |
| `semantic_segmentation_fisheye` | 74.5 | 74.4 | 8.3 | 2.15× |
| `instance_segmentation` | 22.1 | 22.2 | 8.3 | 0.64× |
| `instance_segmentation_fisheye` | 74.6 | 74.6 | 8.3 | 2.16× |
| `rt_lens` | 282.0 | 282.2 | 8.3 | 8.15× |
| `rt_lens_distance` | 22.7 | 23.5 | 8.3 | 0.66× |
| `rt_lens_instance` | 22.3 | 22.3 | 8.3 | 0.64× |

The event camera (`dvs`) is not measured. Values depend on the hardware and vary between
runs.

## Comparison

![Last image of each camera](collage.png)

Depth is decoded to a logarithmic scale and segmentation uses false colours (not the
CityScapes palette), for display only. `optical_flow` and `rt_lens_distance` are missing:
they are not saved as images.
