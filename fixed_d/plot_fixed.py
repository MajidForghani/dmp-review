"""Reproduce the fixed-demand performance profile from the paired medians."""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, PercentFormatter
import numpy as np
root=Path(__file__).resolve().parent
df=pd.read_csv(root/'fixed_d_medians.csv',float_precision='round_trip').set_index('case')
ratio=df.div(df.min(axis=1),axis=0)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'pdf.fonttype':42})
fig,ax=plt.subplots(figsize=(7.5,4.5))
fig.subplots_adjust(left=.105,bottom=.155,right=.97,top=.815)
styles=[('#174a82','-'),('#bd4c00',(0,(5,1.6))),('#00816c',(0,(3,1,1,1))),('#773d91',(0,(1,1.3))),('#373f49',(0,(7,1.3,1,1.3,1,1.3)))]
for name,(color,ls) in zip(df.columns,styles):
 v,c=np.unique(ratio[name].to_numpy(),return_counts=True)
 ax.step(np.r_[v,2e5],np.r_[np.cumsum(c)/len(df),1],where='post',lw=1.8,color=color,ls=ls,label=name,clip_on=False)
ax.set_xscale('log')
ax.set(xlim=(1,2e5),ylim=(0,1.015),xlabel='Time relative to the fastest method on the same case ($\\tau$)',ylabel='Share of the 94 cases')
ax.xaxis.set_major_locator(FixedLocator([1,2,5,10,100,1000,10000,100000]))
ax.xaxis.set_major_formatter(FuncFormatter(lambda v,p:f'{v:,.0f}'))
ax.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
ax.minorticks_off()
ax.grid(color='#dadee5',lw=.65)
ax.set_axisbelow(True)
ax.spines[['right','top']].set_visible(False)
ax.legend(ncol=3,loc='lower center',bbox_to_anchor=(.5,1.02),frameon=False,fontsize=9.5,columnspacing=1.45)
fig.savefig(root/'fixed_d_profile_v2.pdf',metadata={'CreationDate':None})
