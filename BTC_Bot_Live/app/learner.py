#!/usr/bin/env python3
"""Learning layer beside the frozen champion: market state, change detection, calibrated forecasts scored later,
historical analogs, and a challenger bot whose settings change only after passing a repeated test against long history.
Paper only. Uses only data known at each decision.
9.9.3 (audit v3 Q9 / E4 c): frozen/cm_btc.csv ends (2026-05-23) and is never extended; the on-chain features are not forward-filled, so
after that day they are NaN, and the HistGradientBoosting models (trained on rows with no missing on-chain values) routed the NaN by
branches learned on 2012-2026: the 1-day p_up spread jumped fivefold (SD 2.35pp -> 11.6pp) and its Brier skill fell to -14.9%.
research_safety.learner.onchain_cut (default on): every quarter whose forecasts fall after the file's last day is fitted and predicted
WITHOUT the on-chain columns (option c of the audit's refit check: p mean/SD back to 46-51% / 3-4pp), and the cache of those quarters is
rebuilt once. Off: the 9.9.2 models, with the forecast marked degraded ('onchain' in the output). Display only: the forecast goes to
the planner's page and the scorecard, never to an order."""
import json,os,sys,glob,pickle,warnings,types
from types import SimpleNamespace as NS
import numpy as np,pandas as pd
warnings.filterwarnings('ignore')
from sklearn.ensemble import HistGradientBoostingClassifier as C,HistGradientBoostingRegressor as R
from sklearn.isotonic import IsotonicRegression
B=os.environ['BOT_HOME']; D=f'{B}/learn'; REPO=f'{B}'; os.makedirs(D,exist_ok=True)
src=open(f'{B}/frozen/reverse_bot_v2.py',encoding='utf-8').read().replace("if __name__=='__main__': main()","")
for a,b in [('hshare,nd,cash0','hs,nd,cash0'),('hshare>0','hs[t]>0'),('budget=hshare*(1-Et)*W-LV; target=min(cash,hshare*W/N,budget)','budget=hs[t]*(1-Et)*W-LV; target=min(cash,hs[t]*W/N,budget)')]:
    assert a in src; src=src.replace(a,b)
M=types.ModuleType('m'); exec(compile(src,'bot','exec'),M.__dict__)
cfg=json.load(open(f'{B}/frozen_config.json',encoding='utf-8')); HOR=[1,7,30]; DEF={'w':.5,'hs':.5,'thr':.8}
hist=sorted(glob.glob(f'{REPO}/data/historical/*.csv.gz'))[-1]; latest=sorted(glob.glob(f'{REPO}/data/updates/*latest*.csv'))[-1]
a=NS(hist=hist,latest=latest,cut=None); m=M.load(a); d=M.bars(m,'1D'); d.index=d.index-pd.Timedelta(days=1)
cm=pd.read_csv(f'{B}/frozen/cm_btc.csv',parse_dates=['time']).set_index('time'); cm.index=cm.index.tz_localize('UTC')
OC=['mvrv','mvrv_30','active','hash_60','tx_30','ex_flow']                      # the on-chain features of M.features (frozen/reverse_bot_v2.py)
def _rs(k,d):
    try: return ((json.load(open(f'{B}/config.json',encoding='utf-8')).get('research_safety') or {}).get('learner') or {}).get(k,d)
    except Exception: return d
OC_CUT=bool(_rs('onchain_cut',True))
def oc_end(cm):
    """The last day whose on-chain values exist (the feature of day D uses D-1, so features exist through this day + 1)."""
    v=cm['CapMVRVCur'].dropna() if 'CapMVRVCur' in cm else cm.dropna(how='all'); return v.index[-1] if len(v) else None
def quarter_cut(a_,b_,cm_last):
    """True when the quarter [a_, b_) has days after the on-chain features end: fit and predict it without the on-chain columns."""
    return cm_last is not None and b_>cm_last+pd.Timedelta(days=1)
def invalidate(st,cm_last,Q,marker):
    """Once per new marker (the file's last day, cut on): the cached quarters that need the cut are fitted again."""
    if st.get('oc_cut')==marker: return 0
    n=0
    for a_,b_ in zip(Q[:-1],Q[1:]):
        k=str(a_.date())
        if quarter_cut(a_,b_,cm_last) and (k in st['done'] or k in st['models']):
            st['done']=[x for x in st['done'] if x!=k]; st['models'].pop(k,None)
            for h in st['oos']: st['oos'][h]={t:v for t,v in st['oos'][h].items() if not (a_<=t<b_)}
            n+=1
    st['oc_cut']=marker; return n
pre=cm.PriceUSD.dropna(); pre=pre[pre.index<d.index[0]]; px=pd.concat([pre,d.close]); vv=pd.concat([pd.Series(np.nan,index=pre.index),d.volume]); F=M.features(px,vv,cm)
# last daily bar is partial: analysis uses the last COMPLETE day
last_bar=m.index[-1]; complete=d.index[d.index+pd.Timedelta(days=1)<=last_bar]; today=complete[-1]; pxc=px[:today]; Fc=F.loc[:today]
out={'asof_close':str(today.date()),'last_price':float(m.close.iloc[-1]),'data_until':str(last_bar)}
# ---- market state and change detection
c=np.log(pxc); r=c.diff(); z=(r-r.rolling(365,min_periods=120).mean().shift(1))/r.rolling(365,min_periods=120).std().shift(1)
up=dn=0.;alarms=[]
for t,v in z.dropna().items():
    up=max(0,up+v-.5);dn=min(0,dn+v+.5)
    if up>5: alarms.append((t,'up'));up=0
    if dn<-5: alarms.append((t,'down'));dn=0
v20=r.rolling(20).std();vp=float((v20.dropna()<=v20.iloc[-1]).mean());tr=[float(Fc[f'trend_{L}'].iloc[-1]) for L in (10,50,200)]
regime='עלייה' if tr[1]>0 and tr[2]>0 else ('ירידה' if tr[1]<0 and tr[2]<0 else 'מעבר')
la=alarms[-1] if alarms else None
out['market']={'regime':regime,'trend_10':round(tr[0],2),'trend_50':round(tr[1],2),'trend_200':round(tr[2],2),'vol_percentile':round(vp*100,1),'price_vs_200d_pct':round((float(pxc.iloc[-1])/float(pxc.rolling(200).mean().iloc[-1])-1)*100,1),'from_ath_pct':round((float(pxc.iloc[-1])/float(pxc.cummax().iloc[-1])-1)*100,1),'last_change_alarm':None if la is None else {'date':str(la[0].date()),'direction':la[1]},'alarms_last_90d':sum(1 for t,_ in alarms if t>today-pd.Timedelta(days=90))}
# ---- forecasts: walk-forward history, calibration, scoring
cache=f'{D}/oos.pkl'; X=Fc.values; idx=Fc.index; log=np.log(pxc.values)
OCI=[list(Fc.columns).index(c_) for c_ in OC if c_ in Fc.columns]; CM_LAST=oc_end(cm)
def fit(h,lim,drop_oc=False):
    y=np.r_[log[h:]-log[:-h],np.full(h,np.nan)]; ok=np.where(~np.isnan(y[:lim]))[0]; ok=ok[ok>=np.searchsorted(idx.values,np.datetime64('2012-06-01'))]
    use=~np.all(np.isnan(X[ok]),axis=0); kw=dict(max_iter=80,learning_rate=.05,max_depth=3,min_samples_leaf=30,early_stopping=False,random_state=0)
    if drop_oc: use[OCI]=False                                                   # 9.9.3: no on-chain columns after the file ends
    return use,C(**kw).fit(X[ok][:,use],(y[ok]>0).astype(int)),[R(loss='quantile',quantile=q,**kw).fit(X[ok][:,use],y[ok]) for q in (.1,.5,.9)]
Q=pd.date_range(pd.Timestamp('2016-01-01',tz='UTC'),today+pd.Timedelta(days=92),freq='QS'); qkey=Q[Q<=today][-1]
st={'oos':{h:{} for h in HOR},'models':{},'done':[]}
if os.path.exists(cache):
    try: st=pickle.load(open(cache,'rb'))
    except Exception as e_:       # V0.08: a cache from another scikit-learn ('No module named _loss', 13.12) is set aside and rebuilt, not a failure every day
        try: os.replace(cache,cache+'.incompatible')
        except Exception: pass
        print('learner cache not readable, rebuilt:',type(e_).__name__,str(e_)[:120])
if OC_CUT: invalidate(st,CM_LAST,Q,f'cut:{CM_LAST}')
for a_,b_ in zip(Q[:-1],Q[1:]):
    if a_>today: break
    key=str(a_.date())
    if key not in st['done'] or key==str(qkey.date()):
        lim=np.searchsorted(idx.values,a_.to_datetime64())
        seg=(idx>=a_)&(idx<b_)
        for h in HOR:
            if key not in st['models'] or h not in st['models'][key]:
                use,cl,qs=fit(h,lim-h-1,drop_oc=OC_CUT and quarter_cut(a_,b_,CM_LAST)); st['models'].setdefault(key,{})[h]=(use,cl,qs)
            use,cl,qs=st['models'][key][h]
            P=cl.predict_proba(X[seg][:,use])[:,1];L=[q.predict(X[seg][:,use]) for q in qs]
            for t,p,l,md,hi in zip(idx[seg],P,L[0],L[1],L[2]): st['oos'][h][t]=(float(p),float(l),float(md),float(hi))
        if key not in st['done']: st['done'].append(key)
for k in list(st['models']):
    if k!=str(qkey.date()): st['models'][k]={}
pickle.dump(st,open(cache,'wb'))
sk={};fc=[]
for h in HOR:
    o=pd.DataFrame.from_dict(st['oos'][h],orient='index',columns=['p','lo','md','hi']).sort_index(); s=pd.Series(log,index=idx); y=(s.shift(-h)-s).reindex(o.index); o['y']=y; done=o.dropna(subset=['y'])
    # expanding calibration: at each quarter only forecasts already resolved are used
    pc=pd.Series(np.nan,index=o.index);cc=pd.Series(np.nan,index=o.index);bb=pd.Series(np.nan,index=o.index)
    for a_,b_ in zip(Q[:-1],Q[1:]):
        if a_<pd.Timestamp('2018-01-01',tz='UTC') or a_>today: continue
        pa=done[done.index<a_-pd.Timedelta(days=h+1)].tail(1095)
        if len(pa)<200: continue
        iso=IsotonicRegression(out_of_bounds='clip',y_min=.02,y_max=.98).fit(pa.p,(pa.y>0).astype(int)); seg=(o.index>=a_)&(o.index<b_)
        pc[seg]=iso.predict(o.p[seg]); cc[seg]=float(np.quantile(np.maximum(pa.lo-pa.y,pa.y-pa.hi),.8)); bb[seg]=float((done[done.index<a_-pd.Timedelta(days=h+1)].y>0).mean())
    o['pr']=pc;o['pc']=bb+.5*(pc-bb);o['cq']=cc; e=o.dropna(subset=['y','pc']); yb=(e.y>0).astype(float); base=e.y.expanding().apply(lambda s:(s>0).mean(),raw=True).shift(h).fillna(.5)
    br=lambda p:float(((p-yb)**2).mean()); cov=float(((e.y>=e.lo-e.cq)&(e.y<=e.hi+e.cq)).mean())
    sk[h]={'brier_skill_vs_base_pct':round((1-br(e.pc)/br(base))*100,2),'brier_skill_raw_pct':round((1-br(e.pr)/br(base))*100,2),'hit_pct':round(float(((e.pc>.5)==(yb>.5)).mean())*100,1),'base_pct':round(float(max(yb.mean(),1-yb.mean()))*100,1),'band_80_coverage_pct':round(cov*100,1),'n':int(len(e))}
    t=today
    if t in o.index and not np.isnan(o.pc[t]):
        p0=float(pxc.iloc[-1]);fc.append({'made':str(t.date()),'h':h,'target':str((t+pd.Timedelta(days=h)).date()),'p0':round(p0,2),'p_up':round(float(o.pc[t])*100,1),'p_up_raw':round(float(o.pr[t])*100,1),'low':round(p0*np.exp(o.lo[t]-o.cq[t]),0),'mid':round(p0*np.exp(o.md[t]),0),'high':round(p0*np.exp(o.hi[t]+o.cq[t]),0)})
past_oc=CM_LAST is not None and today>CM_LAST+pd.Timedelta(days=1)
out['onchain']={'until':None if CM_LAST is None else str(CM_LAST.date()),'cut':bool(OC_CUT),'past_end':bool(past_oc),'degraded':bool(past_oc and not OC_CUT),
                'note':('אחרי סוף קובץ ה-on-chain התחזית מחושבת בלי עמודות ה-on-chain' if OC_CUT else 'התחזית פגומה: עמודות ה-on-chain חסרות מאז '+str(CM_LAST.date())+' והמודל לא אומן על חוסר') if past_oc else None}
if past_oc and not OC_CUT:
    for x_ in fc: x_['degraded']=True
out['forecast']=fc;out['forecast_skill_history']=sk
# keep each forecast once and score those that came due
ff=f'{D}/forecasts.csv'; new=pd.DataFrame(fc); old=pd.read_csv(ff) if os.path.exists(ff) else pd.DataFrame()
if len(new):
    al=pd.concat([old,new],ignore_index=True).drop_duplicates(['made','h'],keep='first')
else: al=old
if len(al):
    al['actual']=[float(pxc.get(pd.Timestamp(t,tz='UTC'),np.nan)) for t in al.target]
    al['hit']=np.where(al.actual.isna(),np.nan,((al.p_up>=50)==(al.actual>al.p0)).astype(float)); al['in_band']=np.where(al.actual.isna(),np.nan,((al.actual>=al.low)&(al.actual<=al.high)).astype(float))
    al.to_csv(ff,index=False); res=al.dropna(subset=['actual']); out['live_forecast_score']={'made':int(len(al)),'resolved':int(len(res)),'hit_pct':None if res.empty else round(float(res.hit.mean())*100,1),'in_band_pct':None if res.empty else round(float(res.in_band.mean())*100,1)}
# ---- analogs: similar past days, outcomes known
cols=['trend_10','trend_50','trend_200','vol20','mayer','from_ath','range_365']; Z=Fc[cols];mu=Z.mean();sd=Z.std();Z=(Z-mu)/sd;ok=Z.dropna().index;ok=ok[ok<=today-pd.Timedelta(days=180)];dist=np.sqrt(((Z.loc[ok]-Z.iloc[-1])**2).sum(axis=1)).sort_values();ch=[]
for t in dist.index:
    if all(abs((t-c).days)>=14 for c in ch): ch.append(t)
    if len(ch)==20: break
an={}
for h in (7,30,90):
    x=[float(pxc[t+pd.Timedelta(days=h)]/pxc[t]-1) for t in ch if t+pd.Timedelta(days=h) in pxc.index]; an[h]={'up_pct':round(float(np.mean(np.array(x)>0))*100,0),'median_pct':round(float(np.median(x))*100,1)}
out['analogs']={'n':len(ch),'closest':[str(t.date()) for t in ch[:3]],'outcomes':an}
# ---- challenger
st_d=cfg['start']; pfile=f'{D}/params.json'; P=json.load(open(pfile,encoding='utf-8')) if os.path.exists(pfile) else {'schedule':[{'from':st_d,**DEF}],'last_review':None,'log':[]}
b5=M.bars(m,'5min');idx_=d.index;lr=np.log(d.close).diff();vol=lr.rolling(30,min_periods=30).std();may=d.close/d.close.rolling(200,min_periods=200).mean();dt=idx_+pd.Timedelta(days=1)
vol5=pd.Series(vol.values,index=dt).reindex(b5.index,method='ffill').values;may5=pd.Series(may.values,index=dt).reindex(b5.index,method='ffill').values
day=np.clip(np.searchsorted(idx_.values,(b5.index-pd.Timedelta(seconds=1)).floor('D').values),0,len(idx_)-1);n=len(b5);ns=len(idx_)
ml,_=M.gal_targets(px,F,cfg['th'],idx_[0].strftime('%Y-%m-%d'));ml=ml.reindex(idx_);rule=M.trend_basket(px).reindex(idx_);vp_=M.value_percentile(F).reindex(idx_)
_,choices=M.harvest_walk(b5,vol5,may5,day,ns,cfg['capital']/2,cfg['fee'],cfg['cap'],pd.Timestamp(st_d,tz='UTC'))
ks,ms,ws=[np.full(n,x) for x in (M.DEFAULT[0],M.DEFAULT[1],M.DEFAULT[3])]
for y,kk,mm,vvv,www in choices:
    q=int(np.searchsorted(b5.index,pd.Timestamp(f'{y}-01-01',tz='UTC')));ks[q:],ms[q:],ws[q:]=kk,mm,www
newday=np.r_[True,day[1:]!=day[:-1]];Vd=pd.Series(d.volume.values,index=dt).reindex(b5.index,method='ffill').fillna(0).values
start0=idx_[0].strftime('%Y-%m-%d');Gc={}
def gate_arr(thr):
    if thr not in Gc: Gc[thr]=pd.Series(M.meta_gate(d,F,start0,thr).values,index=dt).reindex(b5.index,method='ffill').fillna(True).values.astype(bool)
    return Gc[thr]
def Ed(w):
    e=((w*ml.fillna(rule)+(1-w)*rule)*4).round()/4; e=e.where(~(vp_<.10),np.maximum(e,.75)); return e.where(~(vp_>.90),np.minimum(e,.5))
def sim(sched,t0):
    s=int(np.searchsorted(b5.index,pd.Timestamp(t0,tz='UTC')));T=pd.Timestamp(t0,tz='UTC');E=pd.Series(np.nan,index=idx_);hs=np.zeros(n);g=np.ones(n,bool)
    for i,x in enumerate(sched):
        a0=pd.Timestamp(x['from'],tz='UTC');a1=pd.Timestamp(sched[i+1]['from'],tz='UTC') if i+1<len(sched) else pd.Timestamp('2100-01-01',tz='UTC');e=Ed(x['w']);m_=(idx_>=a0)&(idx_<a1);E[m_]=e[m_]
        j0=int(np.searchsorted(b5.index,a0));j1=int(np.searchsorted(b5.index,a1));hs[j0:j1]=x['hs'];g[j0:j1]=gate_arr(x['thr'])[j0:j1]
    E[E.index<T]=np.nan;E5=pd.Series(E.values,index=dt).reindex(b5.index,method='ffill').values
    return M.unified(b5.high.values,b5.low.values,b5.close.values,b5.volume.values,Vd,vol5,E5,newday,g,day,s,n,ks,ms,ws,20,cfg['fee'],cfg['slip'],.0005,cfg['cap'],cfg['capd'],hs,ns,float(cfg['capital'])),E
today_s=str(today.date());rev=P['last_review']
if rev is None or (today-pd.Timestamp(rev,tz='UTC')).days>=7:
    cur=P['schedule'][-1];base,_=sim([{**cur,'from':'2014-01-01'}],'2014-01-01');bq=pd.Series(base[0],index=idx_).dropna();rows=[]
    rng=np.random.default_rng(11)
    def boot(x):
        x=np.asarray(x);T=len(x);mx=x.mean();c=0
        for _ in range(500):
            st_=rng.random(T)<1/20;st_[0]=True;pos=np.where(st_)[0];l=np.diff(np.r_[pos,T]);ss=rng.integers(0,T,len(pos));i=np.concatenate([(a+np.arange(L))%T for a,L in zip(ss,l)]);c+=(x[i]-mx).mean()>=mx
        return c/500
    for w in (.25,.5,.75):
        for h_ in (0.,.25,.5):
            for th in (.7,.8,.9):
                if {'w':w,'hs':h_,'thr':th}=={k:cur[k] for k in('w','hs','thr')}: continue
                r,_=sim([{'from':'2014-01-01','w':w,'hs':h_,'thr':th}],'2014-01-01');q=pd.Series(r[0],index=idx_).dropna();k=q.index.intersection(bq.index);ra=q[k].pct_change().dropna();rb=bq[k].pct_change().dropna();sh=lambda x:float(x.mean()/x.std()*np.sqrt(365))
                rows.append({'w':w,'hs':h_,'thr':th,'sharpe':round(sh(ra),3),'sharpe3y':round(sh(ra.tail(1095)),3),'dSh':sh(ra)-sh(rb),'dSh3':sh(ra.tail(1095))-sh(rb.tail(1095)),'p':boot((ra-rb).values)})
    T=pd.DataFrame(rows);T.to_csv(f'{D}/review_{today_s}.csv',index=False);ok=T[(T.dSh>.03)&(T.dSh3>0)&(T.p<.1)].sort_values('dSh',ascending=False)
    lastc=pd.Timestamp(P['schedule'][-1]['from'],tz='UTC');adopt=None
    if len(ok) and (today-lastc).days>=90:
        x=ok.iloc[0];adopt={'from':str((today+pd.Timedelta(days=1)).date()),'w':float(x.w),'hs':float(x.hs),'thr':float(x.thr)};P['schedule'].append(adopt)
    P['last_review']=today_s;P['log'].append({'date':today_s,'candidates':int(len(T)),'passed':int(len(ok)),'best_dSharpe':round(float(T.dSh.max()),3),'best_p':round(float(T.p.min()),3),'adopted':adopt})
    json.dump(P,open(pfile,'w',encoding='utf-8'),indent=1)
out['challenger_review']=P['log'][-1] if P['log'] else None
out['challenger_params']=P['schedule'][-1]
r,E=sim(P['schedule'],st_d);et,es,ep,qq,tt=r[7],r[8],r[9],r[10],r[11];cash=float(cfg['capital']);btc=0.;F_,S_=cfg['fee'],cfg['slip'];rows=[]
for t_,s_,p_,q_,tk in zip(et,es,ep,qq,tt):
    k=F_+S_ if tk==0 else F_
    if s_>0:cash-=p_*q_*(1+k);btc+=q_
    else:cash+=p_*q_*(1-k);btc-=q_
    rows.append((b5.index[int(t_)],'GAL' if tk==0 else 'HARVEST','BUY' if s_>0 else 'SELL',p_,q_,p_*q_))
L=pd.DataFrame(rows,columns=['time','track','side','price','btc','usd']);L.to_csv(f'{D}/ledger_ch.csv',index=False)
out['challenger']={'value':round(cash+btc*float(m.close.iloc[-1]),2),'actions':len(L),'target_exposure_pct':None if E.dropna().empty else float(E.dropna().iloc[-1]*100)}
json.dump(out,open(f'{D}/latest.json','w',encoding='utf-8'),ensure_ascii=False,indent=1,default=str);sys.stdout.buffer.write((json.dumps(out,ensure_ascii=False,default=str)+'\n').encode('utf-8'));sys.stdout.flush()
