"""GridFM_PF_noParkQ: GridFM_PF without the reactive balance check at the Q(U) park buses.

Same data, transforms, inputs and masks as GridFM_PF (park P as negative load, park Qg hidden). Only
the decoder differs: at Q(U) buses Qg is recovered from the nodal balance, as the stock decoder does
at PV and REF buses, so the Q residual there is zero by construction (in the loss and in the
feedback). GridFM_PF instead takes Qg = 0 there, so its Q residual at a park equals the park's true Q.
P stays checked at the parks, since it is known.

Load with `--plugins qu_gridfm_noparkq` (it imports qu_gridfm, which is not modified) and
`task.task_name: PowerFlowB2NoParkQ`.
"""
import torch
from gridfm_graphkit.io.registries import PHYSICS_DECODER_REGISTRY, TASK_REGISTRY, TRANSFORM_REGISTRY
from gridfm_graphkit.models.utils import PhysicsDecoderPF, compute_shunt_power
from gridfm_graphkit.datasets.globals import QD_H

import qu_gridfm  # noqa: F401  (registers PowerFlowB2 / PowerFlowQU unchanged)
from qu_gridfm.tasks import PowerFlowB2Task
from qu_gridfm.transforms import PowerFlowB2Transforms

NAME = "PowerFlowB2NoParkQ"


@TRANSFORM_REGISTRY.register(NAME)
class PowerFlowB2NoParkQTransforms(PowerFlowB2Transforms):
    """The GridFM_PF transforms, unchanged."""


@PHYSICS_DECODER_REGISTRY.register(NAME)
class PhysicsDecoderB2NoParkQ(PhysicsDecoderPF):
    """The stock PF decoder, plus Qg from the nodal balance at Q(U) buses."""

    def forward(self, P_in, Q_in, bus_data_pred, bus_data_orig, agg_bus, mask_dict):
        out = super().forward(P_in, Q_in, bus_data_pred, bus_data_orig, agg_bus, mask_dict)
        _, q_shunt = compute_shunt_power(bus_data_pred, bus_data_orig)
        Qg = torch.where(mask_dict["QU"], Q_in + bus_data_orig[:, QD_H] - q_shunt, out[:, 3])
        return torch.cat([out[:, :3], Qg.unsqueeze(1)], dim=1)


@TASK_REGISTRY.register(NAME)
class PowerFlowB2NoParkQTask(PowerFlowB2Task):
    """The GridFM_PF task (cosine schedule, Q(U) flags in the predictions), unchanged."""
