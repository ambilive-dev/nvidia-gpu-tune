#!/usr/bin/python3
"""Apply persistent NVIDIA GPU tuning: memory VF offset +1200 MHz (max 15201 MHz / 30.4 Gbps) and 475 W power limit."""
import ctypes, sys, time

MEM_OFFSET = 2400   # NVML MemClkVfOffset units -> +1200 MHz in nvidia-smi terms (15200 MHz / 30.4 Gbps)
POWER_W = 475       # watts

lib = ctypes.CDLL("libnvidia-ml.so.1")
lib.nvmlInit_v2.restype = ctypes.c_int
lib.nvmlShutdown.restype = ctypes.c_int
lib.nvmlDeviceGetHandleByIndex_v2.argtypes = [ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)]
lib.nvmlDeviceGetHandleByIndex_v2.restype = ctypes.c_int
lib.nvmlDeviceSetMemClkVfOffset.argtypes = [ctypes.c_void_p, ctypes.c_int]
lib.nvmlDeviceSetMemClkVfOffset.restype = ctypes.c_int
lib.nvmlDeviceGetMemClkVfOffset.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
lib.nvmlDeviceGetMemClkVfOffset.restype = ctypes.c_int
lib.nvmlDeviceSetPowerManagementLimit.argtypes = [ctypes.c_void_p, ctypes.c_uint]
lib.nvmlDeviceSetPowerManagementLimit.restype = ctypes.c_int

last_err = None
for attempt in range(60):
    rc = lib.nvmlInit_v2()
    if rc != 0:
        last_err = f"nvmlInit_v2 rc={rc}"
        time.sleep(1)
        continue
    dev = ctypes.c_void_p()
    rc = lib.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(dev))
    if rc != 0:
        last_err = f"handle rc={rc}"
        lib.nvmlShutdown()
        time.sleep(1)
        continue
    rc1 = lib.nvmlDeviceSetMemClkVfOffset(dev, MEM_OFFSET)
    rc2 = lib.nvmlDeviceSetPowerManagementLimit(dev, POWER_W * 1000)
    cur = ctypes.c_int(0)
    rc3 = lib.nvmlDeviceGetMemClkVfOffset(dev, ctypes.byref(cur))
    lib.nvmlShutdown()
    if rc1 == 0 and rc2 == 0 and rc3 == 0 and cur.value == MEM_OFFSET:
        print(f"nvidia-gpu-tune: mem offset {cur.value} (max 15201 MHz / 30.4 Gbps), power {POWER_W} W OK", flush=True)
        sys.exit(0)
    last_err = f"set mem rc={rc1}, power rc={rc2}, get rc={rc3} val={cur.value}"
    time.sleep(1)

print(f"nvidia-gpu-tune: failed: {last_err}", file=sys.stderr, flush=True)
sys.exit(1)
