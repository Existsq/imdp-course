"""Иллюстрации для записки. Требуются matplotlib и pandas."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

root=Path(__file__).resolve().parent
r=root/'results'; out=root/'figures';out.mkdir(exist_ok=True)
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':False})
blue,orange,green='#205a77','#b3542f','#317361'
def save(fig,name):
    fig.tight_layout();fig.savefig(out/(name+'.png'),dpi=170,bbox_inches='tight');plt.close(fig)

fig,ax=plt.subplots(figsize=(8,4))
ang=np.linspace(0,2*np.pi,320)
ax.plot(2.6*np.cos(ang),1.37*np.sin(ang),color=blue,lw=3)
for j,pos in enumerate([0,3.5,7,10.5,14,17.5]):
    a=pos/20*2*np.pi-np.pi/2
    x,y=2.6*np.cos(a),1.37*np.sin(a)
    ax.text(x,y,'Загрузка / выгрузка' if not j else f'Бокс {j}',ha='center',va='center',
            bbox=dict(boxstyle='round,pad=.4',fc='white',ec=blue),fontsize=10)
ax.annotate('',xy=(-2.58,-.16),xytext=(-2.58,.2),arrowprops=dict(arrowstyle='-|>',lw=2,color=orange))
ax.text(0,.14,'20 м  ·  48 мест',ha='center',fontsize=15,color=blue)
ax.text(0,-.17,'0,25 м/с  ·  оборот 80 с',ha='center')
ax.set(xlim=(-3.5,3.5),ylim=(-1.8,1.8));ax.axis('off');save(fig,'ring')

fig,ax=plt.subplots(figsize=(8.5,3.0))
nodes=[(.12,.75,'Поступление\nи подготовка'),(.45,.75,'Очередь проб →\nзагрузчик'),(.80,.75,'Свободное место\nна кольце'),(.80,.23,'Сканирование\nу целевого бокса'),(.45,.23,'Очередь ≤ 3 →\nтестер → контроль'),(.12,.23,'Последний тест →\nзона выгрузки')]
for x,y,s in nodes:
    ax.add_patch(FancyBboxPatch((x-.12,y-.12),.24,.24,boxstyle='round,pad=.012',fc='#edf4f6',ec=blue))
    ax.text(x,y,s,ha='center',va='center',fontsize=9)
for a,b in [((.25,.75),(.32,.75)),((.58,.75),(.67,.75)),((.8,.61),(.8,.37)),((.67,.23),(.58,.23)),((.32,.23),(.25,.23))]:
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=12,color=blue))
ax.annotate('повтор или следующий бокс',xy=(.73,.60),xytext=(.39,.45),fontsize=8,color=orange,arrowprops=dict(arrowstyle='->',color=orange))
ax.set(xlim=(-.05,1),ylim=(0,1));ax.axis('off');save(fig,'logic')

d=pd.read_csv(r/'screen_one_summary.csv',dtype={'config':str})
fig,ax=plt.subplots(figsize=(7.4,3.3))
for cfg,color in [('12233',green),('23333',orange),('33333',blue)]:
    g=d[d.config==cfg];ax.plot(g.holders,g.ontime,label='–'.join(cfg),color=color,lw=2)
ax.set(xlabel='Держателей на кольце, шт.',ylabel='Результат за час, %',ylim=(0,105))
ax.legend(ncol=3,loc='upper left');ax.grid(axis='y',alpha=.2);save(fig,'holders')

trace=pd.read_csv(r/'trace_one.csv');trace['hour']=(trace.arrival_min//60).astype(int)%24
g=trace.groupby('hour').turnaround_min
fig,ax=plt.subplots(figsize=(7.4,3.3))
ax.plot(g.median().index+1,g.median(),label='Медиана',color=blue,lw=2)
ax.plot(g.quantile(.9).index+1,g.quantile(.9),label='90-й процентиль',color=orange,lw=2)
ax.axhline(60,ls='--',color=green,label='Срок 60 мин')
ax.set(xlabel='Час поступления (1–24)',ylabel='От поступления до выдачи, мин',xticks=[1,4,8,12,16,20,24]);ax.legend(ncol=3,fontsize=8);save(fig,'hour')

c=pd.read_csv(r/'capacity.csv')
g=c.groupby('demand').ontime.agg(['mean','std'])
fig,ax=plt.subplots(figsize=(7.4,3.4))
ax.errorbar(200*g.index,g['mean'],yerr=2.045*g['std']/np.sqrt(30),fmt='o-',color=blue,capsize=3)
ax.set(xlabel='Наибольшая интенсивность профиля, проб/ч',ylabel='Выдано за 60 минут, %',ylim=(-3,104))
ax.grid(axis='y',alpha=.2);save(fig,'capacity')
