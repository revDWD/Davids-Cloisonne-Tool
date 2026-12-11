import pandas as pd,numpy as np
df=pd.read_csv('merged.csv')
df['works']=(df.verdict=='works').astype(int);df['fails_v']=(df.verdict=='fails').astype(int)
df['exact']=(df.blind_subj_class=='exact').astype(int);df['wrong']=(df.blind_subj_class=='wrong').astype(int)
df['band_pass']=(df.build_band=='pass').astype(int);df['band_fail']=(df.build_band=='fail').astype(int)
df['frac_bin']=pd.cut(df.subject_frac,[0,0.15,0.3,0.5,1.01],labels=['<=.15','.15-.3','.3-.5','>.5'])
df['subj_good']=df.subj_quality
def tab(by,d=None):
    d=df if d is None else d
    g=d.groupby(by,observed=True)
    t=g.agg(n_plates=('id','size'),n_pics=('id','nunique'),appeal=('appeal_adj','mean'),appeal_ge4=('appeal_ge4','mean'),recog=('recog_judged','mean'),
       blind_exact=('exact','mean'),blind_wrong=('wrong','mean'),works=('works','mean'),fails=('fails_v','mean'),clip_top1=('clip_top1_ok','mean'),
       band_pass=('band_pass','mean'),band_fail=('band_fail','mean')).round(2)
    t['small']=np.where(t.n_pics<4,'n<4','')
    return t.reset_index()
if __name__=='__main__':
    pd.set_option('display.width',250,'display.max_rows',500)
    for c in ['group','kind','family','medium','real_gen','pose','background','contrast','frac_bin','count','occlusion','subj_quality','style','habitat']:
        print('==',c);print(tab(c).to_string(index=False))
