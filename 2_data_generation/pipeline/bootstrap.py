"""Imported first by inputs.py: one BLAS/OpenMP thread per process, and gridfm-datakit from
GRIDFM_DATAKIT_ROOT if that variable is set."""
from pathlib import Path
import os
import sys

HERE=Path(__file__).resolve().parent
for name in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:os.environ.setdefault(name,'1')
if os.environ.get('GRIDFM_DATAKIT_ROOT'):sys.path.insert(0,str(Path(os.environ['GRIDFM_DATAKIT_ROOT']).expanduser().resolve()))
for parent in HERE.parents:
    for candidate in [parent/'runtime',parent/'energinet_case118_smoke/solver_runtime']:
        if candidate.is_dir() and ((candidate/'pyarrow').exists() or (candidate/'pypower').exists()):
            sys.path.insert(0,str(candidate))

