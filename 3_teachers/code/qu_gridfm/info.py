"""Q(U) side information (written by 2_data_generation/make_dataset.py) and the Q(U) curve.

qu_info.pt holds, per scenario (parquet `scenario` id) and bus:
  qu_bus     bool  [n_scenarios, n_bus]     the bus carries a Q(U) park (wind/solar on a Q(V) curve)
  qu_params  float [n_scenarios, n_bus, 6]  v1, v2, v3, v4 (pu), qmin, qmax (Mvar, all parks on the bus)
  park_gen   bool  [n_gen]                  generator rows (parquet `idx` order) that are Q(U) parks
"""
import os
import torch

V1, V2, V3, V4, QMIN, QMAX = range(6)
N_PARAMS = 6

_CACHE = {}


def load_qu_info(path):
    """Load qu_info.pt once per process (each dataloader worker keeps its own copy)."""
    path = os.path.abspath(path)
    if path not in _CACHE:
        if not os.path.exists(path):
            raise FileNotFoundError(
                f"Q(U) side information not found: {path}. Build it with 2_data_generation/make_dataset.py "
                "and point task.qu_info at it (relative paths are taken from the working directory).",
            )
        _CACHE[path] = torch.load(path, weights_only=True)
    return _CACHE[path]


def _clamp01(x, leak):
    c = torch.clamp(x, 0.0, 1.0)
    return c if not leak else c + leak * (x - c)


def qv_curve(vm, params, active, leak=0.0):
    """Q of a Q(U) bus at voltage vm, in the unit of params' qmin/qmax.

    Full injection qmax below v1, falling to 0 at v2, dead band v2..v3, falling to qmin (absorption)
    at v4, full absorption above v4: discover_dk's power_flow.curve and pp_dk.qv_curve. Rows where
    `active` is False give 0 and use unit denominators, so no NaN gradients leak through torch.where.

    `leak` > 0 (training only, `task.qv_leak`) gives the flat ends a small slope (leak x the band slope),
    so a voltage estimate far outside the band still gets a corrective signal. 0 is the exact curve.
    """
    v1, v2, v3, v4, qmin, qmax = params.unbind(-1)
    one = torch.ones_like(vm)
    low = _clamp01((v2 - vm) / torch.where(active, v2 - v1, one), leak)
    high = _clamp01((vm - v3) / torch.where(active, v4 - v3, one), leak)
    return torch.where(active, qmax * low + qmin * high, torch.zeros_like(vm))
