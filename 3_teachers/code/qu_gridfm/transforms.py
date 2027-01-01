"""Per-sample transforms for B2 (stock GridFM, Qg hidden at Q(U) buses) and P1 (Q(U) bus type).

Both pipelines run on the same raw data and differ only where marked "B2" / "P1":

  PrepareQU          attach Q(U) info; known PQ injections as net load; B2/P1 bus typing; input columns
  RemoveInactiveBranches, RemoveInactiveGenerators       (stock)
  AddPFQUMask        the stock PF mask, plus: Q(U) buses predict Vm and Va and never see Qg
  ApplyMasking       (stock)
"""
import torch
from torch_geometric.transforms import BaseTransform, Compose
from gridfm_graphkit.io.registries import TRANSFORM_REGISTRY
from gridfm_graphkit.datasets.transforms import (
    ApplyMasking,
    RemoveInactiveBranches,
    RemoveInactiveGenerators,
)
from gridfm_graphkit.datasets.masking import AddPFHeteroMask
from gridfm_graphkit.datasets.globals import PD_H, QD_H, QG_H, VM_H, VA_H, PQ_H, PG_H, G_ON
from qu_gridfm.info import QMIN, QMAX, load_qu_info

INPUT_FEATURES = {"type": 1, "curve": 6}  # optional extra bus input columns and their widths
STOCK_BUS_DIM = 15


def expected_bus_dim(features):
    return STOCK_BUS_DIM + sum(INPUT_FEATURES[f] for f in features)


class PrepareQU(BaseTransform):
    """Runs on the normalized sample (the dataset normalizes before transforms), before masking.

    Shared by B2 and P1:
      Generators at PQ buses that are not Q(U) buses are synchronous units the power flow left at a
      Q limit; their P (generator input) and Q (bus Qg input) are known. They become net load
      (Pd -= P, Qd -= Qg, Qg := 0), as stock GridFM represents any fixed PQ injection (HVDC already
      is), so the stock PF decoder (Pg = Qg = 0 at PQ buses) is consistent with the data.
      Generator nodes are kept, so both models see the same graph.
    B2: a Q(U) bus stays an ordinary PQ bus. Its park's known P becomes net load; its Q is not
      represented (and its Qg input is hidden by the mask).
    P1: a Q(U) bus gets its own type (PQ flag 0, Q(U) indicator column). Park generators keep their
      known P, which the Q(U) decoder returns as Pg; Qg follows the park's Q(V) curve.
    """

    def __init__(self, args, mode):
        super().__init__()
        if mode not in ("B2", "P1"):
            raise ValueError(f"mode must be B2 or P1, got {mode}")
        self.mode = mode
        self.info_path = args.task.qu_info
        self.features = list(getattr(args.task, "qu_input_features", None) or [])
        unknown = set(self.features) - set(INPUT_FEATURES)
        if unknown:
            raise ValueError(f"Unknown task.qu_input_features {sorted(unknown)}; choose from {sorted(INPUT_FEATURES)}")
        self.bus_dim = expected_bus_dim(self.features)
        if args.model.input_bus_dim != self.bus_dim:
            raise ValueError(
                f"model.input_bus_dim is {args.model.input_bus_dim} but qu_input_features {self.features} "
                f"give {self.bus_dim} bus input columns",
            )

    def forward(self, data):
        info = load_qu_info(self.info_path)
        sid = int(data["scenario_id"].view(-1)[0])
        qu = info["qu_bus"][sid].clone()
        params = info["qu_params"][sid].clone()
        params[:, [QMIN, QMAX]] /= float(data.baseMVA)  # same power unit as the normalized Qg

        bus_x, gen_x = data["bus"].x, data["gen"].x
        e = data["gen", "connected_to", "bus"].edge_index
        gen_bus = torch.empty(gen_x.size(0), dtype=torch.long)
        gen_bus[e[0]] = e[1]
        active = gen_x[:, G_ON] == 1
        pq = bus_x[:, PQ_H] == 1

        # shared: known injections at non-Q(U) PQ buses -> net load
        fixed = active & pq[gen_bus] & ~qu[gen_bus]
        fixed_bus = torch.zeros_like(pq)
        fixed_bus[gen_bus[fixed]] = True
        bus_x[:, PD_H].index_add_(0, gen_bus[fixed], -gen_x[fixed, PG_H])
        bus_x[fixed_bus, QD_H] -= bus_x[fixed_bus, QG_H]
        bus_x[fixed_bus, QG_H] = 0.0

        park = active & qu[gen_bus]
        if self.mode == "B2":
            bus_x[:, PD_H].index_add_(0, gen_bus[park], -gen_x[park, PG_H])
        else:
            bus_x[qu, PQ_H] = 0.0

        columns = [bus_x]
        if "type" in self.features:
            columns.append(qu.to(bus_x.dtype).unsqueeze(1))
        if "curve" in self.features:
            columns.append(params.to(bus_x.dtype))
        data["bus"].x = torch.cat(columns, dim=1)
        data["bus"].qu = qu
        data["bus"].qu_params = params
        return data


class AddPFQUMask(BaseTransform):
    """The stock PF mask, then at Q(U) buses: Vm and Va are predicted and the Qg input is hidden.

    B2: Q(U) buses are PQ, so the stock mask already predicts Vm/Va there; hiding Qg is the only change
    (in this data the Qg input at a park bus is the true Q(V) result, i.e. part of the answer).
    P1: Q(U) buses are none of PQ/PV/REF for the stock mask; Vm, Va and Qg are set here.
    mask_dict also carries the Q(U) flags and curves for the P1 physics decoder.
    """

    def __init__(self):
        super().__init__()
        self.stock = AddPFHeteroMask()

    def forward(self, data):
        data = self.stock(data)
        qu = data["bus"].qu
        mask_bus = data.mask_dict["bus"]
        mask_bus[qu, VM_H] = True
        mask_bus[qu, VA_H] = True
        mask_bus[qu, QG_H] = True
        data.mask_dict["QU"] = qu
        data.mask_dict["QU_params"] = data["bus"].qu_params
        return data


def _pipeline(args, mode):
    return [
        PrepareQU(args, mode),
        RemoveInactiveBranches(),
        RemoveInactiveGenerators(),
        AddPFQUMask(),
        ApplyMasking(args=args),
    ]


@TRANSFORM_REGISTRY.register("PowerFlowB2")
class PowerFlowB2Transforms(Compose):
    """B2: stock GridFM power flow; Q(U) park buses are ordinary PQ buses with Qg hidden."""

    def __init__(self, args):
        super().__init__(_pipeline(args, "B2"))


@TRANSFORM_REGISTRY.register("PowerFlowQU")
class PowerFlowQUTransforms(Compose):
    """P1: power flow with the Q(U) bus type."""

    def __init__(self, args):
        super().__init__(_pipeline(args, "P1"))
