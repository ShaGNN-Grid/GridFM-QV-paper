"""Reads the source files: IEEE-118 case, zonal map, site_roles.csv and the Energinet settlement data
(used by inputs.py)."""
from pathlib import Path
import hashlib
import re
import numpy as np
import pandas as pd

ZONES=('DK1','DK2')
COLUMNS={'central':['CentralPowerMWh'],'local':['LocalPowerMWh'],'commercial':['CommercialPowerMWh'],
         'self_consumption':['LocalPowerSelfConMWh'],'offshore_wind':['OffshoreWindLt100MW_MWh','OffshoreWindGe100MW_MWh'],
         'onshore_wind':['OnshoreWindLt50kW_MWh','OnshoreWindGe50kW_MWh'],
         'solar':['SolarPowerLt10kW_MWh','SolarPowerGe10Lt40kW_MWh','SolarPowerGe40kW_MWh','SolarPowerSelfConMWh'],
         'hydro':['HydroPowerMWh'],'unknown':['UnknownProdMWh']}
EXCH={'DK1':['ExchangeNO_MWh','ExchangeSE_MWh','ExchangeGE_MWh','ExchangeNL_MWh','ExchangeGB_MWh'],
      'DK2':['ExchangeSE_MWh','ExchangeGE_MWh']}

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def matrix(path,name):
    match=re.search(r'mpc\.'+name+r'\s*=\s*\[(.*?)\];',Path(path).read_text(),re.S)
    if not match:raise ValueError('Missing MATPOWER matrix '+name)
    return np.array([[float(x) for x in re.sub(r'%.*','',line).replace(';','').split()]
                     for line in match.group(1).splitlines() if re.sub(r'%.*','',line).strip()])

def environment(config):
    base=Path(config['_config_dir']);paths={k:(base/v).resolve() for k,v in config['sources'].items()}
    bus=matrix(paths['case'],'bus');gen=matrix(paths['case'],'gen');branch=matrix(paths['case'],'branch');cost=matrix(paths['case'],'gencost')
    bus[:,0]-=1;gen[:,0]-=1;branch[:,:2]-=1
    branch[[65,66,95,108,29,122],5]*=1.5
    mapping=pd.read_csv(paths['mapping']);zones=mapping.zone.to_numpy()
    if not np.array_equal(mapping.bus.to_numpy(),np.arange(len(bus))):raise ValueError('Zonal map must be contiguous and ordered')
    # site_roles.csv (made by base_data/generators/make_site_roles.ipynb): one row per case118 generator and per HVDC station
    roles=pd.read_csv(paths['site_roles'],dtype={'gen':'Int64','link_mw':'Int64'})
    station=roles.technology.eq('hvdc')
    assigned=roles[~station].astype({'gen':int}).sort_values('gen').reset_index(drop=True)
    if len(assigned)!=len(gen) or not np.array_equal(assigned.gen,np.arange(len(gen))) or not np.array_equal(assigned.bus,gen[:,0]):raise ValueError('site_roles must preserve case118 generator rows and buses')
    if not set(assigned.technology)<=set(['wind','solar','synchronous','condenser']):raise ValueError('Unsupported generator bucket')
    # case118 generator cost is kept only for central units and condensers
    cost[assigned.original_role.isin(['Offshore wind','Onshore wind','Solar PV','Decentralized thermal']).to_numpy(),4:]=0.
    assigned['ieee_bus']=assigned.bus+1;assigned['zone']=zones[assigned.bus]
    assigned=assigned[['gen','bus','technology','ieee_bus','zone','original_role']]
    hvdc=roles[station].rename(columns={'original_role':'station'})[['bus','station','link_mw']].astype({'link_mw':float}).reset_index(drop=True)
    raw=pd.read_csv(paths['settlement']);raw.HourUTC=pd.to_datetime(raw.HourUTC,utc=True)
    if raw.duplicated(['HourUTC','PriceArea']).any():raise ValueError('Duplicate settlement hour/zone')
    for name,cols in COLUMNS.items():raw[name]=raw[cols].sum(axis=1,min_count=len(cols))
    raw['known_production']=raw[list(COLUMNS)].sum(axis=1,min_count=len(COLUMNS))
    raw['measured_external_net']=np.nan
    for z in ZONES:
        take=raw.PriceArea.eq(z);raw.loc[take,'measured_external_net']=raw.loc[take,EXCH[z]].sum(axis=1,min_count=len(EXCH[z]))
    raw['complete']=raw[['GrossConsumptionMWh','known_production','measured_external_net','ExchangeGreatBelt_MWh']].notna().all(axis=1)
    valid=raw.groupby('HourUTC').agg(complete=('complete','all'),zones=('PriceArea','nunique'))
    complete=raw[raw.HourUTC.isin(valid[valid.complete&valid.zones.eq(2)].index)].copy()
    wp=np.zeros(len(bus));wq=np.zeros(len(bus));qratio=np.zeros(2)
    for j,z in enumerate(ZONES):
        take=zones==z;wp[take]=bus[take,2]/bus[take,2].sum();wq[take]=bus[take,3]/bus[take,3].sum();qratio[j]=bus[take,3].sum()/bus[take,2].sum()
    return dict(paths=paths,bus=bus,gen=gen,branch=branch,cost=cost,hvdc=hvdc,mapping=mapping,zones=zones,raw=raw,complete=complete,
                registry=assigned,wp=wp,wq=wq,qratio=qratio,ieee_scale=float(bus[:,2].sum()/complete.groupby('HourUTC').GrossConsumptionMWh.sum().max()))
