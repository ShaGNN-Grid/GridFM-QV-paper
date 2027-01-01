"""Writes each solved hour in the gridfm-datakit parquet format (used by pp_dk.generate).

DataKit schema export supporting real generation at PQ buses.

The stock PF postprocessor asserts zero PQ generation. We intentionally do not
call it, disable assertions, or change PQ flags to hide that incompatibility.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from gridfm_datakit.network import Network
from gridfm_datakit.save import save_node_edge_data
from gridfm_datakit.utils.column_names import BUS_COLUMNS,GEN_COLUMNS,BRANCH_COLUMNS,YBUS_COLUMNS,RUNTIME_COLUMNS

def arrays(env,solver,gen,data,solution,hour_id):
    bus=env["bus"].copy();bus[:,1]=solution.get('bus_types',bus[:,1]);br=env["branch"];n=len(bus);g=len(gen);nb=len(br);s=solver.s
    v=solution["v"];types=bus[:,1].astype(int)
    fixed=data.get("fixed_p",np.zeros(n));foreign=data.get("foreign_p",np.zeros(n))
    values={"load_scenario_idx":np.full(n,hour_id),"bus":np.arange(n),"Pd":solution["pd"]-fixed-foreign,"Qd":solution["qd"],
            "Pg":solver.cg@solution["pg"],"Qg":solver.cg@solution["qg"],"Vm":abs(v),"Va":np.rad2deg(np.angle(v)),
            "PQ":types==1,"PV":types==2,"REF":types==3,"vn_kv":bus[:,9],"min_vm_pu":bus[:,12],"max_vm_pu":bus[:,11],"GS":bus[:,4]/s,"BS":bus[:,5]/s}
    values['Qd']=solution['qd']-data.get('foreign_q',0)
    b=pd.DataFrame(values)[BUS_COLUMNS].to_numpy(dtype=float)
    gv={"load_scenario_idx":np.full(g,hour_id),"idx":np.arange(g),"bus":gen[:,0].astype(int),"p_mw":solution["pg"],"q_mvar":solution["qg"],
        "min_p_mw":gen[:,9],"max_p_mw":gen[:,8],"min_q_mvar":gen[:,4],"max_q_mvar":gen[:,3],
        "cp0_eur":solver.costs[:,6],"cp1_eur_per_mw":solver.costs[:,5],"cp2_eur_per_mw2":solver.costs[:,4],"in_service":gen[:,7],"is_slack_gen":types[gen[:,0].astype(int)]==3}
    gg=pd.DataFrame(gv)[GEN_COLUMNS].to_numpy(dtype=float)
    idx=np.arange(nb);f=solver.f;t=solver.t
    yff=solver.yf[idx,f];yft=solver.yf[idx,t];ytf=solver.yt[idx,f];ytt=solver.yt[idx,t]
    bv={"load_scenario_idx":np.full(nb,hour_id),"idx":idx,"from_bus":f,"to_bus":t,**{k:solution[k] for k in ["pf","qf","pt","qt"]},
        "r":br[:,2],"x":br[:,3],"b":br[:,4],"Yff_r":yff.real,"Yff_i":yff.imag,"Yft_r":yft.real,"Yft_i":yft.imag,
        "Ytf_r":ytf.real,"Ytf_i":ytf.imag,"Ytt_r":ytt.real,"Ytt_i":ytt.imag,"tap":np.where(br[:,8]==0,1,br[:,8]),
        "shift":br[:,9],"ang_min":br[:,11],"ang_max":br[:,12],"rate_a":br[:,5],"br_status":br[:,10]}
    bb=pd.DataFrame(bv)[BRANCH_COLUMNS].to_numpy(dtype=float)
    i,j=np.nonzero(solver.y)
    yy=pd.DataFrame({"load_scenario_idx":np.full(len(i),hour_id),"index1":i,"index2":j,"G":solver.y[i,j].real,"B":solver.y[i,j].imag})[YBUS_COLUMNS].to_numpy(dtype=float)
    rt=pd.DataFrame({"load_scenario_idx":[hour_id],"ac":[solution["runtime"]]})[RUNTIME_COLUMNS].to_numpy(dtype=float)
    return b,gg,bb,yy,rt

def write_arm(env,processed,destination):
    destination=Path(destination);destination.mkdir(parents=True,exist_ok=True)
    if not processed:
        (destination/"n_scenarios.txt").write_text("0")
        return
    if (destination/"n_scenarios.txt").exists():raise FileExistsError("Never append a second run to an existing dataset")
    net=Network({"baseMVA":100.,"bus":env["bus"].copy(),"gen":env["gen"].copy(),"branch":env["branch"].copy(),"gencost":env["cost"].copy()})
    save_node_edge_data(net,str(destination/"bus_data.parquet"),str(destination/"branch_data.parquet"),str(destination/"gen_data.parquet"),
                        str(destination/"y_bus_data.parquet"),str(destination/"runtime_data.parquet"),processed,include_dc_res=False)
