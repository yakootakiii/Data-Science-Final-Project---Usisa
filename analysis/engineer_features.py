import pandas as pd, re, sys, hashlib, unicodedata
from pathlib import Path
src=Path(sys.argv[1]); out=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).parent; out.mkdir(parents=True,exist_ok=True)
d=pd.read_csv(src,keep_default_na=False); d['has_redaction']=d.has_redaction.astype(str).str.lower().eq('true'); t=pd.to_datetime(d.date_received,errors='raise'); r=pd.to_datetime(d.date_read,errors='coerce'); x=d.text.map(lambda s:unicodedata.normalize('NFKC',s)); f=pd.DataFrame(index=d.index); docs=[]
def add(n,v,desc,scope='all records'):
 f[n]=v; docs.append((n,desc,scope,str(f[n].dtype)))
add('record_id',range(1,len(d)+1),'Sequential ID in cleaned file order')
for c in ['date_received','date_read','category','has_redaction']: add(c,d[c], 'Original cleaned '+c)
add('is_spam',d.category.eq('spam'),'Source label is spam, not confirmed fraud')
for n,v,desc in [('year',t.dt.year,'Receipt year'),('month',t.dt.to_period('M').astype(str),'Receipt year-month'),('date',t.dt.strftime('%Y-%m-%d'),'Receipt calendar date'),('weekday',t.dt.day_name(),'Receipt weekday'),('weekday_index',t.dt.dayofweek,'Monday=0'),('hour',t.dt.hour,'Recorded receipt hour; timezone unspecified'),('is_weekend',t.dt.dayofweek.ge(5),'Saturday or Sunday'),('time_band',pd.cut(t.dt.hour,[-1,5,11,17,23],labels=['overnight','morning','afternoon','evening']),'Six-hour receipt interval'),('has_read_timestamp',r.notna(),'Read timestamp present'),('read_delay_minutes',(r-t).dt.total_seconds()/60,'Elapsed minutes; missing if read time absent')]: add(n,v,desc)
add('sender_type',d.sender.map(lambda s:'missing' if not s.strip() else 'numeric_or_masked' if re.fullmatch(r'[+\d\s*Xx().-]+',s) and re.search(r'\d',s) else 'named_or_other'),'Heuristic sender format, not sender authenticity')
add('sender_group',d.sender.map(lambda s:hashlib.sha256(s.encode()).hexdigest()[:20] if s else ''),'Stable hashed sender identifier; pseudonymous, not anonymous')
add('text_eligible',~d.has_redaction,'No detected REDACTED marker')
patterns={
'explicit_url':r'(?i)\b(?:https?\s*:\s*/\s*/|www\s*\.)',
'domain_like':r'(?i)\b[a-z0-9][a-z0-9-]*(?:\s*\.\s*[a-z0-9][a-z0-9-]*)*\s*\.\s*(?:com|net|org|ph|info|xyz|top|site|online|link|cc|io|me|co|gov|edu|ly|app|shop|biz)(?![\w-])',
'money_reference':r'(?i)(?:₱|\b(?:php|usd|pesos?)\b|\bP\s*\d|\b\d[\d,.]*\s*(?:php|pesos?)\b)',
'urgency':r'(?i)\b(?:urgent|immediately|act now|limited time|last chance|today only|expires? (?:today|soon)|asap|agad|ngayon na|huling pagkakataon)\b',
'reward':r'(?i)\b(?:prize|reward|winner|won|claim|cashback|bonus|congratulations|premyo|nanalo|gantimpala|libreng)\b',
'account_security':r'(?i)\b(?:verify|verification|password|account|suspended|blocked|security|otp|pin|login|log in|beripikahin)\b',
'job_offer':r'(?i)\b(?:hiring|job offer|part.time|work from home|daily income|earn money|trabaho|kumikita)\b',
'contact_prompt':r'(?i)\b(?:reply|contact|call|message us|text us|whatsapp|telegram|viber|tumawag|magtext)\b',
'click_prompt':r'(?i)\b(?:click|tap|open the link|visit|i-click|pindutin)\b'}
for n,p in patterns.items():
 v=x.str.contains(p,regex=True); add('visible_'+n,v,'Observed regex match: '+p,'visible text only; absence may reflect redaction'); add('has_'+n,v.astype('boolean').mask(d.has_redaction),'Same indicator, null for redacted messages','text_eligible only')
for n,v,desc in [('char_count',x.str.len(),'NFKC character count'),('word_count',x.str.count(r'\b\w+\b'),'Unicode word token count'),('digit_count',x.str.count(r'\d'),'Digit count'),('exclamation_count',x.str.count('!'),'Exclamation marks'),('uppercase_ratio',x.map(lambda s:sum(c.isupper() for c in s)/max(1,sum(c.isalpha() for c in s))),'Uppercase letters / alphabetic characters'),('explicit_url_count',x.str.count(patterns['explicit_url']),'Count of explicit URL markers, not unique links')]: add(n,v.mask(d.has_redaction),desc,'text_eligible only')
normalized=x.str.lower().str.replace(patterns['explicit_url']+r'\S*',' <url> ',regex=True).str.replace(r'\d+',' <num> ',regex=True).str.replace(r'\s+',' ',regex=True).str.strip()
add('template_id',normalized.map(lambda s:hashlib.sha256(s.encode()).hexdigest()[:20]).mask(d.has_redaction),'Hash of normalized visible text; heuristic template, not campaign ID','text_eligible only')
add('template_frequency',f.template_id.map(f.template_id.value_counts()).astype('Int64'),'Occurrences in eligible subset','text_eligible only')
assert len(f)==8806 and f.is_spam.sum()==830 and f.text_eligible.sum()==1982
assert f.loc[~f.text_eligible,'char_count'].isna().all()
assert (f.read_delay_minutes.dropna()>=0).all()
f.to_csv(out/'engineered_features.csv',index=False); f[f.text_eligible].to_csv(out/'text_features_subset.csv',index=False)
pd.DataFrame(docs,columns=['feature','definition','scope','dtype']).to_csv(out/'feature_dictionary.csv',index=False)
s=f.groupby('category').agg(records=('record_id','size'),eligible=('text_eligible','sum'),read_times=('has_read_timestamp','sum'),visible_url=('visible_explicit_url','sum'),eligible_url=('has_explicit_url','sum'),eligible_domain=('has_domain_like','sum'),median_chars=('char_count','median'),urgency=('has_urgency','sum'),reward=('has_reward','sum'),money=('has_money_reference','sum'))
s.to_csv(out/'feature_summary.csv'); print(f.shape); print(s.to_string()); print('templates',f.template_id.nunique()); print('missing read',f.read_delay_minutes.isna().sum())
