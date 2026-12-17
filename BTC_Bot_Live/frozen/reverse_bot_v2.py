#!/usr/bin/env python3
"""
Reverse-engineered Bitcoin bot v2 (one wallet, combined brain, close-time gate): historical simulator (no live trading, no exchange access).
Tracks (spot only, no leverage, no shorting):
  GAL     - every quarter reverse-engineers the swings already CONFIRMED in the past, learns what the
            market looked like inside up-swings, then sets daily exposure 0-100%.
  HARVEST - ladder of lots bought on volatility-scaled dips; each lot is sold only at its profit target.
            Its parameters are re-chosen every January using only earlier data.
No look-ahead: decisions use closed data only, fills are one minute after the close, a bar cannot both
buy and sell the same lot, and --cut lets you prove decisions do not change when the future is removed.
Run: python3 reverse_bot.py --hist H.csv.gz --latest L.csv --coinmetrics btc.csv --out out/
"""
import argparse, json, warnings, itertools
import numpy as np, pandas as pd
from numba import njit
from sklearn.ensemble import HistGradientBoostingClassifier as HGB
warnings.filterwarnings('ignore')

# ---------- data ----------
def load(a):
    d = pd.concat([pd.read_csv(a.hist), pd.read_csv(a.latest)], ignore_index=True)
    d['ts'] = pd.to_datetime(d['timestamp'], unit='s', utc=True)
    d = d.drop_duplicates('ts', keep='last').sort_values('ts').set_index('ts')[['open','high','low','close','volume']].astype('float64')
    if a.cut: d = d[d.index < pd.Timestamp(a.cut, tz='UTC')]
    return d
def bars(m, rule):
    b = m.resample(rule, label='right', closed='right').agg({'open':'first','high':'max','low':'min','close':'last','volume':'sum'}).dropna()
    b['fill'] = m.close.shift(-1).reindex(b.index); b['fill'] = b.fill.ffill().fillna(b.close)
    return b

# ---------- reverse engineering: confirmed swings only ----------
def confirmed_swings(p, th):
    """Zigzag on prices p; a pivot exists only after price has reversed by th. Unfinished last leg is not labelled."""
    legs=[]; hi=lo=p[0]; hi_i=lo_i=0; s=0; last=0
    for i in range(1,len(p)):
        x=p[i]
        if s==0:
            if x>hi: hi,hi_i=x,i
            if x<lo: lo,lo_i=x,i
            if x>=lo*(1+th): s,last,hi,hi_i=1,lo_i,x,i
            elif x<=hi*(1-th): s,last,lo,lo_i=-1,hi_i,x,i
        elif s==1:
            if x>hi: hi,hi_i=x,i
            elif x<=hi*(1-th): legs.append((last,hi_i,1)); last=hi_i; s,lo,lo_i=-1,x,i
        else:
            if x<lo: lo,lo_i=x,i
            elif x>=lo*(1+th): legs.append((last,lo_i,-1)); last=lo_i; s,hi,hi_i=1,x,i
    return legs
def labels(p, th):
    y=np.full(len(p),np.nan)
    for a,b,d in confirmed_swings(p,th): y[a:b]=1.0 if d==1 else 0.0
    return y

def features(px, vol_btc, cm):
    c=np.log(px); r=c.diff(); v20=r.rolling(20).std(); v100=r.rolling(100,min_periods=50).std(); X={}
    for L in [10,20,50,100,200,400]:
        X[f'trend_{L}']=(c-c.shift(L))/(v100*np.sqrt(L))
    for L in [20,50,100,200]:
        t=(c-c.shift(L))/(v100*np.sqrt(L)); X[f'accel_{L}']=t-t.shift(L//2)
    X['vol20']=np.log(v20); X['vol_ratio']=np.log(v20/v100)
    X['mayer']=np.log(px/px.rolling(200,min_periods=150).mean())
    X['from_ath']=np.log(px/px.cummax()); ath=(px>=px.cummax()).astype(int)
    X['days_since_ath']=np.log1p(ath.groupby(ath.cumsum()).cumcount())
    for L in [100,365]:
        h=px.rolling(L,min_periods=L//2).max(); l=px.rolling(L,min_periods=L//2).min(); X[f'range_{L}']=(px-l)/(h-l+1e-12)
    # on-chain: value of day D is used only from the close of D+1; never forward-filled past the last real value
    a=cm.reindex(px.index).shift(1)
    X['mvrv']=np.log(a.CapMVRVCur); X['mvrv_30']=X['mvrv'].diff(30); X['active']=np.log(a.AdrActCnt)-np.log(a.AdrActCnt).rolling(365,min_periods=180).mean()
    X['hash_60']=np.log(a.HashRate).diff(60); X['tx_30']=np.log(a.TxTfrCnt).diff(30)
    X['ex_flow']=((a.FlowInExNtv-a.FlowOutExNtv)/a.SplyCur).rolling(7).sum()
    hv=pd.to_datetime(['2012-11-28','2016-07-09','2020-05-11','2024-04-20'],utc=True)
    X['halving_days']=pd.Series([(t-hv[hv<=t][-1]).days if (hv<=t).any() else np.nan for t in px.index],px.index,dtype=float)
    return pd.DataFrame(X).replace([np.inf,-np.inf],np.nan)

def gal_targets(px, F, th, start):
    """Quarterly: label only swings confirmed before the refit date, fit, predict the next quarter."""
    tgt=pd.Series(np.nan,index=px.index); models=[]
    refits=pd.date_range(pd.Timestamp(start,tz='UTC'),px.index[-1]+pd.Timedelta(days=92),freq='QS')
    for a,b in zip(refits[:-1],refits[1:]):
        hist=px[px.index<a]
        if len(hist)<400: continue
        y=labels(hist.values,th); ok=~np.isnan(y)
        if ok.sum()<300 or len(set(y[ok]))<2: continue
        Xt=F.loc[hist.index].values[ok]; use=~np.all(np.isnan(Xt),axis=0); Xt=Xt[:,use]
        m=HGB(max_iter=100,learning_rate=.05,max_depth=3,min_samples_leaf=30,l2_regularization=1,early_stopping=False,random_state=0).fit(Xt,y[ok].astype(int))
        seg=(px.index>=a)&(px.index<b)
        if seg.any():
            p=m.predict_proba(F.values[seg][:,use])[:,1]; tgt[seg]=np.round(np.clip((p-.3)/.4,0,1)*4)/4
        models.append((a,m,use))
    return tgt,models

def run_gal(tgt, fill, vol_usd, cash, fee, slip, cap):
    rows=[]; btc=0.0; eq=np.full(len(tgt),np.nan); f=fill.values; t=tgt.values; V=vol_usd.values; idx=tgt.index
    for i in range(len(t)):
        E=cash+btc*f[i]
        if not np.isnan(t[i]):
            d=t[i]*E-btc*f[i]
            if abs(d)>=0.02*E and abs(d)>=10:
                lim=cap*(V[i+1] if i+1<len(V) else V[i]); d=np.sign(d)*min(abs(d),lim)
                if abs(d)>=10:
                    q=d/f[i]; c=fee+slip
                    if d>0:
                        d=min(d,cash/(1+c)); q=d/f[i]; cash-=d*(1+c); btc+=q
                    else:
                        q=max(q,-btc); d=q*f[i]; cash+=-d*(1-c); btc+=q
                    rows.append((idx[i],'GAL','BUY' if q>0 else 'SELL',f[i],abs(q),abs(d),t[i]))
        eq[i]=cash+btc*f[i]
    return pd.Series(eq,index=idx),rows

# ---------- harvest ----------
@njit
def harvest(H,L,C,V,vol,may,day,s,e,k,m,vmax,widen,N,fee,eps,cap,nd,cash0,log):
    cash=cash0; qty=np.zeros(N+1); ent=np.zeros(N+1); tp=np.zeros(N+1); t0=np.zeros(N+1,np.int64); nl=0
    eq=np.full(nd,np.nan); anchor=C[s]; pnl=[0.0][:0]; hold=[0][:0]; et=[0][:0]; es=[0][:0]; ep=[0.0][:0]; eq_=[0.0][:0]
    for t in range(s,e):
        i=0
        while i<nl:
            if H[t]>tp[i]*(1+eps) and V[t]>0:
                q=min(qty[i],cap*V[t]); cash+=q*tp[i]*(1-fee); qty[i]-=q
                if log: et.append(t);es.append(-1);ep.append(tp[i]);eq_.append(q)
                if qty[i]<=1e-12:
                    pnl.append(tp[i]*(1-fee)/(ent[i]*(1+fee))-1); hold.append(t-t0[i])
                    for j in range(i,nl-1):
                        qty[j]=qty[j+1];ent[j]=ent[j+1];tp[j]=tp[j+1];t0[j]=t0[j+1]
                    nl-=1; continue
            i+=1
        if nl==0: anchor=max(anchor,C[t])
        v=vol[t]
        if v==v and nl<N and cash>1e-9 and (may[t]<vmax[t] or vmax[t]>=99):
            s0=max(k[t]*v,.01); ref=anchor if nl==0 else ent[nl-1]; lv=ref*(1-min(.6,s0*widen[t]**nl))
            if L[t]<lv*(1-eps) and V[t]>0:
                E=cash+(qty[:nl]*C[t]).sum(); target=min(cash,E/N); mx=cap*V[t]*lv
                if mx>=.2*target and target>=10:
                    amt=min(target,mx); q=amt/(lv*(1+fee)); qty[nl]=q; ent[nl]=lv; t0[nl]=t; tp[nl]=lv*(1+max(m[t]*v,2*fee+.003)); nl+=1; cash-=amt
                    if log: et.append(t);es.append(1);ep.append(lv);eq_.append(q)
        eq[day[t]]=cash+(qty[:nl]*C[t]).sum()
    return eq,np.array(pnl),np.array(hold),nl,ent[:nl].copy(),t0[:nl].copy(),qty[:nl].copy(),np.array(et),np.array(es),np.array(ep),np.array(eq_)

GRID=list(itertools.product([1.,2.],[.5,1.,2.],[1.6,99.],[1.,1.15]))
DEFAULT=(2.,1.,99.,1.15)      # fixed before any data was examined for the start of the run
def calmar(eq):
    q=pd.Series(eq).dropna()
    if len(q)<180: return -9
    r=q.iloc[-1]/q.iloc[0]; y=len(q)/365; dd=(q/q.cummax()-1).min()
    return (r**(1/y)-1)/max(1e-3,-dd)
def harvest_walk(b5,vol5,may5,day,nd,cash,fee,cap,t_start):
    H,L,C,V=b5.high.values,b5.low.values,b5.close.values,b5.volume.values; n=len(C)
    ks,ms,vs,ws=[np.full(n,x) for x in DEFAULT]; choices=[]
    years=sorted(set(b5.index.year))
    for y in years[1:]:
        cut=int(np.searchsorted(b5.index,pd.Timestamp(f'{y}-01-01',tz='UTC'))); best=None;bc=-9
        for g in GRID:
            a=[np.full(n,x) for x in g]
            r=harvest(H,L,C,V,vol5,may5,day,0,cut,a[0],a[1],a[2],a[3],20,fee,.0005,cap,nd,cash,False)
            c=calmar(r[0]) if len(r[1])>=10 else -9
            if c>bc: bc,best=c,g
        if best is None: best=DEFAULT
        choices.append((y,)+best); ks[cut:],ms[cut:],vs[cut:],ws[cut:]=best
    return harvest(H,L,C,V,vol5,may5,day,int(np.searchsorted(b5.index,t_start)),n,ks,ms,vs,ws,20,fee,.0005,cap,nd,cash,True),choices

def trend_basket(px):
    c=px.values; S=lambda n:pd.Series(c).rolling(n,min_periods=n).mean().values
    R=lambda n:pd.Series(c).rolling(n,min_periods=n).max().shift(1).values; Lw=lambda n:pd.Series(c).rolling(n,min_periods=n).min().shift(1).values
    P=[]
    for L in [10,20,50,100,200,400,800]:
        P.append(c>np.r_[np.full(L,np.nan),c[:-L]]); P.append(c>np.nan_to_num(S(L),nan=np.inf))
    for f,s in [(5,20),(10,30),(10,50),(20,50),(20,100),(50,200),(100,400)]: P.append(S(f)>S(s))
    for N,M in [(20,10),(50,20),(100,50),(200,100),(20,20),(50,50)]:
        en=c>R(N);ex=c<Lw(M);p=np.zeros(len(c));st=0
        for i in range(len(c)):
            if st==0 and en[i]:st=1
            elif st==1 and ex[i]:st=0
            p[i]=st
        P.append(p>0)
    return pd.Series(np.round(np.mean(np.array(P,float),0)*4)/4,index=px.index)

def stats(q):
    q=q.dropna(); q=q[q.index>=q.index[0]]; r=q.pct_change().dropna(); y=len(r)/365
    return dict(final=round(float(q.iloc[-1]),2),multiple=round(float(q.iloc[-1]/q.iloc[0]),2),cagr_pct=round(((q.iloc[-1]/q.iloc[0])**(1/y)-1)*100,1),max_dd_pct=round(float((q/q.cummax()-1).min())*100,1),sharpe=round(float(r.mean()/r.std()*np.sqrt(365)),2))


# ---------- v2: smarter layers ----------
def value_percentile(F):
    """Where today's valuation sits inside its OWN past: expanding rank, MVRV first, 200-day ratio when MVRV is missing."""
    a=F['mvrv'].expanding(min_periods=365).rank(pct=True); b=F['mayer'].expanding(min_periods=365).rank(pct=True)
    return a.fillna(b)

def meta_gate(d, F, start, thr, horizon=60):
    """Quarterly: learn from past candidate lots whose outcome is already known: did price reach the target within horizon days?"""
    c,h=d.close.values,d.high.values; v=np.log(d.close).diff().rolling(30,min_periods=30).std().values; n=len(c)
    y=np.full(n,np.nan)
    for t in range(n-horizon):
        if v[t]==v[t]: y[t]=float(h[t+1:t+horizon+1].max()>=c[t]*(1+max(v[t],.005)))
    X=F.reindex(d.index).values; gate=np.ones(n,bool); idx=d.index
    refits=pd.date_range(pd.Timestamp(start,tz='UTC'),idx[-1]+pd.Timedelta(days=92),freq='QS')
    for a,b in zip(refits[:-1],refits[1:]):
        lim=np.searchsorted(idx.values,a.to_datetime64())-horizon-1
        if lim<300: continue
        ok=np.where(~np.isnan(y[:lim]))[0]
        if len(ok)<300 or len(set(y[ok]))<2: continue
        use=~np.all(np.isnan(X[ok]),axis=0)
        m=HGB(max_iter=100,learning_rate=.05,max_depth=3,min_samples_leaf=30,l2_regularization=1,early_stopping=False,random_state=0).fit(X[ok][:,use],y[ok].astype(int))
        seg=(idx>=a)&(idx<b)
        if seg.any(): gate[seg]=m.predict_proba(X[seg][:,use])[:,1]>=thr
    return pd.Series(gate,index=idx)

@njit
def unified(H,L,C,V,Vd,vol,E,newday,gate,day,s,e,k,m,widen,N,fee,slip,eps,cap,capd,hshare,nd,cash0):
    cash=cash0; core=0.0; qty=np.zeros(N+1); ent=np.zeros(N+1); tp=np.zeros(N+1); t0=np.zeros(N+1,np.int64); nl=0
    eq=np.full(nd,np.nan); anchor=C[s]; pnl=[0.0][:0]; hold=[0][:0]; et=[0][:0]; es=[0][:0]; ep=[0.0][:0]; eq_=[0.0][:0]; et_track=[0][:0]; Et=0.0; c=fee+slip
    for t in range(s,e):
        i=0
        while i<nl:
            if H[t]>tp[i]*(1+eps) and V[t]>0:
                q=min(qty[i],cap*V[t]); cash+=q*tp[i]*(1-fee); qty[i]-=q
                et.append(t);es.append(-1);ep.append(tp[i]);eq_.append(q);et_track.append(1)
                if qty[i]<=1e-12:
                    pnl.append(tp[i]*(1-fee)/(ent[i]*(1+fee))-1); hold.append(t-t0[i])
                    for j in range(i,nl-1):
                        qty[j]=qty[j+1];ent[j]=ent[j+1];tp[j]=tp[j+1];t0[j]=t0[j+1]
                    nl-=1; continue
            i+=1
        LV=(qty[:nl]*C[t]).sum(); W=cash+core*C[t]+LV
        if newday[t] and E[t]==E[t]:
            Et=E[t]; d_=Et*(W-LV)-core*C[t]
            if abs(d_)>=.02*W and abs(d_)>=10:
                lim=capd*Vd[t]*C[t]; d_=min(abs(d_),lim)*(1.0 if d_>0 else -1.0)
                if d_>0: d_=min(d_,cash/(1+c))
                if abs(d_)>=10:
                    q=d_/C[t]
                    if q<0: q=max(q,-core); d_=q*C[t]
                    if d_>0: cash-=d_*(1+c)
                    else: cash+=-d_*(1-c)
                    core+=q; et.append(t);es.append(1 if q>0 else -1);ep.append(C[t]);eq_.append(abs(q));et_track.append(0)
        if nl==0: anchor=max(anchor,C[t])
        v=vol[t]
        if hshare>0 and v==v and nl<N and cash>1e-9 and gate[t]:
            s0=max(k[t]*v,.01); ref=anchor if nl==0 else ent[nl-1]; lv=ref*(1-min(.6,s0*widen[t]**nl))
            if L[t]<lv*(1-eps) and V[t]>0:
                W=cash+core*C[t]+LV; budget=hshare*(1-Et)*W-LV; target=min(cash,hshare*W/N,budget); mx=cap*V[t]*lv
                if target>=10 and mx>=.2*target:
                    amt=min(target,mx); q=amt/(lv*(1+fee)); qty[nl]=q;ent[nl]=lv;t0[nl]=t;tp[nl]=lv*(1+max(m[t]*v,2*fee+.003));nl+=1;cash-=amt
                    et.append(t);es.append(1);ep.append(lv);eq_.append(q);et_track.append(1)
        eq[day[t]]=cash+core*C[t]+(qty[:nl]*C[t]).sum()
    return eq,np.array(pnl),np.array(hold),nl,ent[:nl].copy(),t0[:nl].copy(),qty[:nl].copy(),np.array(et),np.array(es),np.array(ep),np.array(eq_),np.array(et_track)

def main():
    ap=argparse.ArgumentParser()
    for k,d in [('--hist',None),('--latest',None),('--coinmetrics',None),('--out','out2'),('--cut',None),('--start','2012-01-01'),('--mode','D'),('--tag','')]: ap.add_argument(k,default=d)
    ap.add_argument('--capital',type=float,default=1000.);ap.add_argument('--fee',type=float,default=.001);ap.add_argument('--slip',type=float,default=.0005)
    ap.add_argument('--th',type=float,default=.2);ap.add_argument('--cap',type=float,default=.1);ap.add_argument('--capd',type=float,default=.1);ap.add_argument('--gate',type=float,default=.8)
    a=ap.parse_args()
    m=load(a); d=bars(m,'1D'); d.index=d.index-pd.Timedelta(days=1); idx=d.index
    cm=pd.read_csv(a.coinmetrics,parse_dates=['time']).set_index('time'); cm.index=cm.index.tz_localize('UTC')
    if a.cut: cm=cm[cm.index<pd.Timestamp(a.cut,tz='UTC')]
    pre=cm.PriceUSD.dropna(); pre=pre[pre.index<idx[0]]
    px=pd.concat([pre,d.close]); F=features(px,pd.concat([pd.Series(np.nan,index=pre.index),d.volume]),cm)
    ml,_=gal_targets(px,F,a.th,idx[0].strftime('%Y-%m-%d')); ml=ml.reindex(idx); rule=trend_basket(px).reindex(idx)
    E=((rule+ml.fillna(rule))/2*4).round()/4
    if a.mode=='R': E=rule.copy()
    if a.mode=='M': E=ml.copy()
    if a.mode in 'BCD':
        p=value_percentile(F).reindex(idx); E=E.where(~(p<.10),np.maximum(E,.75)); E=E.where(~(p>.90),np.minimum(E,.5))
    t_start=pd.Timestamp(a.start,tz='UTC'); E[E.index<t_start]=np.nan
    b5=bars(m,'5min'); lr=np.log(d.close).diff(); vol=lr.rolling(30,min_periods=30).std(); may=d.close/d.close.rolling(200,min_periods=200).mean(); dt=idx+pd.Timedelta(days=1)
    vol5=pd.Series(vol.values,index=dt).reindex(b5.index,method='ffill').values; may5=pd.Series(may.values,index=dt).reindex(b5.index,method='ffill').values
    day=np.clip(np.searchsorted(idx.values,(b5.index-pd.Timedelta(seconds=1)).floor('D').values),0,len(idx)-1); n=len(b5)
    _,choices=harvest_walk(b5,vol5,may5,day,len(idx),a.capital/2,a.fee,a.cap,t_start)
    ks,ms,ws=[np.full(n,x) for x in (DEFAULT[0],DEFAULT[1],DEFAULT[3])]
    for y,kk,mm,vv,ww in choices:
        c=int(np.searchsorted(b5.index,pd.Timestamp(f'{y}-01-01',tz='UTC'))); ks[c:],ms[c:],ws[c:]=kk,mm,ww
    gate=np.ones(n,bool)
    if a.mode=='D':
        g=meta_gate(d,F,idx[0].strftime('%Y-%m-%d'),a.gate); gate=pd.Series(g.values,index=dt).reindex(b5.index,method='ffill').fillna(True).values.astype(bool)
    # new-day flag: first 5-minute bar after a daily close; target decided at that close
    newday=np.r_[True,day[1:]!=day[:-1]]
    E5=pd.Series(E.values,index=dt).reindex(b5.index,method='ffill').values
    Vd=pd.Series(d.volume.values,index=dt).reindex(b5.index,method='ffill').fillna(0).values
    hs=.5 if a.mode in 'CD' else 0.
    s=int(np.searchsorted(b5.index,t_start))
    eq,p,h,nl,ent,t0,qty,et,es,ep,eq_,tr=unified(b5.high.values,b5.low.values,b5.close.values,b5.volume.values,Vd,vol5,E5,newday,gate,day,s,n,ks,ms,ws,20,a.fee,a.slip,.0005,a.cap,a.capd,hs,len(idx),a.capital)
    q=pd.Series(eq,index=idx).dropna(); q=q[q.index>=t_start]
    hb=d.fill[d.index>=t_start].iloc[0]; bh=pd.Series(a.capital*(1-a.fee)/hb*d.fill.values,index=idx); bh=bh[bh.index>=t_start]
    t5=b5.index; last=b5.close.iloc[-1]; ow=last*(1-a.fee)/(ent*(1+a.fee))>1; Y=365*288; age=n-1-t0; closed=len(p)
    H={'closed':closed,'open':int(nl),'win_closed':round(float((p>0).mean()*100),2) if closed else None,'win_incl_open':round(((p>0).sum()+ow.sum())/max(1,closed+nl)*100,2),'within_1y':round((((p>0)&(h<=Y)).sum()+(ow&(age<=Y)).sum())/max(1,closed+nl)*100,2),'max_hold_days':int(h.max()/288) if closed else 0,'gate_share':round(float(gate[s:].mean()*100),1)}
    led=pd.DataFrame({'time':t5[et.astype(int)] if len(et) else [],'track':np.where(tr==0,'GAL','HARVEST'),'side':np.where(es>0,'BUY','SELL'),'price':ep,'btc':eq_}); led['usd']=led.price*led.btc
    led.to_csv(f'{a.out}/ledger{a.tag}.csv',index=False); pd.DataFrame({'bot':q,'hold':bh,'E':E.reindex(q.index)}).to_csv(f'{a.out}/equity{a.tag}.csv')
    S={'mode':a.mode,'first':str(q.index[0].date()),'bot':stats(q),'hold':stats(bh),'lots':H,'actions':len(led),'avg_E':round(float(E.reindex(q.index).mean()*100),1)}
    json.dump(S,open(f'{a.out}/summary{a.tag}.json','w'),indent=1,default=str); print(json.dumps(S,default=str))
if __name__=='__main__': main()
