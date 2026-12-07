import pandas as pd, numpy as np, matplotlib.pyplot as plt, sys
from pathlib import Path
p=Path(sys.argv[1]); out=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).parent; out.mkdir(exist_ok=True,parents=True)
d=pd.read_csv(p); e=d[d.text_eligible].copy(); s=d[d.is_spam]; flags=[c for c in d if c.startswith('has_') and c not in ['has_redaction','has_read_timestamp']]; tables={}
def save(n,t):
 tables[n]=t; t.to_csv(out/(n+'.csv')); print('\n',n,'\n',t.to_string())
def plot(n,t,kind='bar',ylabel='Messages'):
 ax=t.plot(kind=kind,figsize=(10,5)); ax.set_ylabel(ylabel); ax.set_title(n.replace('_',' ').title()); plt.tight_layout(); plt.savefig(out/(n+'.png'),dpi=150); plt.close()
cat=d.groupby('category').agg(records=('record_id','size'),eligible=('text_eligible','sum')); cat['share_pct']=100*cat.records/len(d); cat['eligible_pct']=100*cat.eligible/cat.records; save('categories',cat); plot('categories',cat.records)
y=d.groupby('year').is_spam.agg(['size','sum']).rename(columns={'size':'records','sum':'spam'}); y['spam_pct']=100*y.spam/y.records; save('yearly',y); plot('yearly_spam',y.spam_pct,ylabel='Percent of recorded messages')
m=d.groupby('month').is_spam.agg(['size','sum']).rename(columns={'size':'records','sum':'spam'}); m['spam_pct']=100*m.spam/m.records; save('monthly',m); plot('monthly_spam',m.spam,'line'); plot('monthly_share',m.spam_pct,'line','Percent of recorded messages')
for c in ['weekday','hour','time_band','sender_type']:
 t=d.groupby(c).is_spam.agg(['size','sum']).rename(columns={'size':'records','sum':'spam'}); t['spam_pct']=100*t.spam/t.records; save(c,t); plot(c,t.spam_pct,ylabel='Percent of recorded messages')
h=pd.crosstab(s.weekday_index,s.hour).reindex(index=range(7),columns=range(24),fill_value=0); save('spam_heatmap',h); fig,ax=plt.subplots(figsize=(12,4)); im=ax.imshow(h,aspect='auto'); ax.set_yticks(range(7),['Mon','Tue','Wed','Thu','Fri','Sat','Sun']); ax.set_xticks(range(24)); ax.set_xlabel('Recorded hour (timezone unspecified)'); fig.colorbar(im,ax=ax,label='Spam records'); fig.tight_layout(); fig.savefig(out/'spam_heatmap.png',dpi=150); plt.close(fig)
for c in flags: e[c]=e[c].astype(bool)
counts=e.groupby('category')[flags].sum(); rates=e.groupby('category')[flags].mean()*100; save('indicator_counts',counts); save('indicator_rates',rates); plot('spam_ads_indicators',rates.loc[['spam','ads']].T,ylabel='Percent of eligible records')
for c in ['char_count','word_count','digit_count','exclamation_count','uppercase_ratio','explicit_url_count']:
 t=e.groupby('category')[c].describe(); save(c,t)
fig,ax=plt.subplots(figsize=(8,5)); e.boxplot(column='char_count',by='category',ax=ax,showfliers=False); ax.set_title('Message length (eligible records)'); fig.suptitle(''); ax.set_ylabel('Characters'); fig.tight_layout(); fig.savefig(out/'message_length.png',dpi=150); plt.close(fig)
for c in ['spam','ads']:
 a=e[e.category==c]; co=a[flags].astype(int).T.dot(a[flags].astype(int)); save(c+'_cooccurrence',co); fig,ax=plt.subplots(figsize=(9,7)); im=ax.imshow(co); ax.set_xticks(range(len(flags)),[x[4:] for x in flags],rotation=45,ha='right'); ax.set_yticks(range(len(flags)),[x[4:] for x in flags]); fig.colorbar(im,ax=ax,label='Joint matches'); fig.tight_layout(); fig.savefig(out/(c+'_cooccurrence.png'),dpi=150); plt.close(fig)
t=e.groupby('category').agg(eligible=('record_id','size'),unique_templates=('template_id','nunique')); t['repeated_within_category']=e.groupby('category').template_id.transform('size').groupby(e.category).sum() if False else e.groupby('category').template_id.apply(lambda x:x.duplicated(keep=False).sum()); save('templates',t)
senders=d.groupby('category').sender_group.nunique(); save('sender_counts',senders); save('read_delay',d.groupby('category').read_delay_minutes.describe(percentiles=[.25,.5,.75,.9,.95])); print('date range',d.date_received.min(),d.date_received.max()); print('month peak',m.sort_values('spam',ascending=False).head()); print('spam template max',e[e.category=='spam'].template_id.value_counts().head().tolist()); print('spam hours',s.hour.value_counts().head()); print('spam co', e[e.category=='spam'][flags].astype(int).T.dot(e[e.category=='spam'][flags].astype(int)).to_string())
# Year-stratified sensitivity check for temporal confounding.
a=e[e.category.isin(['spam','ads'])]; by=a.groupby(['year','category'])[flags].agg(['size','sum']); save('year_category_indicators',by)
print('calendar months',d.month.nunique())
