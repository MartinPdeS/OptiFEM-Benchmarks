# S02 · Large fitted sphere

A unit cube contains the offset sphere from S01. The two builds share
the same input, target spacing 1/n m, 11.5 million cell limit and two
workers. Each row summarizes three fresh Linux processes per build
on a shared Xeon Platinum 8573C Cloud instance. Timings can vary with
load. These are medians, with decimal bytes per tetrahedron.

| n | Tetrahedra | Original s | Compact s | Speedup | Original B | Compact B | Sphere volume error |
|---|---:|---:|---:|---:|---:|---:|---:|
|56|1,073,760|2.363|0.996|2.37×|401.8|251.4|0.2044%|
|95|5,200,372|11.499|3.916|2.94×|373.2|229.8|0.0714%|
|119|10,202,351|17.719|7.141|2.48×|373.5|222.3|0.0450%|

The 10.2M case took 5.77–7.99 s after the change. Median peak RSS
fell from 3.81 to 2.27 GB. All three draws cleared 15 seconds and
250 bytes per tet. At 1.07M, the range was 0.63–1.32 s and all three
memory measurements exceeded 250 bytes per cell. Subsecond operation
is therefore not reliable at that size.

The timer covers Sample.mesh through construction of the returned space.
RSS is the process high water mark through generation, including Python
and imports. The separate audit and any solve are excluded. The audit
checks signed volume and mean ratio in chunks. No nonpositive tetrahedra
were found. At each size, all six SHA-256 digests of the ordered point,
cell and material buffers agree. This checks reproducibility on this
workload. It does not certify CAD imports or rule out every intersection.

## Reproduction

Build the engine at 076fe07 (old) and fd074e1 (new) with the same compiler
and options in separate environments. The measured candidate used the
updated mesh and sample translation units with the existing compatible
objects. Set OPENBLAS_NUM_THREADS and OMP_NUM_THREADS to 1. Run each
command three times from this repository for each build. Use a host with
room for at least 4 GB of generation memory plus audit and system overhead.

~~~sh
python -m tools.scale_large 56
python -m tools.scale_large 95
python -m tools.scale_large 119
~~~

Each JSON file is one draw named by build, n and repetition.
