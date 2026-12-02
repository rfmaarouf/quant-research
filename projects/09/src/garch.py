"""GARCH(1,1) expanding-window volatility forecasts versus historical volatility."""
import numpy as np
import pandas as pd
import yfinance as yf
from arch import arch_model
import matplotlib.pyplot as plt
from pathlib import Path

def forecast(returns, min_train=500, window=20, refit=20):
    r=returns.dropna()*100
    rows=[]
    params=None
    for i in range(min_train,len(r)):
        history=r.iloc[:i]
        if params is None or (i-min_train)%refit==0:
            fit=arch_model(history,mean='Zero',vol='GARCH',p=1,q=1,dist='normal').fit(disp='off')
            if fit.convergence_flag != 0: raise RuntimeError('GARCH fit failed')
            params=fit.params
            variance=float(fit.forecast(horizon=1,reindex=False).variance.iloc[-1,0])
        else:
            variance=params['omega']+params['alpha[1]']*r.iloc[i-1]**2+params['beta[1]']*variance
        rows.append((r.index[i],r.iloc[i]**2,max(variance,1e-10),max(float(history.iloc[-window:].pow(2).mean()),1e-10)))
    return pd.DataFrame(rows,columns=['date','realized','garch','historical']).set_index('date')

def qlike(actual,pred):
    return np.mean(np.log(pred)+actual/pred)

if __name__=='__main__':
    price=yf.download('SPY',start='2018-01-01',end='2026-11-01',auto_adjust=True,progress=False)['Close'].squeeze()
    out=forecast(np.log(price).diff())
    for name in ['garch','historical']:
        print(name,'QLIKE',qlike(out.realized,out[name]),'MSE',np.mean((out.realized-out[name])**2))
    dest=Path(__file__).resolve().parents[1]/'figures'; dest.mkdir(exist_ok=True)
    out.to_csv(dest/'results.csv')
    (np.sqrt(out[['garch','historical']])*np.sqrt(252)).plot(ylabel='Annualized volatility (%)')
    plt.tight_layout(); plt.savefig(dest/'volatility.png')
