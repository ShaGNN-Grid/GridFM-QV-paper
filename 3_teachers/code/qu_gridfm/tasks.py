"""Lightning tasks for GridFM_PF and GridFM_QU: graphkit's PowerFlowTask, registered under the new
task names (the task name also selects the transforms and the physics decoder). Predictions
additionally carry the Q(U) flag so eval/evaluate.py can score both models on the same buses.

Optional output knowledge distillation (GridFM Transfer Tools recipe, `kd.output`): when
`task.teacher_checkpoint` is set, a frozen teacher is run on the same batch and a masked MSE between
the student's and the teacher's bus/gen outputs is added to the loss. Without that field the tasks
behave exactly as before, so the teacher runs are unaffected.
"""
import yaml
import torch
import torch.nn.functional as F

from gridfm_graphkit.io.registries import TASK_REGISTRY
from gridfm_graphkit.io.param_handler import NestedNamespace, load_model
from gridfm_graphkit.tasks.pf_task import PowerFlowTask
from gridfm_graphkit.datasets.globals import VM_OUT, VA_OUT, VM_H, VA_H, PG_H


class _QUPredictions:
    def predict_step(self, batch, batch_idx, dataloader_idx=0):
        out = super().predict_step(batch, batch_idx, dataloader_idx)
        out["QU"] = batch.mask_dict["QU"].cpu().numpy().astype(int)
        return out


def _load_teacher(config_path, checkpoint):
    """Build the teacher from its own run config and load its trained weights, frozen."""
    args = NestedNamespace(**yaml.safe_load(open(config_path)))
    teacher = load_model(args)
    state = torch.load(checkpoint, map_location="cpu", weights_only=False)
    state = state.get("state_dict", state) if isinstance(state, dict) else state
    if any(k.startswith("model.") for k in state):  # LightningModule state dict
        state = {k[len("model."):]: v for k, v in state.items() if k.startswith("model.")}
    teacher.load_state_dict(state)
    teacher.eval()
    for p in teacher.parameters():
        p.requires_grad_(False)
    return teacher


class _OutputDistillation:
    """Adds `kd_output` * masked MSE(student, frozen teacher) to the loss, when configured.

    Optional trajectory KD (`task.kd_traj` > 0): the physics decoder runs once per correction step, so
    its per-step outputs are recorded for student and teacher, and student step k (of Ls) is matched
    to teacher step round(k * Lt / Ls) with a masked MSE on (Vm, Va), averaged over the student's steps.
    This passes on the teacher's path (good first estimate, then refinement), not only its final answer.

    The teacher is kept in a list so it is not a registered child module: the optimizer only takes
    `self.model.parameters()`, and the teacher stays out of the saved checkpoint.
    """

    def __init__(self, args, *a, **kw):
        super().__init__(args, *a, **kw)
        checkpoint = getattr(args.task, "teacher_checkpoint", None)
        self._teacher, self._kd_w = None, float(getattr(args.task, "kd_output", 0.75))
        self._kd_traj = float(getattr(args.task, "kd_traj", 0.0))
        self._steps = {"student": [], "teacher": []}
        if checkpoint:
            self._teacher = [_load_teacher(args.task.teacher_config, checkpoint)]
            if self._kd_traj:
                rec = self._steps
                self.model.physics_decoder.register_forward_hook(lambda m, i, o: rec["student"].append(o))
                self._teacher[0].physics_decoder.register_forward_hook(lambda m, i, o: rec["teacher"].append(o))

    def shared_step(self, batch):
        self._steps["student"].clear()
        output, loss_dict = super().shared_step(batch)
        if self._teacher is None:
            return output, loss_dict
        teacher = self._teacher[0]
        device = batch.x_dict["bus"].device
        if next(teacher.parameters()).device != device:
            teacher.to(device)
        self._steps["teacher"].clear()
        with torch.no_grad():
            target = teacher(batch.x_dict, batch.edge_index_dict, batch.edge_attr_dict, batch.mask_dict)
        terms = []
        bus_mask = batch.mask_dict["bus"][:, [VM_H, VA_H]]
        cols = [VM_OUT, VA_OUT]
        if bus_mask.any():
            terms.append(F.mse_loss(output["bus"][:, cols][bus_mask], target["bus"][:, cols][bus_mask].detach()))
        # the gen input mask is [N, input_gen_dim]; the gen output is [N, 1] = Pg (PG_OUT_GEN)
        gen_mask = batch.mask_dict["gen"][:, [PG_H]]
        if gen_mask.any():
            terms.append(F.mse_loss(output["gen"][gen_mask], target["gen"][gen_mask].detach()))
        kd = torch.stack(terms).mean()
        loss_dict["loss"] = loss_dict["loss"] + self._kd_w * kd
        loss_dict["KD output loss"] = kd.detach()
        if self._kd_traj and bus_mask.any():
            s, t = self._steps["student"], self._steps["teacher"]
            ls, lt = len(s), len(t)
            traj = torch.stack([F.mse_loss(s[k][:, cols][bus_mask], t[round((k + 1) * lt / ls) - 1][:, cols][bus_mask].detach())
                                for k in range(ls)]).mean()
            loss_dict["loss"] = loss_dict["loss"] + self._kd_traj * traj
            loss_dict["KD trajectory loss"] = traj.detach()
        return output, loss_dict


class _StudentInit:
    """Optional training fixes for compact Q(U) students (all off by default):
      task.flat_start: true  -> the Vm output row of the decoder MLP starts with zero weights and bias 1.0,
                                so at initialisation every step outputs Vm = 1.0 pu (power-flow 'flat
                                start') and training learns deviations from it, instead of from ~0
      task.qv_leak: 0.05     -> the Q(V) curve's flat ends get a small slope in training mode only
    """

    def __init__(self, args, *a, **kw):
        super().__init__(args, *a, **kw)
        if getattr(args.task, "flat_start", False):
            with torch.no_grad():
                self.model.mlp_bus[-1].weight[VM_OUT].zero_()
                self.model.mlp_bus[-1].bias[VM_OUT] = 1.0
        leak = float(getattr(args.task, "qv_leak", 0.0))
        if leak:
            self.model.physics_decoder.leak = leak


class _CosineSchedule:
    """Optional `optimizer.scheduler: cosine`: linear warm-up over `warmup_epochs`, then cosine decay
    from `learning_rate` to `min_lr` over the remaining training, stepped every batch. It replaces
    graphkit's ReduceLROnPlateau, whose LR can collapse early (teacher stability test). Without the
    field the stock scheduler is used, so the existing runs are unaffected.
    """

    def configure_optimizers(self):
        opt = self.args.optimizer
        if getattr(opt, "scheduler", None) != "cosine":
            return super().configure_optimizers()
        import math
        self.optimizer = torch.optim.AdamW(self.model.parameters(), lr=opt.learning_rate,
                                           betas=(opt.beta1, opt.beta2))
        total = int(self.trainer.estimated_stepping_batches)
        warm = int(total * float(getattr(opt, "warmup_epochs", 5)) / self.trainer.max_epochs)
        floor = float(getattr(opt, "min_lr", 1e-6)) / opt.learning_rate

        def factor(step):
            if step < warm:
                return (step + 1) / warm
            t = min(1.0, (step - warm) / max(1, total - warm))
            return floor + (1 - floor) * 0.5 * (1 + math.cos(math.pi * t))

        self.scheduler = torch.optim.lr_scheduler.LambdaLR(self.optimizer, factor)
        return {"optimizer": self.optimizer, "lr_scheduler": {"scheduler": self.scheduler, "interval": "step"}}

    def on_train_epoch_end(self):
        super_end = getattr(super(), "on_train_epoch_end", None)
        if super_end:
            super_end()
        if getattr(self.args.optimizer, "scheduler", None) == "cosine":
            self.log("Learning rate", self.optimizer.param_groups[0]["lr"])


@TASK_REGISTRY.register("PowerFlowB2")
class PowerFlowB2Task(_QUPredictions, _OutputDistillation, _StudentInit, _CosineSchedule, PowerFlowTask):
    """GridFM_PF: stock GridFM power flow, Qg hidden at Q(U) buses."""


@TASK_REGISTRY.register("PowerFlowQU")
class PowerFlowQUTask(_QUPredictions, _OutputDistillation, _StudentInit, _CosineSchedule, PowerFlowTask):
    """GridFM_QU: power flow with the Q(U) bus type and decoder."""
