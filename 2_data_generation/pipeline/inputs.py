"""DK-118 network and hourly inputs (imported by pp_dk.py).

load(): the fleet once: generator sizes and Q limits from the Energinet peaks, bus types, HVDC stations.
hour(): one Energinet hour: wind, solar and synchronous production, loads and HVDC exchanges."""
import bootstrap
import copy
import numpy as np
from source_data import environment,COLUMNS,ZONES

TECHS=('wind','solar','synchronous')

def load(config,base):
    points=np.asarray(config['volt_var']['v_points'],dtype=float)
    if points.shape!=(4,) or not np.isfinite(points).all() or not (np.diff(points)>0).all():raise ValueError('Volt/VAR requires four increasing voltage points')
    if config['hvdc'].get('great_belt','measured_ends') not in ['measured_ends','lossless_midpoint']:raise ValueError('Great Belt policy must be measured_ends or lossless_midpoint')
    if not 0<=config['reactive']['renewable_q_fraction']<=1:raise ValueError('Renewable Q/Pn fraction must be between 0 and 1')
    if config['reactive']['inverter_s_over_p']<1:raise ValueError('Inverter S/Pn must be at least 1')
    if any(float(x)<1 for x in config['capacity'].values()):raise ValueError('Peak-capacity headroom must be at least 1 to retain all measured P targets')
    if config['reactive']['synchronous_q_min_fraction']>0 or config['reactive']['synchronous_q_max_fraction']<0:raise ValueError('Synchronous Q bands must contain zero')
    if config['reactive']['load_q_factor']<=0:raise ValueError('Positive reactive-demand factor required')
    cfg=copy.deepcopy(config);cfg['_config_dir']=str(base)
    cfg['sources']={k:v for k,v in cfg['sources'].items() if k in ['case','settlement','mapping','site_roles']}
    env=environment(cfg)
    if not config['branches']['discover_six_uprates']:
        env['branch'][[65,66,95,108,29,122],5]/=1.5
    for name in ['raw','complete']:
        frame=env[name]
        frame['wind']=frame.offshore_wind+frame.onshore_wind
        frame['synchronous']=frame.known_production-frame.wind-frame.solar
    registry=env['registry'].copy()
    registry['technology']=registry.technology.replace({'onshore_wind':'wind','offshore_wind':'wind','thermal':'synchronous'})
    registry['hosting_mva']=[env['branch'][(env['branch'][:,0]==b)|(env['branch'][:,1]==b),5].sum() for b in registry.bus]
    env['registry']=registry
    env['bus'][:,1]=1
    # Control mode is separate from the common synchronous production bucket.
    control_policy=config.get('synchronous_voltage_control','discover_original')
    if control_policy not in ['all','discover_original']:raise ValueError('synchronous_voltage_control must be all or discover_original')
    voltage_buses=registry.loc[registry.technology.isin(['synchronous','condenser']),'bus'].unique() if control_policy=='all' else [65,112,115]
    for b in voltage_buses:
        if ((registry.bus==b)&registry.technology.isin(['synchronous','condenser'])).any():env['bus'][b,1]=2
    env['bus'][68,1]=3
    ports=env['hvdc'].copy();ports['zone']=env['zones'][ports.bus.to_numpy()]
    if any(env['bus'][ports.bus.to_numpy(),1]!=1):raise ValueError('HVDC stations must be PQ buses')
    if set(ports.zone)!=set(ZONES):raise ValueError('Need station ports in both zones')
    env['ports']=ports
    env['scale']=env['ieee_scale'] if config['scale']=='ieee_peak_complete' else float(config['scale'])
    if not np.isfinite(env['scale']) or env['scale']<=0:raise ValueError('Positive common P scale required')
    gen=env['gen'].copy()
    gen[:,9]=0;gen[:,8]=0;gen[:,3:5]=0
    for z in ZONES:
        source=env['complete'][env['complete'].PriceArea.eq(z)]
        for tech in TECHS:
            ids=registry.index[registry.zone.eq(z)&registry.technology.eq(tech)].to_numpy()
            if not len(ids):raise ValueError(f'No {tech} rows in {z}')
            head=config['capacity']['synchronous_peak_headroom' if tech=='synchronous' else 'renewable_peak_headroom']
            total=float(source[tech].max())*env['scale']*head
            weights=registry.loc[ids,'hosting_mva'].to_numpy();weights=weights/weights.sum()
            gen[ids,8]=total*weights
            rq=config['reactive'];gen[ids,3]=gen[ids,8]*(rq['synchronous_q_max_fraction'] if tech=='synchronous' else rq['renewable_q_fraction'])
            gen[ids,4]=gen[ids,8]*(rq['synchronous_q_min_fraction'] if tech=='synchronous' else -rq['renewable_q_fraction'])
    cond=registry.technology.eq('condenser').to_numpy()
    gen[cond,3:5]=env['gen'][cond,3:5]  # condensers keep their case118 reactive limits
    gen[:,7]=1
    env['gen']=gen;env['registry']['p_rated_mw']=gen[:,8]
    env['registry']['q_min_mvar']=gen[:,4];env['registry']['q_max_mvar']=gen[:,3]
    env['registry']['s_rated_mva']=np.where(registry.technology.isin(['wind','solar']),gen[:,8]*config['reactive']['inverter_s_over_p'],
                                          np.hypot(gen[:,8],np.maximum(abs(gen[:,3]),abs(gen[:,4]))))
    env['registry']['control_mode']=np.where(np.isin(env['bus'][registry.bus,1],[2,3]),'voltage','fixed_Q')
    env['registry'].loc[registry.technology.isin(['wind','solar']),'control_mode']='volt_var'
    return env

def hour(env,timestamp,config):
    pair=env['complete'][env['complete'].HourUTC.eq(timestamp)].set_index('PriceArea')
    if set(pair.index)!=set(ZONES):raise ValueError('Complete source hour required')
    if (pair[list(TECHS)].to_numpy() < -1e-8).any():raise ValueError('Negative aggregate generation cannot be silently clipped under exact budgets')
    scale=env['scale'];registry=env['registry'];gen=env['gen'];n=len(env['bus'])
    gross=np.array([pair.loc[z,'GrossConsumptionMWh']*scale for z in ZONES])
    gb=float((pair.loc['DK1','ExchangeGreatBelt_MWh']-pair.loc['DK2','ExchangeGreatBelt_MWh'])*scale/2)
    transfer=np.array([pair.loc[z,'ExchangeGreatBelt_MWh']*scale for z in ZONES]) if config['hvdc'].get('great_belt','measured_ends')=='measured_ends' else np.array([gb,-gb])
    pg=np.zeros(len(gen));foreign=np.zeros(n);foreign_only=np.zeros(n);greatbelt=np.zeros(n);port_rows=[];ledger=[]
    targets=[]
    for j,z in enumerate(ZONES):
        for tech in TECHS:
            ids=registry.index[registry.zone.eq(z)&registry.technology.eq(tech)].to_numpy()
            target=float(pair.loc[z,tech])*scale;targets.append(target)
            pg[ids]=target*gen[ids,8]/gen[ids,8].sum()
        ext=gross[j]-float(pair.loc[z,'known_production'])*scale-transfer[j]
        ports=env['ports'][env['ports'].zone.eq(z)]
        weights=ports.link_mw.to_numpy();weights=weights/weights.sum()
        for (_,port),w in zip(ports.iterrows(),weights):
            foreign[int(port.bus)]+=ext*w
            foreign_only[int(port.bus)]+=ext*w
            port_rows.append({'zone':z,'bus':int(port.bus),'station':port.station,'kind':'foreign_net','p_mw':float(ext*w),'q_mvar':float(ext*w*config['hvdc']['q_over_p'])})
        # Each Great Belt end is an observed fixed PQ term by default. The
        # unequal end powers are data, not a modeled converter loss equation.
        landing=ports.loc[ports.link_mw.idxmax()]
        foreign[int(landing.bus)]+=transfer[j];greatbelt[int(landing.bus)]+=transfer[j]
        port_rows.append({'zone':z,'bus':int(landing.bus),'station':'Great Belt equivalent','kind':'interzonal_HVDC','p_mw':float(transfer[j]),'q_mvar':0.})
        for component in COLUMNS:
            ledger.append({'zone':z,'component':component,'source_mwh':float(pair.loc[z,component]),'scaled_mw':float(pair.loc[z,component])*scale,
                           'bucket':'wind' if 'wind' in component else 'solar' if component=='solar' else 'synchronous'})
    re=registry.technology.isin(['wind','solar']).to_numpy()
    enabled=re.copy()
    if not config['reactive']['night_q_available']:enabled &= pg>1e-8
    qmin=gen[:,4].copy();qmax=gen[:,3].copy();qmin[re&~enabled]=0;qmax[re&~enabled]=0
    srated=registry.s_rated_mva.to_numpy()
    cap=np.sqrt(np.maximum(srated**2-pg**2,0));qmin[re]=np.maximum(qmin[re],-cap[re]);qmax[re]=np.minimum(qmax[re],cap[re])
    qfixed=np.zeros(len(gen));sync=registry.technology.eq('synchronous').to_numpy()
    qfixed[sync]=pg[sync]*config['reactive']['synchronous_pq_q_fraction']
    qfixed=np.clip(qfixed,qmin,qmax)
    return dict(gross=gross,nominal_pg=pg,fixed_p=np.zeros(n),foreign_p=foreign,foreign_only_p=foreign_only,greatbelt_p=greatbelt,foreign_q=foreign_only*config['hvdc']['q_over_p'],
                transfer=transfer,group_targets=np.array(targets),wp=env['wp'].copy(),wq=env['wq'].copy(),
                qratio=env['qratio']*config['reactive']['load_q_factor'],
                q_min=qmin,q_max=qmax,q_fixed=qfixed,re_enabled=enabled,re_mask=re,s_rated=srated,
                ledger=ledger,ports=port_rows,scale=scale)
