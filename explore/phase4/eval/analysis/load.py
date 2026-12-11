import csv,pandas as pd
B='/tmp/claude-0/s/847422254891/scratchpad/dct/phase4/eval/reviews/'
def rd(path,n):
    rows=list(csv.reader(open(path)));h=rows[0]
    out=[x[:n-1]+[','.join(x[n-1:])] for x in rows[1:]]
    return pd.DataFrame(out,columns=h)
def sighted():
    S=[]
    for r in ['R1','R2','R3','R4']:
        d=rd(B+f'{r}_sighted.csv',8);d['rev']=r;S.append(d)
    S=pd.concat(S,ignore_index=True)
    for c in ['recog','appeal','style_fit','designed']:S[c]=S[c].astype(int)
    return S
def pictures():
    P=[]
    for r in ['R1','R2','R3','R4']:
        d=rd(B+f'{r}_pictures.csv',5);d['rev']=r;P.append(d)
    return pd.concat(P,ignore_index=True)
