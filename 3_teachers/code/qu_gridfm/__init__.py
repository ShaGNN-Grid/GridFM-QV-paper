"""GridFM plugin for the Q(U) experiment: P1 (Q(U) bus type) and B2 (stock GridFM, Qg hidden).

Load it with `--plugins qu_gridfm` on the gridfm_graphkit command line; importing it registers the
task names PowerFlowQU (P1) and PowerFlowB2 (B2) with their transforms, physics decoders and tasks.
graphkit itself is not modified.
"""
from qu_gridfm import decoders, tasks, transforms  # noqa: F401  (registers on import)
