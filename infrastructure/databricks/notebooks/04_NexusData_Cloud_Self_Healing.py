# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
import json, time, random, hashlib
from collections import Counter
from pyspark.sql import functions as F
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_recall_fscore_support

BASE = '/Volumes/workspace/nexusdata_raw/source_files/'
B = 'workspace.nexusdata_bronze.transactions'
S = 'workspace.nexusdata_silver.transactions'
Q = 'workspace.nexusdata_quarantine.transactions'
R = 'workspace.nexusdata_recovery.recovery_sandbox'
M = 'workspace.nexusdata_monitoring.'
started = time.perf_counter()
def canonical(e):
    return json.dumps(e, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
def identity(e):
    return (e['source'], e['source_sheet'], e['source_row'])
def payloads(table):
    return [json.loads(r.raw_payload) for r in spark.table(table).select('raw_payload').collect()]
def version(table):
    return spark.sql('DESCRIBE HISTORY '+table+' LIMIT 1').first()['version']
protected = [B,S,Q] + ['workspace.nexusdata_gold.'+r.tableName for r in spark.sql('SHOW TABLES IN workspace.nexusdata_gold').collect() if not r.isTemporary]
versions = {t:version(t) for t in protected}
trusted = [json.loads(r.value) for r in spark.read.text(BASE+'transaction_events.jsonl').collect()]
index = {identity(e):e for e in trusted}
assert len(trusted)==len(index)==10000
assert len({e['event_id'] for e in trusted})==10000
expected = Counter(map(canonical,trusted))
clean = payloads(S)
assert Counter(map(canonical,clean))==expected
assert spark.table(B).count()==10600
assert spark.table(Q).count()==600

# COMMAND ----------

# Quality metrics and observed incidents
q = spark.table(Q)
flags = {'missing_invoice_id':'MISSING_INVOICE_ID','invalid_quantity':'INVALID_QUANTITY','invalid_price':'INVALID_PRICE','invalid_timestamp':'INVALID_TIMESTAMP','invalid_schema_version':'SCHEMA_MISMATCH','invalid_event_id':'INVALID_EVENT_ID'}
counts = {issue:q.filter(F.col(flag)).count() for flag,issue in flags.items()}
counts['DUPLICATE_EVENT']=q.filter("quarantine_reason = 'DUPLICATE_EVENT'").count()
invalid = q.filter("quarantine_reason = 'VALIDATION_ERROR'").count()
assert invalid==500 and counts['DUPLICATE_EVENT']==100
validity=100*(1-invalid/10600)
uniqueness=100*(1-counts['DUPLICATE_EVENT']/10600)
# Cloud-specific score, not the local four-component score.
quality=(validity+uniqueness)/2
spark.createDataFrame([(10600,invalid,counts['DUPLICATE_EVENT'],validity,uniqueness,quality)],'input_records long, invalid_records long, duplicates long, validity double, uniqueness double, quality_score double').write.format('delta').mode('overwrite').saveAsTable(M+'quality_summary')
incidents=[(k,v,'Observed rule violation; upstream cause requires investigation') for k,v in counts.items() if v]
spark.createDataFrame(incidents,'issue string, affected_records long, root_cause_hypothesis string').write.format('delta').mode('overwrite').saveAsTable(M+'incidents')
print('Quality score:',quality)
display(spark.table(M+'incidents'))

# COMMAND ----------

# Chronological holdout and synthetic anomaly evaluation
ordered=sorted(clean,key=lambda e:(e['transaction_time'],e['event_id']))
train,test=ordered[:7000],ordered[7000:]
def features(events):
    return np.array([[np.log1p(abs(float(e['quantity']))),np.log1p(abs(float(e['unit_price']))),np.log1p(abs(float(e['quantity'])*float(e['unit_price']))),float(float(e['quantity'])<0)] for e in events])
x=features(train)
model=IsolationForest(n_estimators=150,contamination=.03,random_state=42,n_jobs=1).fit(x)
median=np.median(x,axis=0)
mad=np.median(abs(x-median),axis=0)
mask=mad>0
def scores(events):
    a=features(events)
    z=np.max(abs(.6745*(a[:,mask]-median[mask])/mad[mask]),axis=1) if mask.any() else np.zeros(len(a))
    return -model.decision_function(a),z
iso,z=scores(test)
rows=[(e['event_id'],float(i),float(j),bool(i>0),bool(j>3.5)) for e,i,j in zip(test,iso,z)]
spark.createDataFrame(rows,'event_id string, isolation_score double, modified_z double, ml_flag boolean, statistical_flag boolean').write.format('delta').mode('overwrite').saveAsTable(M+'anomaly_scores')
synthetic=[]
for e in random.Random(42).sample(test,100):
    a=dict(e); a['quantity']=str(max(1,abs(int(e['quantity'])))*1000); a['unit_price']=str(max(1,abs(float(e['unit_price'])))*100); synthetic.append(a)
i,j=scores(test+synthetic)
y=[0]*len(test)+[1]*len(synthetic)
metrics=[]
for name,pred in [('IsolationForest',i>0),('ModifiedZ',j>3.5)]:
    p,r,f,_=precision_recall_fscore_support(y,pred,average='binary',zero_division=0)
    metrics.append((name,float(p),float(r),float(f)))
spark.createDataFrame(metrics,'detector string, precision double, recall double, f1 double').write.format('delta').mode('overwrite').saveAsTable(M+'anomaly_evaluation')
display(spark.table(M+'anomaly_evaluation'))

# COMMAND ----------

# Recover only known faults with exact trusted-source reconciliation.
repair_fields={'MISSING_INVOICE_ID':'invoice_id','INVALID_QUANTITY':'quantity','INVALID_PRICE':'unit_price','INVALID_TIMESTAMP':'transaction_time','SCHEMA_MISMATCH':'schema_version'}
audit=[]
repaired=[]
for row in q.collect():
    e=json.loads(row.raw_payload)
    ref=index.get(identity(e))
    issues=[issue for flag,issue in flags.items() if row[flag]]
    status='UNRESOLVED'
    if ref is not None and row.quarantine_reason=='DUPLICATE_EVENT' and not issues and canonical(e)==canonical(ref):
        status='DUPLICATE_SUPPRESSED'
    elif ref is not None and row.quarantine_reason=='VALIDATION_ERROR' and len(issues)==1 and issues[0] in repair_fields:
        field=repair_fields[issues[0]]
        candidate=dict(e)
        candidate[field]=ref[field]
        candidate['event_id']=ref['event_id']
        if canonical(candidate)==canonical(ref):
            status='REPAIRED'
            repaired.append(candidate)
    audit.append((str(e.get('event_id')),ref['event_id'] if ref else None,','.join(issues) or row.quarantine_reason,status,hashlib.sha256(canonical(e).encode()).hexdigest()))
spark.createDataFrame(audit,'input_event_id string, canonical_event_id string, issue string, status string, input_hash string').write.format('delta').mode('overwrite').saveAsTable(M+'recovery_audit')
results=Counter(a[3] for a in audit)
assert results['REPAIRED']==500 and results['DUPLICATE_SUPPRESSED']==100 and results['UNRESOLVED']==0
print('Recovery decisions:',dict(results))

# COMMAND ----------

# Isolated recovery sandbox; never delete from Silver.
spark.sql('CREATE OR REPLACE TABLE '+R+' USING DELTA AS SELECT event_id, raw_payload FROM '+S)
def reconcile():
    return Counter(map(canonical,payloads(R)))==expected and spark.table(R).select('event_id').distinct().count()==10000
def stage(events):
    spark.createDataFrame([(e['event_id'],canonical(e)) for e in events],'event_id string, raw_payload string').createOrReplaceTempView('nexus_replay')
def merge():
    spark.sql('MERGE INTO '+R+' t USING nexus_replay s ON t.event_id=s.event_id WHEN NOT MATCHED THEN INSERT (event_id,raw_payload) VALUES (s.event_id,s.raw_payload)')
assert reconcile()
stage(repaired); merge(); assert reconcile()
ids=random.Random(42).sample(sorted(e['event_id'] for e in trusted),100)
# IDs are SHA-256 hex strings from the controlled source.
assert all(len(i)==64 and all(c in '0123456789abcdef' for c in i) for i in ids)
spark.sql('DELETE FROM '+R+' WHERE event_id IN ('+','.join("'"+i+"'" for i in ids)+')')
after_failure=spark.table(R).count()
assert after_failure==9900
start=time.perf_counter()
current={e['event_id'] for e in payloads(R)}
missing=[e for e in trusted if e['event_id'] not in current]
assert len(missing)==100
stage(missing); merge()
assert reconcile()
seconds=time.perf_counter()-start
merge(); assert reconcile()
assert versions=={t:version(t) for t in protected}
spark.createDataFrame([(500,100,0,after_failure,10000,seconds,100/seconds,True)],'repaired long, duplicates_suppressed long, unresolved long, after_failure long, after_recovery long, recovery_seconds double, records_per_second double, protected_tables_unchanged boolean').write.format('delta').mode('overwrite').saveAsTable(M+'recovery_summary')
display(spark.table(M+'recovery_summary'))
print('SUCCESS: CLOUD SELF-HEALING VERIFIED')
print('Elapsed seconds:',round(time.perf_counter()-started,2))
