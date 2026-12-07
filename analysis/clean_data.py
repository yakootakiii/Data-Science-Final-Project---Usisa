import csv, io, zipfile, re, sys
from pathlib import Path
import pandas as pd
source=Path(sys.argv[1]) if len(sys.argv)>1 else Path('archive (5).zip')
out=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).parent
out.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(source) as z:
    raw=z.read('text-messages.csv').decode('utf-8-sig')
r=csv.reader(io.StringIO(raw)); header=next(r)
valid=[]; rejected=[]; seen=set(); duplicates=[]
for row in r:
    if len(row)!=5:
        rejected.append([r.line_num,'ambiguous category / unexpected field count',repr(row)])
    elif tuple(row) in seen:
        duplicates.append([r.line_num,'exact duplicate'])
    else:
        seen.add(tuple(row)); valid.append(row)
df=pd.DataFrame(valid,columns=[c.replace('-','_') for c in header])
df['category']=df.category.str.strip().str.lower()
for c in ['date_received','date_read']:
    df[c]=pd.to_datetime(df[c],format='%Y-%m-%d %H:%M:%S',errors='raise')
assert df.date_received.notna().all()
assert not (df.date_read<df.date_received).any()
assert df.category.isin(['spam','ads','notifs','otp','gov']).all()
assert df.text.str.strip().ne('').all()
df['has_redaction']=df.text.str.contains('REDACTED',case=False,regex=False)
# Preserve original message contents; do not reconstruct redactions.
df.to_csv(out/'cleaned_dataset.csv',index=False)
df.loc[~df.has_redaction].to_csv(out/'unredacted_subset.csv',index=False)
pd.DataFrame(rejected,columns=['source_end_line','reason','original_fields']).to_csv(out/'quarantined_records.csv',index=False)
pd.DataFrame(duplicates,columns=['source_end_line','reason']).to_csv(out/'duplicate_log.csv',index=False)
summary=[('original_records',len(valid)+len(rejected)+len(duplicates)),('quarantined',len(rejected)),('exact_duplicates_removed',len(duplicates)),('retained_records',len(df)),('missing_date_read',int(df.date_read.isna().sum())),('redaction_marker_present',int(df.has_redaction.sum())),('no_redaction_marker',int((~df.has_redaction).sum()))]
pd.DataFrame(summary,columns=['metric','count']).to_csv(out/'cleaning_summary.csv',index=False)
print(summary)
