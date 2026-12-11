import pandas as pd,json,re
B='/tmp/claude-0/s/847422254891/scratchpad/dct/phase4/'
m=json.load(open(B+'testset/manifest.json'))
key=json.load(open(B+'eval/_key/blind_key.json'))
M={x['id']:x for x in m}
rows=[]
for r in ['R1','R2','R3','R4']:
    d=pd.read_csv(B+f'eval/reviews/{r}_blind.csv'); d['rev']=r; rows.append(d)
b=pd.concat(rows,ignore_index=True)
b['id']=b.code.map(lambda c:key[c]['id'])
b['style']=[key[c]['panels'][p] for c,p in zip(b.code,b.panel)]
mam='animal|stag|deer|elk|moose|bear|wolf|fox|dog|cat|carnivore|antler|squirrel|otter|seal|leopard|cheetah|wombat|buck|bellowing'
bird='bird|hawk|eagle|owl|heron|wren|cardinal|gull|stork|kingfisher|penguin|falcon|raptor'
plant='flower|leaf|leaves|tree|branch|foliage|plant|blossom|conifer|gourd|pumpkin|bush|trunk|anemone|ranunculus|camellia|fritillary|anthurium|thistle|oak'
land='landscape|hills|mountain|valley|waterfall|wave|river|lake|forest|stream|water'
EX={'deer':'deer|buck|stag','elk':'elk|stag','moose':'moose','fox':'fox','wolf':'wolf','bear':'bear','squirrel':'squirrel','leopard':'leopard',
 'owl':'owl','eagle':'eagle|hawk|bird of prey|falcon','hawk':'hawk|eagle|bird of prey|falcon','heron':'heron','bird':bird,
 'flower':'flower|anemone|camellia|fritillary|anthurium|poppy','leaf':'leaf|leaves','tree':'tree|conifer|canopy','branch':'branch|blossom',
 'mountain':'mountain|hills','forest':'forest|trunk','waterfall':'waterfall','river':'river|stream','prairie':'prairie','landscape':'landscape|wave|hillside|waterfall'}
KIND={'ungulate':mam,'canid':mam,'ursid':mam,'felid':mam,'rodent':mam,'owl':bird,'raptor':bird,'wader':bird,'songbird':bird,'flower':plant,'leaf':plant,'tree':plant,'branch':plant,'landscape':land+'|'+plant}
OV={ # manual overrides (id,guess)->score
 ('illus_songbird_midcentury','a seal or otter'):0,
 ('wolf_vintage','an unidentifiable animal or bird'):0,
 ('eagle_photo','a large bird in flight (heron or gull)'):1,
 ('elk_flat','a bear or a bellowing animal on a log'):1,
 ('elk_flat','a bear or a bellowing animal'):1,
 ('elk_vintage','a single antler'):1,
 ('wolf_photo','bear or dog standing'):1,('wolf_photo','bear or dog standing with sun'):1,
 ('wolf_flat','fox or cat head peeking over ground'):1,
 ('fox_vintage','a bear or wolf walking (badly drawn)'):1,
 ('forest_painting','abstract water or a stream with a bank'):0,
 ('river_painting','a lake among hills landscape'):1,
 ('ink_plum','a blue flower with a branch'):1,
 ('branches_flat','flowers with leaves (blossoms and foliage)'):2,
 ('woodcut_wave','a wave abstracted into blocks'):2,
}
def score(r):
    g=r.subject_guess.lower(); i=r.id; lab=M[i]['label']; cat=M[i]['category']
    for (a,t),v in OV.items():
        if a==i and t.lower()==g: return v
    k=EX.get(lab) or EX.get(cat)
    if i=='woodcut_wave': return 2
    if i in('ink_landscape',) or M[i]['family']=='landscape':
        k=EX.get(cat,'landscape')
    if k and re.search(k,g): return 2
    if re.search(KIND[M[i]['family']],g): return 1
    return 0
b['subj_score']=b.apply(score,axis=1)
b['style_ok']=(b.style_guess.str.lower().str.strip()==b['style']).astype(int)
b.to_csv('blind_scored.csv',index=False)
if __name__=='__main__':
    pd.set_option('display.width',250,'display.max_rows',500,'display.max_colwidth',70)
    print(b[['rev','id','style','subject_guess','subj_score']].drop_duplicates(['id','subject_guess']).sort_values(['subj_score','id']).to_string())
