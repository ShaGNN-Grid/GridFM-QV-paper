"""Physics decoders: map the network's (Vm, Va) to the bus output [Vm, Va, Pg, Qg].

GNS_heterogeneous calls the decoder after every layer; the decoder's Pg/Qg enter the nodal power
balance residual that feeds back into the network and into the physics loss.
"""
import torch
from torch import nn
from gridfm_graphkit.io.registries import PHYSICS_DECODER_REGISTRY
from gridfm_graphkit.models.utils import PhysicsDecoderPF, compute_shunt_power
from gridfm_graphkit.datasets.globals import PD_H, QD_H, VM_OUT, VA_OUT
from qu_gridfm.info import qv_curve


@PHYSICS_DECODER_REGISTRY.register("PowerFlowB2")
class PhysicsDecoderB2(PhysicsDecoderPF):
    """B2 = stock GridFM: the PF decoder unchanged. PQ buses, Q(U) park buses included, get
    Pg = Qg = 0; PV and REF get Qg from nodal balance, REF also Pg."""


@PHYSICS_DECODER_REGISTRY.register("PowerFlowQU")
class PhysicsDecoderQU(nn.Module):
    """P1: the stock PF decoder plus the Q(U) bus type.

    Q(U) buses: Pg = the park's known P (aggregated generator input), Qg = Q(V) curve at the predicted
    Vm, so Q and V are tied inside every layer instead of Qg being a free or missing quantity.
    PV, REF and PQ buses are decoded exactly as in the stock PF decoder.
    """

    leak = 0.0  # set from task.qv_leak by the task; used in training mode only

    def forward(self, P_in, Q_in, bus_data_pred, bus_data_orig, agg_bus, mask_dict):
        mask_pv, mask_ref, mask_qu = mask_dict["PV"], mask_dict["REF"], mask_dict["QU"]
        p_shunt, q_shunt = compute_shunt_power(bus_data_pred, bus_data_orig)
        Pd = bus_data_orig[:, PD_H]
        Qd = bus_data_orig[:, QD_H]
        Vm = bus_data_pred[:, VM_OUT]
        Va = bus_data_pred[:, VA_OUT]

        zeros = torch.zeros_like(Q_in)
        Qg = torch.where(mask_pv | mask_ref, Q_in + Qd - q_shunt, zeros)
        leak = self.leak if self.training else 0.0
        Qg = torch.where(mask_qu, qv_curve(Vm, mask_dict["QU_params"].to(Vm.dtype), mask_qu, leak), Qg)

        Pg_ref = torch.where(mask_ref, P_in + Pd - p_shunt, zeros)
        Pg = torch.where(mask_pv | mask_qu, agg_bus, Pg_ref)

        return torch.stack([Vm, Va, Pg, Qg], dim=1)
