import pandas as pd,numpy as np,json
from load import *
import judge
B='/tmp/claude-0/s/847422254891/scratchpad/dct/phase4/'
man=json.load(open(B+'testset/manifest.json'))
rows=[]
for x in man:
    a=x['attributes'];rows.append(dict(id=x['id'],group=x['group'],category=x['category'],kind=x['kind'],family=x['family'],medium=x['medium'],
      real_gen='generated' if x['medium']=='generated' else 'real',habitat=x['habitat'],pose=a['pose'],subject_frac=a['subject_frac'],
      background=a['background'],contrast=a['contrast'],count=a['count'],occlusion=a['occlusion'],width=x['width'],height=x['height']))
pic=pd.DataFrame(rows)
q=[]
for i in pic.id:
    m=json.load(open(B+f'subjects/{i}/meta.json'));q.append(dict(id=i,subj_quality=m['quality'],subj_reason=m['quality_reason'],picture_covered=m.get('picture_covered'),n_clicks=len(m['maker_inputs_used'].get('clicks',[])),used_box=m['maker_inputs_used'].get('box')))
pic=pic.merge(pd.DataFrame(q),on='id')
plates=pd.DataFrame([(i,s) for i in pic.id for s in['minimalist','japanese','nouveau']],columns=['id','style'])
df=plates.merge(pic,on='id')
# recog
r=pd.read_csv(B+'eval/measured/recog.csv')
src=r[r['style']=='source'].set_index('id')
pl=r[r['style']!='source'][['id','style','rank','prob','top1','group_ok']].rename(columns={'rank':'clip_rank','prob':'clip_prob','top1':'clip_top1','group_ok':'clip_group_ok'})
df=df.merge(pl,on=['id','style'])
df['src_clip_rank']=df.id.map(src['rank']);df['src_clip_prob']=df.id.map(src['prob'])
df['clip_top1_ok']=(df.clip_rank==1).astype(int);df['clip_top3_ok']=(df.clip_rank<=3).astype(int)
bd=pd.read_csv(B+'eval/measured/build.csv').drop(columns=['source_of_numbers','missing'])
df=df.merge(bd,on=['id','style'],how='left').rename(columns={'band':'build_band','band_reason':'build_reason'})
ds=pd.read_csv(B+'eval/measured/distinct.csv')[['id','style','mean_pairwise_cos','ok_A','ok_B']].rename(columns={'ok_A':'clip_style_ok_A','ok_B':'clip_style_ok_B'})
df=df.merge(ds,on=['id','style'])
# sighted with anchor offset correction
S=sighted();anc=['hawk_flat','moose_vintage','flowers_flat']
off={}
for c in['appeal','recog','designed','style_fit']:
    am=S[S.id.isin(anc)].groupby('rev')[c].mean();off[c]=(am-am.mean())
    S[c+'_adj']=S[c]-S.rev.map(off[c])
json.dump({c:off[c].round(3).to_dict() for c in off},open('reviewer_offsets.json','w'),indent=1)
S['ntag']=S.tags.fillna('').map(lambda t:len([z for z in t.split(';') if z]))
agg=S.groupby(['id','style']).agg(appeal=('appeal','mean'),appeal_adj=('appeal_adj','mean'),recog_judged=('recog','mean'),recog_adj=('recog_adj','mean'),
   style_fit=('style_fit','mean'),designed=('designed','mean'),n_reviewers=('rev','count'),
   tags=('tags',lambda t:';'.join(sorted(set(z for x in t.fillna('') for z in x.split(';') if z)))),note=('note','first'),rev=('rev','first')).reset_index()
df=df.merge(agg,on=['id','style'])
# blind
bs=judge.b.groupby(['id','style']).agg(blind_subj_score=('subj_score','mean'),blind_style_ok=('style_ok','mean'),blind_guess=('subject_guess','first'),blind_conf=('confidence','mean')).reset_index()
df=df.merge(bs,on=['id','style'])
df['blind_subj_class']=pd.cut(df.blind_subj_score,[-1,0.49,1.49,2.01],labels=['wrong','broad_kind','exact'])
# picture verdicts
P=pictures()
def maj(s):return s.value_counts().index[0]
pv=P.groupby('id').agg(verdict=('verdict',maj),best_style=('best_style',maj),decided_by=('decided_by',maj),verdict_note=('note','first')).reset_index()
df=df.merge(pv,on='id')
df['verdict_num']=df.verdict.map({'works':2,'partly':1,'fails':0})
df['is_best_style']=(df['style']==df.best_style).astype(int)
df['appeal_ge4']=(df.appeal_adj>=3.75).astype(int)
df['appeal_le2']=(df.appeal_adj<=2.25).astype(int)
df.to_csv('merged.csv',index=False)
print(df.shape);print(df.isna().sum()[lambda x:x>0])
