#!/usr/bin/env python3
"""
Bitcoin bot v3 (historical/paper simulator: no exchange connection, no real orders).
Built on the frozen v2 brain (reverse_bot_v2.py beside this file), with every audit recommendation applied:
  CORE    - daily exposure from v2's combined brain, changed only after the new level holds 5 straight days; ladder track removed.
  SLEEVE  - every 4 hours: walk-forward model of the 24-hour move; long only when P>=55% and the confirmed core is at 75%+.
  SIZING  - position size from the predicted 1-day price band versus its own past, never from P(up) forecasts.
  EXECUTE - limit order 0.1% better than the decision price, held up to 60 minutes, then market.
Capital in profile "all": 70% core, 30% sleeve, rebalanced quarterly using cash only. Profile "core" (default) runs the core alone at market.
No look-ahead: models see only outcomes already known; decisions use closed bars; orders act from the next bar.
"""
import argparse,json,os,warnings,importlib.util
import numpy as np,pandas as pd
from numba import njit
from sklearn.ensemble import HistGradientBoostingClassifier as HC,HistGradientBoostingRegressor as HR
warnings.filterwarnings('ignore')
_h=os.path.dirname(os.path.abspath(__file__))
_s=importlib.util.spec_from_file_location('v2brain',os.path.join(_h,'reverse_bot_v2.py'));M=importlib.util.module_from_spec(_s);_s.loader.exec_module(M)

def confirm(E,n):
    """A new level is adopted only after it has held n days in a row."""
    o=[];c=np.nan;p=None;k=0
    for e in E.values:
        if np.isnan(e): o.append(np.nan);continue
        k=k+1 if p==e else 1;p=e
        if np.isnan(c) or k>=n: c=e
        o.append(c)
    return pd.Series(o,index=E.index)

def short_features(b):
    c=np.log(b.close);r=c.diff();v20=r.rolling(20).std();v100=r.rolling(100).std();X={}
    for L in [1,2,3,5]: X[f'r{L}']=(c-c.shift(L))/(v100*np.sqrt(L))
    X['v20']=np.log(v20);X['vr']=np.log(v20/v100);h=b.index.hour+b.index.minute/60
    X['hs']=pd.Series(np.sin(2*np.pi*h/24),b.index);X['hc']=pd.Series(np.cos(2*np.pi*h/24),b.index);X['dow']=pd.Series(b.index.dayofweek,b.index).astype(float)
    X['volr']=np.log1p(b.volume)-np.log1p(b.volume).rolling(100).mean();X['rng']=np.log(b.high/b.low)/v100;T={}
    Ls=[10,20,50,100,200,400,800]
    for L in Ls: T[L]=(c-c.shift(L))/(v100*np.sqrt(L));X[f't{L}']=T[L]
    for L in [20,100,400]:
        hh=b.high.rolling(L).max();ll=b.low.rolling(L).min();X[f'pos{L}']=(b.close-ll)/(hh-ll+1e-9)
    for L in [20,50,100,200,400]:
        X[f'acc{L}']=T[L]-T[L].shift(L//2);sg=np.sign(c.shift(1)-c.shift(1+L));hit=(sg==np.sign(r)).astype(float).where(sg.notna());X[f'pers{L}']=hit.rolling(200,min_periods=100).mean()
    al=sum((T[L]>0).astype(float) for L in Ls);X['align']=al;X['dalign']=al-al.shift(20);a_=T[100]-T[100].shift(50);X['acc2']=a_-a_.shift(50)
    return pd.DataFrame(X,index=b.index).replace([np.inf,-np.inf],np.nan)

def sleeve_probs(b,H_,leaf,model_start='2015-01-01',train_from='2013-01-01'):
    X=short_features(b).values;f=b.fill.values;n=len(b);fut=np.r_[f[H_:]/f[:-H_],np.full(H_,np.nan)];y=(fut>1).astype(float);y[np.isnan(fut)]=np.nan
    P=np.full(n,np.nan);idx=b.index;t0=int(np.searchsorted(idx.values,np.datetime64(train_from)))
    edges=pd.date_range(pd.Timestamp(model_start,tz='UTC'),idx[-1]+pd.Timedelta(days=190),freq='6MS')
    for a,e in zip(edges[:-1],edges[1:]):
        te=(idx>=a)&(idx<e)
        if not te.any(): continue
        i0=int(np.argmax(idx>=a));tr=np.arange(t0,max(t0,i0-H_));tr=tr[~np.isnan(y[tr])]
        if len(tr)<2000: continue
        tr=tr[-200000:]
        m=HC(max_iter=80,learning_rate=.05,max_depth=3,min_samples_leaf=leaf,l2_regularization=1,max_bins=64,random_state=0,early_stopping=False).fit(X[tr],y[tr].astype(int));P[te]=m.predict_proba(X[te])[:,1]
    return pd.Series(P,index=idx)

def band_width(px,F,idx,vol):
    """Predicted next-day 80% price band (log width) from quantile models refit quarterly on already-known outcomes."""
    X=F.values;ix=F.index;lg=np.log(px.values);y=np.r_[lg[1:]-lg[:-1],np.nan];W=pd.Series(np.nan,index=ix)
    Q=pd.date_range(pd.Timestamp('2014-01-01',tz='UTC'),ix[-1]+pd.Timedelta(days=92),freq='QS');t0=int(np.searchsorted(ix.values,np.datetime64('2012-06-01')))
    kw=dict(max_iter=80,learning_rate=.05,max_depth=3,min_samples_leaf=30,early_stopping=False,random_state=0)
    for a,b in zip(Q[:-1],Q[1:]):
        if a>ix[-1]: break
        lim=int(np.searchsorted(ix.values,a.to_datetime64()))-2;ok=np.arange(t0,lim);ok=ok[~np.isnan(y[ok])];use=~np.all(np.isnan(X[ok]),axis=0);seg=(ix>=a)&(ix<b)
        if not seg.any(): continue
        lo=HR(loss='quantile',quantile=.1,**kw).fit(X[ok][:,use],y[ok]).predict(X[seg][:,use]);hi=HR(loss='quantile',quantile=.9,**kw).fit(X[ok][:,use],y[ok]).predict(X[seg][:,use]);W[seg]=np.clip(hi-lo,1e-4,None)
    w=W.reindex(idx).where(lambda s:s.notna(),2.56*vol)
    return (w.expanding(min_periods=60).median().shift(1)/w).clip(.5,1).fillna(1.0)

def build(hist,latest,cm_path,cut=None,tfs=(('4h',6,100),)):
    m=M.load(argparse.Namespace(hist=hist,latest=latest,cut=cut));m=m[m.index<=m.index[-1].floor('5min')]
    d=M.bars(m,'1D');d.index=d.index-pd.Timedelta(days=1);idx=d.index;dt=idx+pd.Timedelta(days=1)
    cm=pd.read_csv(cm_path,parse_dates=['time']).set_index('time');cm.index=cm.index.tz_localize('UTC')
    if cut: cm=cm[cm.index<pd.Timestamp(cut,tz='UTC')]
    pre=cm.PriceUSD.dropna();pre=pre[pre.index<idx[0]];px=pd.concat([pre,d.close]);F=M.features(px,pd.concat([pd.Series(np.nan,index=pre.index),d.volume]),cm)
    ml,_=M.gal_targets(px,F,.2,idx[0].strftime('%Y-%m-%d'));ml=ml.reindex(idx);rule=M.trend_basket(px).reindex(idx)
    E=((rule+ml.fillna(rule))/2*4).round()/4;q=M.value_percentile(F).reindex(idx);E=E.where(~(q<.10),np.maximum(E,.75));E=E.where(~(q>.90),np.minimum(E,.5))
    lr=np.log(d.close).diff();vol=lr.rolling(30,min_periods=30).std();size=band_width(px,F,idx,vol)
    b5=M.bars(m,'5min');day=np.clip(np.searchsorted(idx.values,(b5.index-pd.Timedelta(seconds=1)).floor('D').values),0,len(idx)-1);Vd=pd.Series(d.volume.values,index=dt).reindex(b5.index,method='ffill').fillna(0).values
    P={};B={}
    for tf,H_,leaf in tfs:
        rule_={'4h':'4h','1h':'1h'}[tf];b=M.bars(m,rule_);b['fill']=b.fill.ffill().fillna(b.close);P[(tf,H_)]=sleeve_probs(b,H_,leaf);B[tf]=b.index
    q_=pd.Series(b5.index).dt.to_period('Q');quarter=np.r_[False,(q_.values[1:]!=q_.values[:-1])]
    return dict(d=d,idx=idx,dt=dt,E0=E,size=size,b5=b5,day=day,Vd=Vd,P=P,bars=B,quarter=quarter,newday=np.r_[True,day[1:]!=day[:-1]],vol=vol)

@njit
def _fill(w,side,n,px,f,cash,btc):
    if side==1:
        n=min(n,cash[w]/(1+f));q=n/px;cash[w]-=n*(1+f);btc[w]+=q
    else:
        q=min(n,btc[w]);cash[w]+=q*px*(1-f);btc[w]-=q
    return q
@njit
def engine(H,L,C,V,Vd,E5,newday,decide,sig,sz,quarter,day,s,e,nd,cap0,share,sl0,fm,ft,slip,delta,W_,eps,capd,caps,Hold):
    cash=np.zeros(2);btc=np.zeros(2);cash[0]=cap0
    if s>=sl0 and share>0: cash[1]=cap0*share;cash[0]=cap0*(1-share)
    pos=0;left=0;ent=0.;Et=0.;taker=ft+slip;pa=np.zeros(2,np.int64);pn=np.zeros(2);pl=np.zeros(2);pt=np.zeros(2,np.int64)
    eq=np.full(nd,np.nan);xp=np.full(nd,np.nan);fees=np.zeros(nd);lt=[0][:0];lw=[0][:0];ls=[0][:0];lp=[0.0][:0];lq=[0.0][:0];lm=[0][:0];tp=[0.0][:0];nf=np.zeros(4,np.int64)
    for t in range(s,e):
        for w in range(2):
            if pa[w]!=0 and t>pt[w]:
                px=0.;f=0.;mk=0
                if pa[w]==1 and L[t]<pl[w]*(1-eps) and V[t]>0: px=pl[w];f=fm;mk=1
                elif pa[w]==-1 and H[t]>pl[w]*(1+eps) and V[t]>0: px=pl[w];f=fm;mk=1
                elif t>=pt[w]+W_: px=C[t];f=taker
                if px>0:
                    sd=int(pa[w]);q=_fill(w,sd,pn[w],px,f,cash,btc);fees[day[t]]+=q*px*f;lt.append(t);lw.append(w);ls.append(sd);lp.append(px);lq.append(q);lm.append(mk);nf[mk]+=1;pa[w]=0
                    if w==1:
                        if sd==1: ent=px*(1+f)
                        elif ent>0: tp.append(px*(1-f)/ent-1);ent=0.
        if quarter[t] and t>=sl0 and share>0:
            Wc=cash[0]+btc[0]*C[t];Ws=cash[1]+btc[1]*C[t];tar=share*(Wc+Ws);d=tar-Ws
            if d>0: x=min(d,cash[0]);cash[0]-=x;cash[1]+=x
            else: x=min(-d,cash[1]);cash[1]-=x;cash[0]+=x
        if newday[t] and E5[t]==E5[t] and pa[0]==0:
            Et=E5[t];Wc=cash[0]+btc[0]*C[t];d_=Et*Wc-btc[0]*C[t]
            if abs(d_)>=.02*Wc and abs(d_)>=10:
                d_=min(abs(d_),capd*Vd[t]*C[t])*(1.0 if d_>0 else -1.0)
                if d_>0: d_=min(d_,cash[0]/(1+taker))
                if abs(d_)>=10:
                    sd=1 if d_>0 else -1;n=abs(d_) if sd==1 else min(abs(d_)/C[t],btc[0])
                    if W_==0:
                        q=_fill(0,sd,n,C[t],taker,cash,btc);fees[day[t]]+=q*C[t]*taker;lt.append(t);lw.append(0);ls.append(sd);lp.append(C[t]);lq.append(q);lm.append(0);nf[0]+=1
                    else: pa[0]=sd;pn[0]=n;pl[0]=C[t]*(1-delta) if sd==1 else C[t]*(1+delta);pt[0]=t
        if decide[t] and share>0 and t>=sl0:
            order=0;n=0.
            if pos==1:
                left-=1
                if left<=0:
                    if sig[t]: left=Hold
                    else: pos=0;order=-1;n=btc[1]
            elif sig[t]:
                Ws=cash[1]+btc[1]*C[t];n=min(sz[t]*Ws,caps*Vd[t]/6*C[t],cash[1]/(1+taker))
                if n>=10: pos=1;left=Hold;order=1
            if order!=0 and n>0:
                if W_==0:
                    q=_fill(1,order,n,C[t],taker,cash,btc);fees[day[t]]+=q*C[t]*taker;lt.append(t);lw.append(1);ls.append(order);lp.append(C[t]);lq.append(q);lm.append(0);nf[0]+=1
                    if order==1: ent=C[t]*(1+taker)
                    elif ent>0: tp.append(C[t]*(1-taker)/ent-1);ent=0.
                else: pa[1]=order;pn[1]=n;pl[1]=C[t]*(1-delta) if order==1 else C[t]*(1+delta);pt[1]=t
        v=cash.sum()+btc.sum()*C[t];eq[day[t]]=v;xp[day[t]]=btc.sum()*C[t]/v
    return eq,xp,fees,np.array(lt),np.array(lw),np.array(ls),np.array(lp),np.array(lq),np.array(lm),np.array(tp),cash,btc

DEFAULTS=dict(share=.3,conf_n=5,size_core=True,size_sleeve=True,exec_on=True,fm=.0005,ft=.001,slip=.0005,delta=.001,W=12,tf='4h',H=6,th=.55,reg=.75,start='2012-01-01',capital=1000.,floor=0.,crash=None,E_override=None)
# 'core' is the version that survived the re-test; 'all' applies every audit recommendation (sleeve, band sizing, limit orders).
PROFILES={'core':dict(share=0,size_core=False,exec_on=False),'all':{}}
def simulate(I,**kw):
    p={**DEFAULTS,**kw};idx=I['idx'];dt=I['dt'];b=I['b5'];E0=I['E0'];Reg=confirm(E0,p['conf_n'])
    Es=((E0*I['size'])*4).round()/4 if p['size_core'] else E0
    Ec=confirm(Es,p['conf_n'])
    if p['floor']>0: Ec=np.maximum(Ec,p['floor']).where(Ec.notna())
    if p['crash'] is not None: Ec=p['crash'](Ec,I)
    if p['E_override'] is not None: Ec=p['E_override'](Ec,I)
    ts=pd.Timestamp(p['start'],tz='UTC');Ec=Ec.copy();Ec[Ec.index<ts]=np.nan
    E5=pd.Series(Ec.values,index=dt).reindex(b.index,method='ffill').values;s=int(np.searchsorted(b.index,ts));n=len(b)
    decide=np.zeros(n,bool);sig=np.zeros(n,bool);sz=np.ones(n);sl0=int(np.searchsorted(b.index,pd.Timestamp('2015-01-01',tz='UTC')))
    P_=I['P'].get((p['tf'],p['H']));st={}
    if P_ is not None and p['share']>0:
        loc=b.index.get_indexer(P_.index);ok=(loc>=0)&(loc<n-1);L_=loc[ok]+1;Pv=P_.values[ok];R_=pd.Series(Reg.values,index=dt).reindex(P_.index,method='ffill').values[ok];S_=pd.Series(I['size'].values,index=dt).reindex(P_.index,method='ffill').fillna(1).values[ok]
        decide[L_]=True;good=(Pv>=p['th'])&(R_>=p['reg']);sig[L_]=good
        sz[L_]=S_ if p['size_sleeve'] else 1.0
        mk=(L_>=s)&(L_>=sl0)
        st=dict(dec=int(mk.sum()),reg_off=int((mk&~(R_>=p['reg'])).sum()),p_low=int((mk&(R_>=p['reg'])&~(Pv>=p['th'])).sum()),signal=int((mk&good).sum()))
    W_=p['W'] if p['exec_on'] else 0
    r=engine(b.high.values,b.low.values,b.close.values,b.volume.values,I['Vd'],E5,I['newday'],decide,sig,sz,I['quarter'],I['day'],s,n,len(idx),float(p['capital']),float(p['share']),sl0,p['fm'],p['ft'],p['slip'],p['delta'],int(W_),.0005,.1,.1,int(p['H']))
    eq,xp,fees,lt,lw,ls,lp,lq,lm,tp,cash,btc=r
    q=pd.Series(eq,index=idx).dropna();x=pd.Series(xp,index=idx);L=pd.DataFrame({'time':b.index[lt.astype(int)] if len(lt) else pd.DatetimeIndex([],tz='UTC'),'track':np.where(lw==0,'CORE','SLEEVE'),'side':np.where(ls>0,'BUY','SELL'),'price':lp,'btc':lq,'maker':lm});L['usd']=L.price*L.btc
    L=L.sort_values(['time','track','side','price','btc'],kind='mergesort').reset_index(drop=True)
    return dict(eq=q,x=x,fees=pd.Series(fees,index=idx),L=L,tp=tp,cash=cash.copy(),btc=btc.copy(),sl=st,E=Ec,close=float(b.close.iloc[-1]),s=s,first=float(b.close.iloc[s]))

def stats(q):
    r=q.pct_change().dropna();y=max(len(r),1)/365
    return dict(final=round(float(q.iloc[-1]),2),multiple=round(float(q.iloc[-1]/q.iloc[0]),2),cagr_pct=round(((q.iloc[-1]/q.iloc[0])**(1/y)-1)*100,1),max_dd_pct=round(float((q/q.cummax()-1).min())*100,1),sharpe=round(float(r.mean()/r.std()*np.sqrt(365)),2) if len(r)>2 and r.std()>0 else None)

def main():
    ap=argparse.ArgumentParser()
    for k,d in [('--hist',None),('--latest',None),('--coinmetrics',None),('--out','.'),('--cut',None),('--start','2012-01-01'),('--tag','')]: ap.add_argument(k,default=d)
    ap.add_argument('--capital',type=float,default=1000.);ap.add_argument('--profile',default='core',choices=['core','all'])
    a=ap.parse_args();I=build(a.hist,a.latest,a.coinmetrics,a.cut);r=simulate(I,start=a.start,capital=a.capital,**PROFILES[a.profile])
    r['L'].to_csv(f'{a.out}/ledger{a.tag}.csv',index=False);pd.DataFrame({'bot':r['eq'],'btc_share':r['x'].reindex(r['eq'].index)}).to_csv(f'{a.out}/equity{a.tag}.csv')
    last=r['close'];S={'first':str(r['eq'].index[0].date()),'bot':stats(r['eq']) if len(r['eq'])>1 else {'final':float(r['eq'].iloc[-1])},'actions':len(r['L']),'value_now':round(float(r['cash'].sum()+r['btc'].sum()*last),2),'cash':round(float(r['cash'].sum()),2),'btc':round(float(r['btc'].sum()),6),'core_btc':round(float(r['btc'][0]),6),'sleeve_btc':round(float(r['btc'][1]),6),'core_target':None if r['E'].dropna().empty else float(r['E'].dropna().iloc[-1]),'last_price':last,'sleeve':r['sl'],'sleeve_trades':len(r['tp'])}
    json.dump(S,open(f'{a.out}/summary{a.tag}.json','w'),indent=1,default=str);print(json.dumps(S,default=str))
if __name__=='__main__': main()
