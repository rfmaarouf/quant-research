"""Pairs trading baseline. Run with Python, numpy, pandas, yfinance, statsmodels, matplotlib."""
import numpy as np
import pandas as pd
import yfinance as yf
from statsmodels.tsa.stattools import coint
import matplotlib.pyplot as plt
from pathlib import Path

def backtest(prices, split=0.6, window=60, entry=2., exit=0.5, cost=0.0005):
    x,y=np.log(prices.iloc[:,0]),np.log(prices.iloc[:,1])
    n=int(len(x)*split)
    beta,alpha=np.polyfit(x.iloc[:n],y.iloc[:n],1)
    spread=y-alpha-beta*x
    mean=spread.rolling(window).mean().shift(1)
    std=spread.rolling(window).std().shift(1)
    z=(spread-mean)/std.replace(0,np.nan)
    pos=0
    signals=[]
    for i,v in enumerate(z):
        if i<n or not np.isfinite(v): pos=0
        elif abs(v)<=exit: pos=0
        elif pos==0 and v>entry: pos=-1
        elif pos==0 and v<-entry: pos=1
        signals.append(pos)
    # Signal at close t, execute at close t+1, earn subsequent return.
    held=pd.Series(signals,index=prices.index).shift(2).fillna(0)
    weights=pd.concat([-beta*held,held],axis=1)/(1+abs(beta))
    weights.columns=prices.columns
    turnover=weights.diff().abs().sum(axis=1)
    net=(weights*prices.pct_change()).sum(axis=1)-cost*turnover
    out=pd.DataFrame({'z':z,'position':held,'net':net}).iloc[n:].copy()
    out['equity']=(1+out.net).cumprod()
    out['drawdown']=out.equity/out.equity.cummax().clip(lower=1)-1
    return out, beta, coint(y.iloc[:n],x.iloc[:n])[1]

if __name__=='__main__':
    prices=yf.download(['XOM','CVX'],start='2018-01-01',end='2026-11-01',auto_adjust=True,progress=False)['Close'][['XOM','CVX']].dropna()
    out,beta,p=backtest(prices)
    print('beta',beta,'training cointegration p',p)
    print('return',out.equity.iloc[-1]-1,'Sharpe',np.sqrt(252)*out.net.mean()/out.net.std(),'max drawdown',out.drawdown.min())
    dest=Path(__file__).resolve().parents[1]/'figures'; dest.mkdir(exist_ok=True)
    out.to_csv(dest/'results.csv')
    out[['equity']].plot(); plt.tight_layout(); plt.savefig(dest/'equity.png')
