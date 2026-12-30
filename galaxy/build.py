"""Build a new offline Obsidian vault from checked project results."""
import argparse, collections, datetime, html, json, math, os, posixpath, re, shutil, sys
from pathlib import Path
from urllib.parse import quote, unquote
from hashlib import sha256
here=Path(__file__).resolve().parent
args=argparse.ArgumentParser(description=__doc__)
args.add_argument('repo',type=Path)
args.add_argument('target',type=Path)
args.add_argument('revision')
args.add_argument('--draft',action='store_true')
ns=args.parse_args()
root=ns.repo.resolve()
vault=ns.target.resolve()
if vault.exists() and any(vault.iterdir()):raise SystemExit('Choose a new folder. Your notes are never overwritten.')
assert re.fullmatch('[0-9a-f]{40}',ns.revision)
read=lambda p:p.read_text(encoding='utf-8')
load=lambda p:json.loads(read(p))
src=lambda name:read(root/name)
regions=load(here/'regions.json')
guides=load(here/'guides.json')
releases=[r for r in load(here/'releases.json') if not r['isDraft'] and not r['isPrerelease']]
crew=load(here/'teams.json')['teams']
teams=sorted(crew,key=lambda n:crew[n]['number'])
extra=[r[0] for r in guides['teams']]
assert len(teams)==99 and len(extra)==20
allcodes=['LEADER',*teams,*extra]
repo='https://github.com/hugolikesC/speedups'
slug=ns.revision
acc='benchmarks/accelerator/'
out={}
paths={}
contents={}
counts=collections.Counter()
def store(name,data):
    dst=vault/name
    dst.parent.mkdir(parents=True,exist_ok=True)
    assert not dst.exists(),name
    dst.write_text(data.strip('\n')+'\n',encoding='utf-8')
def jo(name,data):
    store(name,json.dumps(data,ensure_ascii=False,indent=2))
def label(s):
    s=html.unescape(s)
    s=re.sub(r'[*~`]','',s).replace(' / ',' and ').replace('/',' or ').replace('×','×')
    s=re.sub(r'[:#|<>?%\\^"[\]]','',s)
    return re.sub(r'\s+',' ',s).strip(' .-\t')[:93].strip()
def folder(k): return f'{k+1:02} {regions[k][0]}'
def hub(k):return regions[k][0]
def gh(name,rev=slug):
    p,_,fragment=name.partition('#')
    p=posixpath.normpath(p)
    assert not p.startswith(('/','..')) and (root/p).exists(),name
    return repo+('/tree/' if (root/p).is_dir() else '/blob/')+rev+'/'+quote(p,safe='/-._~')+('#'+quote(fragment,safe='-._~') if fragment else '')
def link(stem,text=None):
    assert not any(a in stem for a in '[]|#'),stem
    return '[['+stem+('|'+text.replace('|','·').replace('[','').replace(']','') if text and text!=stem else '')+']]'
def addr(stem,text=None):return link(stem,text).replace('|','\\|')
def bucket(stem,k,section=''):
    return folder(k)+'/'+(section+'/' if section else '')+stem+'.md'
def note(stem,k,kind,body,*,section='',path=None,props=None,foot='',origin=None,opt=''):
    assert stem not in out and label(stem)==stem,stem
    file=path or bucket(stem,k,section)
    details={'kind':kind,'region':hub(k),'cssclasses':['sky-note',f'zone-{k+1}']+([opt] if opt else [])}
    if props:details.update(props)
    if origin:details['original']=gh(origin)
    yaml='\n'.join(a+': '+json.dumps(b,ensure_ascii=False) for a,b in details.items())
    nav=('' if stem=='Start Here' else ('\n\n---\n\n'+ (foot or (link('Start Here','Atlas') if stem==hub(k) else link(hub(k)))) + ('  ·  [Original]('+gh(origin)+')' if origin else '')))
    out[stem]=(k,file,kind)
    contents[stem]='---\n'+yaml+'\n---\n\n'+body.strip()+nav+'\n'
    counts[kind]+=1
def ext(name,alias):return '['+alias+']('+gh(name)+')'
def tablelink(title,href):
    return '['+title+']('+href+')'
# Use the same four-thousand-character records as the release audit.
catalog=load(root/'labs/catalog.json')
expected={p.relative_to(root).as_posix() for p in (root/'reports').glob('*.md') if p.name!='README.md'}
expected.update('labs/'+d+'/SUMMARY.md' for d in catalog)
expected.update(p.relative_to(root).as_posix() for p in (root/'labs').glob('*/TRANSFER_SUMMARY.md'))
expected.update(p.relative_to(root).as_posix() for p in (root/'benchmarks').rglob('SUMMARY.md'))
expected.update(['benchmarks/map-limits/REPORT.md','benchmarks/queries/SENSITIVITY.md'])
titles={}
for t,path in re.findall(r'\[([^]\n]+)\]\(([^()\n]+)\)',src('reports/README.md')):
    p=posixpath.normpath('reports/'+path)
    if p in expected:
        assert len(src(p))==4000,p
        titles[p]=t
assert set(titles)==expected,(expected-set(titles),set(titles)-expected)
def zone(p):
    if p.startswith('labs/'):return 3
    if p.startswith('benchmarks/general/ideas/'):return 4
    if p.startswith(acc):
        key=p[len(acc):].split('/')[0]
        if key in ('rank-launch','startup','imports','installed','new-install','no-install','real-docs','lean','first','first-maps','first-native','first-bundled','on-demand','stages','headings','one-shot','native-headings','vault-launch'):return 0
        if key in ('baseline','portable-map','dual','total','selection','heading-cases'):return 6
        if key in ('edits','profiles'):return 2
        return 1
    if p=='docs/sortfile.md':return 0
    k=p.split('/')[1].replace('.md','')
    if k in ('best','highlights','universal','confirmation','map-stress','map-limits','race','independent-races','uncertainty','lookahead','planning','sampling','weighted-search','filter-order','adaptive'):return 6
    if k in ('changes','graph-edits','batched-cache','restarts','release-windows','live','live-next','replacements','tracked','flight','flight-transfer','revisions','sets','splices','objects','runs','shared','paths','map-guard'):return 2
    if k in ('imports','prebuilt','wheel','check-stages','first','first-integers','first-install','first-from-wheel'):return 0
    if k in ('revisions','snapshots','validated','nested','batched','pathindex','graph','fastdiff','accelerated-documents','fastobjects','guarded'):return 2
    return 1
def stem_for(p):
    if p.startswith('benchmarks/general/ideas/'):return 'Idea '+p.split('/')[-2]+' · '+label(titles[p])[:70].strip()
    return label(src(p).splitlines()[0].lstrip('# ').strip())
def remember(p,s):
    initial=s;num=1
    while s.lower() in {x.lower() for x in paths.values()} or s in [hub(j) for j in range(8)]:
        num+=1;s=f'{initial} {num}'
    paths[p]=s
for p in titles:remember(p,stem_for(p))
kits=sorted(p.relative_to(root).as_posix() for p in (root/'docs').glob('*.md'))
for p in kits:remember(p,'Manual · '+label(src(p).splitlines()[0]))
papers=collections.defaultdict(list)
# Reference links point to local notes where a full local copy exists.
def inline(source,text):
    def replace(m):
        title,target=m.groups()
        title=' '.join(title.split())
        if target.startswith('#') or ':' in target or target.startswith('/'):return m[0]
        raw,_,frag=target.partition('#')
        address=posixpath.normpath(posixpath.join(posixpath.dirname(source),unquote(raw)))
        if address in paths and paths[address]!=paths.get(source) and not frag:
            return link(paths[address],title)
        if not (root/address).exists():
            return m[0]
        return '['+title+']('+gh(address+('#'+frag if frag else ''))+')'
    return re.sub(r'(?<!!)\[([^\[\]]+)\]\(([^()\s]+)\)',replace,text)
def local(p,t=None,table=False):
    return (addr if table else link)(paths[p],t or titles.get(p))
def heading(stem):return '# '+stem+'\n\n'
def cut(s,n=120):
    return s if len(s)<=n else s[:n-1].rsplit(' ',1)[0]+'…'
groups=[teams[i:i+9] for i in range(0,99,9)]
def grid_head(i):return 'Team group '+groups[i][0]+'–'+groups[i][-1]
def idea_head(i):return 'Ideas '+groups[i][0]+'–'+groups[i][-1]
for p in titles:
    k=zone(p);stem=paths[p]
    body=src(p)
    if not body.startswith('# '):body=heading(titles[p])+body
    if p==acc+'headings/SUMMARY.md':
        body+='\n\n## What changed when setup was already paid?\n\nIn a later test on 15 different inputs, this scanner won only 6 of 60 comparisons with the regular expression module already loaded. Twenty comparisons showed at least a twofold slowdown. '+local(acc+'heading-cases/SUMMARY.md','Read the adverse results before selecting the scanner.')+'\n'
    if p==acc+'heading-cases/SUMMARY.md':
        body+='\n\n'+local(acc+'headings/SUMMARY.md','See how the scanner was selected and tested on the original documents.')+'\n'
    if p==acc+'native-headings/SUMMARY.md':
        body+='\n\n## Include the rest of the command\n\n'+local(acc+'vault-launch/SUMMARY.md','Read the full launch comparison')+'  ·  '+ext(acc+'native-headings/WHEELS.md','Which files can be installed?')+'\n'
    if p==acc+'vault-launch/SUMMARY.md':
        body+='\n\n## What if we change the entire command?\n\n'+local(acc+'one-shot/SUMMARY.md','See the standalone command and repeat')+'  ·  '+local(acc+'native-headings/SUMMARY.md','Read the narrower scan result')+'\n'
    if p==acc+'one-shot/SUMMARY.md':
        body+='\n\n## See the trail\n\n'+link('Since the first edition')+'  ·  '+local(acc+'vault-launch/SUMMARY.md','Earlier launch results')+'  ·  '+ext(acc+'one-shot/REPEAT.md','Full repeat')+'\n'
    if p in {acc+study+'/SUMMARY.md' for study in ('ties','native-ties','tie-specialists','tie-boundaries','rank-launch','frontier','rank-route')}:
        body+='\n\n## Continue reading\n\n'+link('The cost of breaking a tie','Connect the seven studies')
        if p==acc+'rank-route/SUMMARY.md':
            body+='  ·  '+local('docs/columns.md','Choose a Python method')+'  ·  '+ext(acc+'rank-route/MIX.md','Change the mix')
        if p==acc+'rank-launch/SUMMARY.md':body+='  ·  '+local('docs/sortfile.md','Try the command')
    if k==4:
        c=p.split('/')[-2];i=teams.index(c)//9
        foot=link(idea_head(i))+'  ·  '+link('99 ideas')
    elif k==3:foot=link('Experiments')
    else:foot=link(hub(k))
    papers[k].append(p)
    kind='Report'
    note(stem,k,kind,inline(p,body),section='Reports',origin=p,foot=foot,props={'topic':titles[p],'source_path':p})
for p in kits:
    k=zone(p)
    note(paths[p],k,'Manual',inline(p,src(p)),section='Manuals',foot=link('Package manual')+'  ·  '+link(hub(k)),origin=p)
# Keep table-sized raw sources on GitHub. Every study gets local context and a direct evidence link.
ledger=[]
for line in src(acc+'INDEX.md').splitlines():
    if not line.startswith('| ') or 'RESULTS.md' not in line:continue
    cols=[s.strip() for s in line.strip('|').split(' | ')]
    assert len(cols)==3,(line,cols)
    name,result,links=cols
    files=re.findall(r'\[([^]]+)\]\(([^)]+)\)',links)
    f=next(file for _,file in files if file.endswith('RESULTS.md'))
    sub=posixpath.dirname(f); p=acc+(sub+'/' if sub else '')+'SUMMARY.md'
    k=zone(p);stem='Study · '+label(name)
    body=heading(name)+result+'\n\n'
    if p in titles: body+='**Read the report**  '+local(p)+'\n\n'
    body+='## Check the record\n\n'
    foldername=posixpath.dirname(acc+f)
    for file,alias in [('PLAN.md','What was decided before measurement'),('RESULTS.md','All published results'),('README.md','Method and reproduction'),('MIX.md','Sensitivity to the mix of requests'),('REPEAT-PLAN.md','Second session plan'),('REPEAT.md','Repeat at normal priority'),('WHEELS.md','Prebuilt wheels and compatibility'),('DEVELOPMENT.md','How the candidate was chosen'),('py313.json','Raw recording for Python 3.13'),('py315.json','Raw recording for Python 3.15'),('confirm313.json','Confirmation on Python 3.13'),('confirm315.json','Confirmation on Python 3.15')]:
        doc=foldername+'/'+file
        if (root/doc).is_file():body+='- '+ext(doc,alias)+'\n'
    body+='\nAn elapsed-time ratio above 1 favors the tested method. For paired statements in this series, Python 3.13 comes first and 3.15 second. '+link('Reading the evidence','Check the timing boundary')+' before comparing studies.'
    note(stem,k,'Study',body,section='Studies',origin=acc+f,foot=link('Study index')+'  ·  '+link(hub(k)),props={'topic':name,'study':sub or 'pipeline'})
    ledger.append((k,stem,name,result,sub))
nreports=len(titles)
nresearch=len(ledger)
assert len(ledger)==len(set(q[4] for q in ledger))

guidepaths={}
gindex=collections.defaultdict(list)
# Readable entry points prepared independently of the papers.
gz=[0,0,0,6,6,0,1,1,1,2,2,2,2,3,2,3,1,6,6,6]
for i,(c,area,base,title,ref) in enumerate(guides['teams']):
    d=load(here/'input/guides'/(c+'.json'))
    k=gz[i]
    stem=label(title)
    guidepaths[c]=stem
    gindex[k].append(stem)
    original=d['sources']
    assert ref in original and all(not x.startswith('/') for x in original)
    detail='\n'.join('- '+(local(p) if p in paths else ext(p,src(p).splitlines()[0].lstrip('# ').replace('[','').replace(']',''))) for p in original)
    prompt=title+('?' if title.startswith(('Can ','What would ','How much ','Which ')) else '')
    text=(heading(prompt)+'> [!abstract] In short\n> '+d['answer']+'\n\n'+d['example']+
          '\n\n## What the evidence says\n\n'+d['evidence']+'\n\n> [!warning] Where it stops helping\n> '+d['limit']+
          '\n\n## A question to test\n\n'+d['next']+'\n\n## Sources\n\n'+detail)
    note(stem,k,'Guide',text,section='Guides',foot=link(hub(k))+'  ·  '+link('Reading list')+'  ·  '+link('Team '+c),props={'slot':c})
def team(c):return 'Team '+c if c!='LEADER' else 'LEADER'
def reviewtitle(code):
    doc=read(root/(acc+'total/entries/'+code+'/README.md'))
    title=doc.splitlines()[0].lstrip('# ').strip()
    return title if len(title)<93 else cut(title,85)
def getrank():
    if not (root/(acc+'total/DEVELOPMENT.md')).exists():return {}
    data=src(acc+'total/DEVELOPMENT.md')
    return {c:int(r) for r,c in re.findall(r'^\| (\d+) \| ([A-Z]+) \| \d+ \| ',data,re.M)}
ranks=getrank()
tp=acc+'total/selection.json'
pick=load(root/tp)['record']['picks'] if (root/tp).exists() else []
ht=acc+'headings/selection.json'
first=load(root/ht)['record']['ranking'][0] if (root/ht).exists() else ''
sys.path.insert(0,str(here))
import ranking
record=ranking.Evidence(root,ext,local,link)
teamtheme='Assignments are a snapshot. Opening these notes never starts or stops a chat.'
for i,c in enumerate(teams):
    e=crew[c];k=5
    application,stats=record.application(c)
    body=heading(team(c)) + application
    body+='\n\n## Earlier mapping experiment\n\n**'+e['title']+'**\n\n'
    body+=e['purpose']+'\n\n'+e['sharing']+'\n\n'
    body+=f"`{e['raw']}` → `{e['intermediate']}` → `{e['output']}`\n\n"
    body+='All raw inputs differed. In the shared case each intermediate appeared **16 times**. In the unique case it appeared once. Each row sums 15 first calls after imports. A value above 1 means the native method was faster than the stated comparison.\n\n'
    body+='| Python | Inputs after the first step | vs direct | vs dictionary | vs specialist |\n| :-- | :-- | --: | --: | --: |\n'
    for build,version in [('313','3.13'),('315','3.15')]:
        for shape in ('Shared','Unique'):
            rec=e['bench'][build][shape]
            assert rec['jobs']==15
            b=rec['Bundled']
            body+=f"| {version} | {shape} | {b['Direct']:.3f}× | {b['Keys']:.3f}× | {b['Author']:.3f}× |\n"
    body+='\n'+ext(e['paths']['application_doc'],'Application')+'  ·  '+ext(e['paths']['application'],'Source')+'  ·  '+ext(acc+'stages/RESULTS.md','All timings')
    body+='\n\n## A separate portable strategy\n\n**'+e['strategy_title'].replace('*','')+'**\n\n'+e['strategy']
    body+=f"\n\nRank **{e['rank']} of 99** on the development jobs. "
    if e['finalist']:
        a,b=(e['confirmation'][v]['All'] for v in ('313','315'))
        body+=f"The independent confirmation used 2,592 other batches per build. Relative to the portable Map control the ratios were **{a['Map']:.3f}× and {b['Map']:.3f}×**. Relative to a dictionary they were **{a['Keys']:.3f}× and {b['Keys']:.3f}×**."
    else:body+='Only the five finalists advanced. No confirmation time was recorded for this proposal.'
    if c=='BJ':body+=' An error raised inside a callback could lose its original cause. The measured proposal is experimental.'
    idea=e['review']['idea'].replace('[[','[ [').replace(']]','] ]')
    body+='\n\n> [!tip] Review from slot '+e['review']['reviewer']+'\n> '+idea.replace('\n',' ')+'\n\n'
    body+=ext(e['paths']['strategy_doc'],'Method')+'  ·  '+ext(e['paths']['candidate'],'Implementation')+'  ·  '+ext(acc+'dual/DEVELOPMENT.md','Ranking')+'  ·  '+link(team(e['review']['reviewer']),'Reviewer')
    p=acc+'total/entries/'+c+'/'
    if (root/p/'README.md').exists():
        body+='\n\n## New test with two promises\n\nBoth callbacks always return and each stage uses one key type. The later entry explores **'+reviewtitle(c).strip('.').replace('*','')+'**.'
        if c in ranks:body+=f' Its development rank was {ranks[c]} of 99.'
        if c in pick:body+=f' It went into confirmation as choice {pick.index(c)+1}.'
        body+='\n\n'+ext(p+'README.md','Design and failure case')+'  ·  '+ext(p+'candidate.py','Code')+'  ·  '+ext(p+'check.py','Checks')
    body+='\n\n*The letter identifies an entry in each series. The application results and the strategy results answer different questions.*'
    props={'slot':c,'position':i+1,'role':'Speedups','topic':e['title'],'rank':e['rank'],'finalist':e['finalist'],'status':'Reviewed','shared_ratio':round(e['bench']['315']['Shared']['Bundled']['Direct'],4),'unique_ratio':round(e['bench']['315']['Unique']['Bundled']['Direct'],4)}
    props.update(stats)
    if c in ranks:props['new_rank']=ranks[c]
    note(team(c),5,'Team',body,section='Directory',foot=link(grid_head(i//9))+'  ·  '+link('Teams'),props=props)
def directory_bullet(c):
    if c in teams:return '- '+link(team(c),c)+'  ·  '+crew[c]['title']
    return '- '+link(team(c),c)+'  ·  '+guides['teams'][extra.index(c)][1]
for i,grp in enumerate(groups):
    intro=heading(grid_head(i))+'Each application tests a different way of sharing work between distinct records. Pick a row for its mechanism, all four timing comparisons and the separate code reviews.\n\n'
    body='| Team | Application | Shared | Unique |\n| :-- | :-- | --: | --: |\n'
    for c in grp:
        e=crew[c];b=e['bench']['315']
        body+=f"| {addr(team(c),c)} | {e['title']} | {b['Shared']['Bundled']['Direct']:.2f}× | {b['Unique']['Bundled']['Direct']:.2f}× |\n"
    body+='\nRatios compare direct time with native time on Python 3.15. Values below 1 mean a slowdown. Each ratio covers 15 batches with code loaded. Open a team note to compare against a dictionary and a specialist on both versions.'
    note(grid_head(i),5,'Directory',intro+body,section='Groups',foot=link('Teams')+'  ·  '+link(grid_head((i+1)%11),'Next group'))
    ideas=[]
    for c in grp:
        p=f'benchmarks/general/ideas/{c}/SUMMARY.md'
        if p in paths:ideas.append('- '+local(p,c+'   ·   '+titles[p]))
    assert len(ideas)==9
    body=heading(idea_head(i))+'\n'.join(ideas)
    note(idea_head(i),4,'Directory',body,section='Groups',foot=link('99 ideas')+'  ·  '+link(idea_head((i+1)%11),'Next group'))
watch=[]
updates=[]
lessons=[]
rechecks=[]
for i,c in enumerate(extra):
    role='Curation' if i<5 else 'Speedups'
    job=guides['teams'][i][1]
    body=heading(team(c)+'  ·  '+job)+'**'+role+'**  ·  '+link(guidepaths[c],'Read the guide')+'\n\n'
    if i<5:
        demo,follow=ranking.teaching(root/acc,here/'input/dec30',c,note,heading,team,label,link,record.report)
        lessons.append(demo)
        rechecks.append(follow)
        body+=link(demo,'Worked example')+'  ·  '+link(follow,'Ranking question and answer')+'\n\n'
        item=load(here/'input/updates'/(c+'.json'))
        topic,task,refs,future=guides['curators'][i]
        task=label(task)
        stem=task
        watch.append(stem)
        body+='Maintain the record for **'+topic.lower()+'**. Check the timing boundary, record a strong alternative and link a new result to the earlier comparison. Preserve the earlier numbers when conditions change.\n\n'+link(stem,'Open the current review')+'  ·  '+link('Update checklist')
        update=load(here/'input/latest'/(c+'.json'))
        short=label(update['title'].split(' · ',1)[-1])
        updates.append(short)
        body+='\n\n'+link(short,'Earlier evidence on heading indexes')
        page=heading(update['title'].split(' · ',1)[-1])+'29 December 2026  ·  '+link(team(c))+'\n\n'+update['lesson']+'\n\n## Next check\n\n'+update['action']
        page+='\n\n## Follow the evidence\n\n- '+local(acc+'native-headings/SUMMARY.md','The scanner with text ready')+'\n- '+local(acc+'vault-launch/SUMMARY.md','A new Python process with files to read')+'\n- '+local(acc+'one-shot/SUMMARY.md','A stand-alone command, tested twice')
        if c=='CZ':page+='\n- '+ext(acc+'native-headings/WHEELS.md','Wheel checks and installation')
        page+='\n- '+link(stem,'Current review')
        note(short,7,'Update',page,section='Updates',foot=link('Since the first edition')+'  ·  '+link(team(c)),props={'owner':c,'published':'2026-12-29','next_step':update['action']})
        latest=load(here/'input/current'/(c+'.json'))
        project=['lean','real-docs','total','heading-cases','lean'][i]
        result=acc+project+'/RESULTS.md'
        p=acc+project+'/SUMMARY.md'
        b=heading(task)+'> [!abstract] Latest result\n> '+latest['verdict']+'\n\n'+latest['change']+'\n\n## The comparison to keep\n\n'+latest['limit']
        b+='\n\n'+link(short,'New evidence and proposed follow-up')
        b+='\n\n## Next test\n\n- [ ] '+latest['next']+'\n\n'+latest['criteria']
        b+='\n\n## Earlier evidence\n\n'+item['now']+'\n\n'+item['why']+'\n\n## Sources\n\n- '+ext(result,'Latest measurements')
        if p in paths:b+='\n- '+local(p)
        if c=='CY':b+='\n- '+local(acc+'headings/SUMMARY.md','How the scanner won the earlier test')
        for p in item['sources']:
            b+='\n- '+(local(p) if p in paths else ext(p,src(p).splitlines()[0].lstrip('# ')))
        note(stem,7,'Review',b,section='Current work',foot=link('Next tests')+'  ·  '+link(team(c)),props={'owner':c,'status':'Review','priority':'High','next_step':latest['next']})
    else:
        body+=record.launch(c)+'\n\n## Earlier heading scanner\n\n'
        study=acc+'headings/entries/'+c+'/'
        text=src(study+'README.md')
        body+='The assignment after the guide was to speed up heading extraction while preserving exact Markdown behavior. The starting question was how to '+guides['speed'][i-5][0].lower()+guides['speed'][i-5][1:]+'.\n\n'
        body+='## Submitted approach\n\n'+text.lstrip().lstrip('#').strip()+'\n\n'
        if first:
            if first==c:body+='This was the preselected scanner for the separate confirmation pages. '
            else:body+='Only '+link(team(first),first)+' advanced to confirmation. '
        body+=ext(study+'candidate.py','Source')+'  ·  '+ext(study+'check.py','Tests')+'  ·  '+ext(acc+'headings/PLAN.md','Protocol')
        if (root/(acc+'headings/RESULTS.md')).exists(): body+='  ·  '+ext(acc+'headings/RESULTS.md','Confirmation')
        cases=acc+'heading-cases/cases/'+c+'/case.json'
        if (root/cases).is_file():
            scenario=load(root/cases)
            body+='\n\n## Stress test\n\n**'+scenario['title']+'**  ·  '+scenario['reason']+'\n\n'+ext(cases,'Original input')+'  ·  '+link(paths[acc+'heading-cases/SUMMARY.md'],'Results with and without setup')
        test=acc+'one-shot/inputs/'+c+'.json'
        body+='\n\n## A separate set of documents\n\n**'+load(root/test)['title']+'**  ·  Ten generated files from this template formed part of the separate 150-document folder. '+ext(test,'Template')+'  ·  '+local(acc+'one-shot/SUMMARY.md','Launch comparisons')
    note(team(c),5,'Team',body,section='Directory',foot=link('Teams')+'  ·  '+link('Next tests'),props={'position':100+i,'role':role,'slot':c,'topic':job,'status':('Review' if i<5 else 'Submitted')})
note('LEADER',5,'Team',heading('LEADER')+'Coordinate the benchmark order, verify results, publish the work and give the user one account of what changed. The directory includes this role, 99 original research slots and 20 later additions. All 20 wrote a guide before splitting into five curators and 15 speed researchers.\n\n'+link(ranking.INTRO)+'  ·  '+link('Reading list')+'  ·  '+link('Study index')+'  ·  '+link('Release history')+'\n\n'+teamtheme,section='Directory',props={'position':0,'role':'Coordination','topic':'Research and publication','slot':'LEADER','status':'Coordinator'})

def links(items):
    return '\n'.join('- '+link(s) for s in items)
def labelist(v):
    return '\n'.join('- '+local(p) for p in v)
def mkbody(name,prose,sections):
    return heading(name)+prose+''.join(('\n\n## '+h+'\n\n'+t) for h,t in sections if t)
def studies_for(k):
    return '\n'.join('- '+link(s,q) for j,s,q,_,_ in ledger if j==k)
def readings(k):
    return [('Guides',links(gindex[k])),('Compare the studies',studies_for(k)),('Full reports',labelist(papers[k]))]
def result_for(key,t='',table=False):
    p=acc+key+'/SUMMARY.md'
    if p in paths:return local(p,t or titles[p],table)
    item=next((s for _,s,_,_,n in ledger if n==key),None)
    if item:return (addr if table else link)(item,t or key)
    return ext(acc+key+'/RESULTS.md',t or key)
def reviewlinks(k):return links([watch[j] for j in k])
def fieldguide():
    body=heading('Reading list')+'Twenty short guides explain why a technique works, what the stopwatch included and where to challenge the result. Each ends with a test you can run.\n'
    for k in range(8):
        if gindex[k]:
            body+='\n## '+hub(k)+'\n\n'+links(gindex[k])+'\n'
    note('Reading list',6,'Index',body)
    body=heading('Study index')+f'{nresearch} tested questions. Each note links to the recorded data, the original plan and the commands needed to check the result. See '+link('Reading the evidence')+' before comparing ratios. The experiments have different workloads and costs.\n'
    for k in range(8):
        if studies_for(k):body+='\n## '+hub(k)+'\n\n'+studies_for(k)+'\n'
    note('Study index',6,'Index',body,origin=acc+'INDEX.md')
    body=heading('Package manual')+f'The {len(kits)} guides cover the Python interfaces, optional native code, installation, testing and command line. Open '+link('Release history')+' for files and compatibility.\n'
    for k in range(8):
        listed=[p for p in kits if zone(p)==k]
        if listed:body+='\n## '+hub(k)+'\n\n'+'\n'.join('- '+link(paths[p],src(p).splitlines()[0].lstrip('# ')) for p in listed)+'\n'
    note('Package manual',1,'Index',body,origin='README.md')
    body=heading('Release history')+'Choose a release to check the published files. The archived measurements apply to the code version named in each study.\n\n'
    for r in releases:
        v=r['tagName'];title=r['name'].split(' · ')[-1]
        body+=f"### [{v}]({repo}/releases/tag/{v})  ·  {title}\n\n{r['publishedAt'][:10]} UTC  ·  [Source]({repo}/tree/{v})\n\n"
    body+='## Try the current version\n\n'+link(paths['docs/first-install.md'],'Compatibility and checksums')+'  ·  '+link('First runs')+'  ·  '+link('Package manual')
    note('Release history',0,'Index',body)
fieldguide()
def focus():
    body=heading('The strongest results')+"""One optimization stands out across very different jobs. Find the value that actually determines the answer. When it repeats, do the expensive part once. What matters is how much of the original wait remains after paying to recognize a repeat.

## Begin with the clock

| What the caller waits for | What changed | What else to compare |
| :-- | :-- | :-- |
"""
    body+='| '+result_for('native-headings','A scan with 2,003 pages in memory',True)+' | Import and batch scanning took 4.12 and 4.17 ms. | The local builds alone took 260 and 242 ms. |\n'
    body+='| '+result_for('vault-launch','Launching Python for the 500-note folder',True)+' | Changing only the scanner yielded paired ratios of 0.971× to 1.023×. | Two of four medians missed the target. |\n'
    body+='| '+result_for('one-shot','A complete standalone index',True)+' | Against Lean, the fastest Python control for the 500-note folder, the initial ratios were 2.24× and 1.97×. | '+link('Since the first edition','Read the repeat and check the cost of compiling').replace('|','\\|')+'. |\n'
    body+='| '+result_for('lean','One fresh process',True)+' | On 131,072 rows sharing 128 labels, Blocks finished in 93.29 and 93.65 ms. Direct took 158.35 and 154.50 ms. | A dictionary finished in 92.27 and 91.00 ms. Direct won by median on unique labels. |\n'
    body+='| '+result_for('new-install','Installation and one answer',True)+' | Local installation plus the first answer lost all 80 comparisons to direct evaluation in an empty environment. | Measure installation once per environment. |\n'
    body+='| '+result_for('stages','One call with imports paid',True)+' | At 16 occurrences per intermediate the native method reached 4.43× and 4.78× over direct mapping. | Against the dictionary the ratios were 1.18× and 1.22×. |\n'
    body+='| '+result_for('real-docs','Headings for real links',True)+' | With data ready, the portable map took 16.10 and 15.71 ms. Scanning every target for each mention took 35.56 and 35.02 ms. | A specialized index needed 13.64 and 13.44 ms. |\n'
    body+='| '+result_for('headings','Scanning a document collection',True)+' | DL won 24 of 24 rounds on 2,003 held-back pages. The paired medians were 1.351× and 1.425×. | Text was in memory. See '+result_for('heading-cases','20 severe losses under other conditions',True)+'. |\n'
    body+='| '+result_for('total','Total functions with one key type',True)+' | AU improved aggregate time over a strong dictionary by a ratio of 1.095× on each build. | It still lost more individual comparisons than it won against that dictionary. |\n'
    body+="""
Numbers in pairs give CPython 3.13 first and 3.15 second on one arm64 Mac. A ratio describes a comparison within its own row. Do not multiply the rows.

## One large win that needs context

A code history scan covered 6,454 file occurrences but only 423 different contents. Rebuilding took 7.604 seconds. Checking each distinct content once cut that to 0.759 seconds. Reading changes in groups and updating a result map reduced it to 0.548 seconds. The apparent 13.88× win over rebuilding was 1.39× over ordinary reuse. A follow-up that equalized the Git calls narrowed the difference further.

"""
    body+=local('reports/best.md','See the other large gains and their controls')+'  ·  '+link('Reading the evidence')
    note('The strongest results',6,'Brief',body)
    name='Reading the evidence'
    body=heading(name)+"""A useful claim states a task, a comparison and the time charged. Switching any of them changes what the number means.

| Term | What it tells you |
| :-- | :-- |
| Direct | Recompute every answer with the ordinary expression. |
| Keys or Dictionary | Use a fresh table to reuse a result. The exact implementation depends on the study. |
| Cache | Wrap a function so repeated calls can reuse an answer. |
| Specialist | Use facts about this particular problem that a general function may lack. |
| Ratio | Comparison time divided by candidate time. A result of 2× means the candidate took half as long. A result of 0.8× means it took 25% longer. |
| Aggregate ratio | Divide the two total times. A long job has more influence than a short job. |
| Paired median | Divide the matching times within each pair, then take the middle of those ratios. |
| Ratio of medians | Take a median time for each method first, then divide. The result can differ from a paired median. |
| W/T/L | Count individual wins, ties and losses. Every comparison gets one vote. |
| Held back | Jobs set aside until a method has been chosen. Shared templates and project history can still bias the sample. |

## The first run has several meanings

1. **Data and code ready.** Time a complete invocation, including decisions, caches and result construction.
2. **Data ready.** Count imports and other initialization inside the first operation.
3. **Files on disk.** Include starting Python, reading input, setting up the method and finishing one reply.
4. **Installation needed.** Add installation, and account separately for creating an environment or downloading code.

A fresh process can benefit from warm operating-system caches. One Mac and two interpreter versions give useful local evidence. A new machine or workload needs another measurement.

"""
    body+=link('Study index')+'  ·  '+link(guidepaths['CY'])+'  ·  '+link(guidepaths['CZ'])
    note(name,6,'Brief',body)
    name='Choose a first step'
    body=heading(name)+"""Imagine an export with 131,072 unique record IDs and 128 product names. Removing the ID reveals the repetition. The work saved is the repeated cleaning of those names.

1. **Already have a simple direct function?** Keep it as the first control. Include genuinely unique records in every comparison.
2. **Do equal inputs always give the same answer?** If a callback logs events, mutates shared state or returns new mutable objects, reusing it can change the program. Keep the original semantics.
3. **Are the repetitions inside each record?** Split out a cheap extraction step and compare a dictionary with a two-stage map.
4. **Need the first result right now?** Compare a local single file with a short loop. Time from launch. Recheck any result that leaves installation or compilation outside the timer.
5. **Does the same data survive an edit?** Track which fields determine the answer. Include deletions, missing fields and invalidation tests.

## The simplest local experiment

Put the [portable file](https://github.com/hugolikesC/speedups/releases/download/v0.23.0/speedups_first.py) in the same directory as your script after verifying its [release digest](https://github.com/hugolikesC/speedups/releases/download/v0.21.0/SHA256SUMS).

~~~python
from speedups_first import map_stages
rows = ("Blue XL\\t001", "Red\\t002", "Blue XL\\t003")
def label(row):
    return row.partition("\\t")[0]

direct = tuple(map(str.casefold, map(label, rows)))
shared = map_stages(label, str.casefold, rows)
assert direct == shared == ("blue xl", "red", "blue xl")
~~~

The three-row example checks the values. It makes no speed claim. For timings, use a representative workload and a fresh process for each alternative.
"""
    body+='\n'+link(paths['docs/first.md'],'API guide')+'  ·  '+link('The strongest results')
    note(name,0,'Brief',body)
    body=heading('Why there is no universal win')+"""Consider a program that has already returned the required constant. An extra step to decide whether to optimize it has a cost. The same tension shows up in more useful tasks. If checking a key is more expensive than recomputing its answer, the lookup is a loss.

## Three ways to challenge the headline

- Replace repeated labels with unique labels. The reusable table then provides no hits.
- Keep the repeated data and compare against a plain dictionary. A large win over repeated parsing can disappear.
- Include creating the environment and installing the package. The first operation must earn that time back before the caller sees a gain.

What we can offer is a set of tested choices for particular workloads. None of these studies establishes a strict speedup across all programs on every first run.

"""
    body+=local('reports/universal.md','Read the full argument')+'  ·  '+link('The strongest results')+'  ·  '+link('Next tests')
    note('Why there is no universal win',6,'Brief',body)
focus()

def index_c(k,prose,items):
    note(hub(k),k,'Constellation',mkbody(hub(k),prose,items),opt='sky-index')
index_c(0,'What does the user wait for? Start with a fair clock, keep the plain dictionary in view and count installation if the job has to pay for it.',[('Compare timing boundaries',result_for('lean','From process launch')+'  ·  '+result_for('real-docs','Data already in memory')),('Start here',links(['Choose a first step','Release history',watch[0],watch[4]]))]+readings(0))
index_c(1,'Some programs repeat exact computations. Others can combine steps into one pass. Compare both against the best loop you already have.',[('Find the implementation',links(['Package manual','Choose a first step','Study index']))]+readings(1))
index_c(2,'Reuse is valuable when an old answer is still valid. It is dangerous when an edit or a missing key changes the result. Look for both the cost of checking and the cost of a miss.',[('Guides',links(gindex[2])),('Compare the studies',studies_for(2)),('Full reports',labelist(papers[2]))])
index_c(3,'These stand-alone experiments include working implementations, counterexamples and repeat measurements. Every report links to the original files. Ratios from one lab do not predict the gain in another.',readings(3))
parts=['- '+link(idea_head(i))+'  ·  '+titles['benchmarks/general/ideas/'+g[0]+'/SUMMARY.md'] for i,g in enumerate(groups)]
index_c(4,'The original idea screen contains 99 separate proposals. Each group holds nine reports. These letters identify proposals within this screen. For the later first-call comparisons, use '+link('Teams')+'.',[('Groups and their first reports','\n'.join(parts)),('Check the screen',ext('benchmarks/general/RESULTS.md','Results and limits')+'  ·  '+ext('benchmarks/general/PLAN.md','Original decision rule'))])
tg='| Range | First application |\n| :-- | :-- |\n'+'\n'.join('| '+addr(grid_head(i),g[0]+'–'+g[-1])+' | '+crew[g[0]]['title']+' |' for i,g in enumerate(groups))
index_c(5,'The group has **120 chats**. '+link('LEADER')+' coordinates 99 original research teams and the 20 later additions. The roster records research assignments at the time of publication. '+teamtheme,
        [('All 120 in order',link('Research desk.base','Open the team table')+'  ·  '+link('LEADER')+'\n\n'+tg),('Five curators','\n'.join(directory_bullet(c) for c in extra[:5])),('Fifteen speed researchers','\n'.join(directory_bullet(c) for c in extra[5:])),('Look up a result',' · '.join([link(team(c),c) for c in ['BJ','BI','S','X','AA']])+' were selected in the earlier portable study. '+link('Team AU','AU')+' led the later total-function screen. '+link('Team DL','DL')+' was selected for heading extraction.')])
index_c(6,'A gain is easier to trust when the losing cases are visible. These notes explain what each comparison establishes and which observations might change the interpretation.',[('Begin with these notes',links(['The strongest results','Why there is no universal win','Reading the evidence','Study index','Reading list','How the atlas works']))]+readings(6))
body=heading('Update checklist')+"""Use these steps for a new result. The current five review notes are editable. Change their priority or review status in [[Research desk.base|Research desk]]. Add a separate dated note for each new dataset so the old claim stays traceable.

- [ ] Write down the input, available setup, baseline and expected result before looking at timings.
- [ ] Save the source revision and input fingerprint. Separate development data from confirmation data.
- [ ] Include a cheap direct method and at least one method that already reuses work.
- [ ] Count required setup, validation and cleanup in the timing that matters to the caller.
- [ ] Check the entire answer and record failures, outliers and losses.
- [ ] Report the machine, interpreter, number of observations and aggregation rule.
- [ ] Link the source, record and reproduction command. Ask a different reviewer to check the arithmetic.
- [ ] Add links from a relevant topic and update the decision. Keep the old result.

## Add a future test

Copy [[New experiment]] into the `Current work` folder. Give the copy a dated name and set its `kind` to `Review` in the note properties. Assign an owner, priority, next step and status. Link it from [[Next tests]] and the topic it concerns. Check that it appears once in the Reviews table in [[Research desk.base|Research desk]]. Keep the template unchanged. The dated artwork is a snapshot. The native graph follows the links in the vault.

Editing this vault does not send a message, start a process, change a machine setting or publish to GitHub."""
note('Update checklist',7,'Checklist',body)
body=heading('New experiment')+"""A template for a proposed measurement. Duplicate this page, give it a descriptive title and set the copy's `kind` to `Review`.

## Decision to make

What would the result change for a user?

## Fixed before measurement

- Workload and output contract
- Direct and strongest practical controls
- What the user pays for
- Inputs reserved for confirmation
- Success criterion and a possible counterexample

## Observations

| Build | Case | Control ms | Method ms | Pairs | Losses |
| --- | --- | ---: | ---: | ---: | ---: |

## Evidence and action

- [ ] Check each answer and any required error behavior.
- [ ] Add the original revision, raw records and reproduction command.
- [ ] State the limitation and a decision. Link the related report.
"""
note('New experiment',7,'Template',body,section='Templates',props={'owner':'','status':'Proposed','next_step':'','priority':'Normal'})
name='How the atlas works'
body=heading(name)+f"""The eight colors represent research topics. The illustrated map uses one colored point per Markdown note. Decorative background stars carry no data. Positions and connecting lines in that picture group related topics. Open Obsidian’s Graph view to see the actual note links. The eight folder colors match the map.

## Move around

- Start at [[Start Here]]. Follow a colored region in [[The Galaxy.canvas|the canvas]], or use the topic links on the home page.
- Use the quick switcher to find a team such as [[Team BJ]] or [[Team DL]]. Search for a task, a code example or a comparison.
- [[Reading list]] contains 20 short explanations. [[Study index]] follows the measured studies. [[Package manual]] gathers the implementation guides.
- [[Research desk.base|Research desk]] has separate views for teams, open reviews, studies, reports, comparisons, curator updates, the reading list and ranking. [[Next tests]] provides the same work queue in Markdown.
- For a local graph, open a note and choose its local graph command. In the full graph, show attachments only when you want to see the artwork and canvas as nodes.

## What the numbers cover

The vault contains {nreports} indexed research reports. Each original report has 4,000 characters including its final newline. Local copies add properties and links, so their file sizes differ. The roster uses letters within each comparison. Neither common authorship nor identical applications across different experiments can be inferred from the letters alone.

The source snapshot is [revision {slug[:9]}]({repo}/tree/{slug}). Source links use this revision. Timing archives and code remain on GitHub to keep this vault light. Report text, diagrams, team notes, study summaries and guides work offline. If a link points to a raw record or code file, opening it requires access to GitHub.

## Local only

This edition has no community plugins, scheduled jobs or remote fonts. Opening the vault lets Obsidian build its normal local index. A full graph costs resources while open. The default page is a static note so you can leave the graph closed during measurements.

The built-in [Bases format](https://obsidian.md/help/bases/syntax), [Canvas format](https://jsoncanvas.org/spec/1.0/) and [CSS snippets](https://obsidian.md/help/snippets) provide the tables, map and colors. All technical content is readable as plain Markdown.
"""
note(name,6,'Brief',body)
name=ranking.INTRO
body=heading(name)+'''**30 December 2026  ·  Third edition**

A shop needs the next two tickets. Elm has priority one. Oak, ash and ASH have priority two. Elm is certain. If the tie-breaker ignores case, the earlier of ash and ASH wins the last place. Even the final ticket in the file might change the answer.

## Pick the right starting point

'''
body+='- **An unopened file.** '+local('docs/sortfile.md','Run Sortfile')+' or read '+result_for('rank-launch','the two launch sessions')+'. Against the fastest fixed Python command the repeat ratios were 2.70× and 2.44×. Within one executable the gains were 1.14× and 1.16×. Both measurements include reading input and collecting output.\n'
body+='- **Rows already in Python.** '+local('docs/columns.md','Choose a column or callback')+'. The '+result_for('rank-route','automatic package method')+' took about 27% less time in total than the fastest fixed control across 99 new applications. It lost on most individual jobs. '+ext(acc+'rank-route/MIX.md','See how request sizes change the choice')+'.\n'
body+='- **One fixed workload.** '+result_for('tie-specialists','Look at the specialists')+'. A board game stopped at row 146. A pottery studio still read every row but decoded repeated tickets once. The second saved more time.\n\n'
body+='## How the method changed\n\n'
body+='1. '+result_for('ties','Postpone the second key')+'. A dictionary beat the winning portable candidate in total.\n'
body+='2. '+result_for('native-ties','Group rows in compiled code')+'. The fastest total and the largest number of wins belonged to different methods.\n'
body+='3. '+result_for('tie-boundaries','Move the cutoff by one')+'. The next lamp required checking four more arm lengths.\n'
body+='4. '+result_for('frontier','Declare the fields')+'. A short list and a full delivery route gave different answers about speed.\n\n'
body+='## Read a worked example\n\n'+links(lessons)+'\n\n## Follow the questions\n\n'+links(rechecks)
body+='\n\n## Find your application\n\nOpen '+link('Research desk.base','Research desk')+' and choose Ranking. Each row opens a team page. The ratios compare the fastest fixed control across the 99 natural jobs with Automatic. Above one favors Automatic. The field choices and tied-row counts are from that job, with records ready in memory.\n\n'
body+=link('Team BM','One large saving')+'  ·  '+link('Team BP','A costly choice')+'  ·  '+link('Why there is no universal win','Limits')
note(name,6,'Brief',body,foot=link('Start Here')+'  ·  '+link('Study index')+'  ·  '+link('Next tests'))
name='Since the first edition'
body=heading(name)+"""**29 December 2026  ·  Second edition**

The first edition contained 500 Markdown notes. We used that exact snapshot to check three ways of getting a complete heading index. You can follow the evidence from the four-millisecond scan to a command that reads the files and returns every heading.

## Three different measurements

"""
body+='1. **'+result_for('native-headings','Import and scan')+'.** With 2,003 pages already in memory, a prebuilt extension returned 7,584 headings in about 4.1 ms. The Python scanner DL took 10.9 to 11.9 ms.\n'
body+='2. **'+result_for('vault-launch','Launch Python and read the notes')+'.** On the 500-note folder, changing only the scanner met two of the four targets. The caller also waits for startup, file access, JSON output and exit.\n'
body+='3. **'+result_for('one-shot','Run one compiled command')+'.** The complete standalone command beat all four controls on the folder and on 150 separately generated documents. Both sessions met all 16 primary targets. The program was already available. One local build took 8.4 seconds.\n'
body+="""
## How the repeat compared

| Collection | Fastest Python control | Initial session | Repeat |
| :-- | :-- | --: | --: |
| 500 extracted notes | Lean | 2.24× and 1.97× | 2.06× and 2.01× |
| 150 generated notes | Native | 3.55× and 3.48× | 3.19× and 2.79× |

Each pair gives the median of 20 within-round ratios against the control on CPython 3.13.18 and 3.15.3 respectively. Both blocks used the same standalone executable on the same Mac. Times varied. One 141 ms folder run lost to all four controls. The repeat reversed the block order and used normal priority. We cannot tell which change mattered.

The standalone tool produces a JSON index for a limited Markdown grammar. It runs only when invoked. These tests do not measure how quickly Obsidian opens a vault.

"""
body+=ext(acc+'one-shot/RESULTS.md','Original tables')+'  ·  '+ext(acc+'one-shot/REPEAT.md','Repeat tables')+'  ·  '+ext(acc+'one-shot/METHOD.md','File and size limits')+'\n\n'
body+='## Five curator notes\n\n'+links(updates)+'\n\n## Downloads\n\n'
body+='- [Speedindex for Apple Silicon and its source](https://github.com/hugolikesC/speedups/releases/tag/speedindex-v1.0.0)\n- [CPython extension wheels for Apple Silicon](https://github.com/hugolikesC/speedups/releases/tag/headings-v1.0.0)\n- [Initial 500-note snapshot for reproducing the tests](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v1.0.0)\n\nThe extension wheels target an earlier macOS release than the local builds used for measurement. The tests used the same C source with different compiler flags. The second edition added these results to the original 500 notes. This third edition also covers ranking.'
note(name,6,'Brief',body,foot=link('Start Here')+'  ·  '+link('Evidence')+'  ·  '+link('Next tests'))

index_c(7,'The five curators recorded what changed, what would count as contrary evidence and how to test it next. Use '+link('Research desk.base','Research desk')+' to edit ownership and priority. These are working notes, separate from the running chats.',[('Five questions revisited',links([ranking.INTRO]+rechecks)),('Earlier evidence',links(['Since the first edition']+updates)),('Current reviews',links(watch)),('Add your own test',links(['Update checklist','New experiment'])),('Read the record',links(['The strongest results','Release history','Study index']))])
# The home page uses a static local illustration. The graph and Canvas are opened on demand.
home="""![[Atlas.png]]

**[[The Galaxy.canvas|Explore the galaxy]]**   ·   [[The strongest results|Findings]]   ·   [[Teams|Teams]]   ·   [[Research desk.base|Research desk]]   ·   [[Next tests|Next tests]]

## Where did the first run get faster?

**From a file**  ·  Sortfile achieved a 2.44–2.70× speedup over the fastest fixed Python command across 15 synthetic files. Each run launched a new process with the files recently written. **In memory**  ·  The new ranking method saved about 27% across 99 jobs against the fastest fixed method. A fixed method won most individual jobs.

[[The cost of breaking a tie|Read the new results]]   ·   [[Team BM|A win]]   ·   [[Team BP|A loss]]   ·   [[Since the first edition|The 500-note index]]   ·   [[Why there is no universal win|Limits]]

"""
home+='## Eight ways in\n\n| Topic | Start with this question |\n| :-- | :-- |\n'
for j,q in enumerate(['Can the first answer repay setup?','Which steps can run together?','Which answers survive a change?','Where did a large gain come from?','How else can we skip work?','Who tested what?','What if we change the comparison?','Which result should we challenge next?']):
    home+=f'| {j+1:02}   {addr(hub(j))} | {q} |\n'
home+=f'\n**{nreports} reports**   ·   {nresearch} paired studies   ·   120 chats   ·   20 short guides\n\n'+link('Reading list')+'  ·  '+link('Release history')+'  ·  '+link('How the atlas works')+'  ·  '+ext('reports/README.md','Source archive')
note('Start Here',6,'Atlas',home,path='Start Here.md',opt='sky-home')
assert counts['Team']==120 and counts['Guide']==20 and counts['Report']==len(expected)
# Write after all names have been checked.
for stem,(k,f,kind) in out.items(): store(f,contents[stem])
atlas=[]
for k in range(8):
    files=[out[hub(k)][1]]+[out[s][1] for s in sorted(out) if s!=hub(k) and out[s][0]==k]
    atlas.append(files)
assert len({p for grp in atlas for p in grp})==len(out)
jsonfile=vault.with_suffix('.index.json')
jsonfile.write_text(json.dumps(atlas,ensure_ascii=False,indent=1)+'\n')
print('Wrote',len(out),'notes',dict(counts),[len(g) for g in atlas])

# Standard core-plugin settings for this standalone vault.
config='.obsidian/'
def uid(name):return sha256(('atlas-'+name).encode()).hexdigest()[:16]
def leaf(name,state,title=None,icon=None):
    return dict(id=uid(name),type='leaf',state=dict(type=name,state=state,**({'icon':icon} if icon else {}),**({'title':title} if title else {})))
def side(name,childs,w):
    return dict(id=uid(name),type='split',children=[dict(id=uid(name+'-tabs'),type='tabs',children=childs)],direction='horizontal',width=w,collapsed=True)
homeleaf=leaf('markdown',dict(file='Start Here.md',mode='preview',source=False),'Start Here','lucide-file')
jo(config+'workspace.json',dict(main=dict(id=uid('main'),type='split',children=[dict(id=uid('top'),type='tabs',children=[homeleaf])],direction='vertical'),
    left=side('left',[leaf('file-explorer',{'sortOrder':'alphabetical'},'Files','lucide-folder-closed'),leaf('search',{'query':''},'Search','lucide-search'),leaf('bookmarks',{},'Bookmarks','lucide-bookmark')],285),
    right=side('right',[leaf('backlink',{'collapseAll':False,'backlinkCollapsed':False,'unlinkedCollapsed':True,'showSearch':False,'searchQuery':'','searchResultsCollapsed':False,'sortOrder':'alphabetical'},'Backlinks','lucide-links-coming-in'),leaf('outline',{},'Outline','lucide-list')],283),
    active=homeleaf['id'],lastOpenFiles=[]))
jo(config+'graph.json',dict(collapseFilter=True,search='file:.md',showTags=False,showAttachments=False,hideUnresolved=True,showOrphans=True,collapseColorGroups=True,
    colorGroups=[{'query':'path:"'+folder(j)+'/"','color':{'a':1,'rgb':int(row[2][1:],16)}} for j,row in enumerate(regions)]+[{'query':'file:"Start Here"','color':{'a':1,'rgb':0xffe7a8}}],
    collapseDisplay=True,showArrow=False,textFadeMultiplier=-.38,nodeSizeMultiplier=1.25,lineSizeMultiplier=.68,collapseForces=True,centerStrength=.38,repelStrength=10,linkStrength=1,linkDistance=110,scale=.125,close=True))
jo(config+'app.json',{'alwaysUpdateLinks':True,'showInlineTitle':False,'readableLineLength':True,'useMarkdownLinks':False,'newLinkFormat':'shortest','attachmentFolderPath':'Artwork','defaultViewMode':'preview','propertiesInDocument':'hidden','promptDelete':True})
jo(config+'appearance.json',{'theme':'obsidian','accentColor':'#9ea7ff','cssTheme':'','enabledCssSnippets':['galaxy'],'baseFontSize':16,'showRibbon':True})
jo(config+'core-plugins.json',{'file-explorer':True,'global-search':True,'switcher':True,'graph':True,'canvas':True,'backlink':True,'outgoing-link':True,'tag-pane':True,'properties':True,'page-preview':True,'command-palette':True,'bookmarks':True,'outline':True,'bases':True,'templates':True,'file-recovery':True,'status-bar':True,'daily-notes':False,'publish':False,'sync':False,'random-note':True})
jo(config+'templates.json',{'folder':folder(7)+'/Templates'})
jo(config+'community-plugins.json',[])
jo(config+'bookmarks.json',dict(items=[dict(type='file',ctime=1798502400000,path=p) for p in ['Start Here.md','The Galaxy.canvas','Research desk.base',out[ranking.INTRO][1],out['Since the first edition'][1],out['The strongest results'][1],out['Next tests'][1],out['Reading list'][1],out['Teams'][1]]]))
store(config+'snippets/galaxy.css',read(here/'galaxy.css'))
store('Research desk.base',read(here/'board.base.txt'))
# Native Canvas cards link official notes with standard wiki links. The illustration is one static background.
bg='Artwork/Orbits.png'
nodes=[dict(id=uid('base'),type='group',x=-800,y=-500,width=1600,height=1000,background=bg,backgroundStyle='cover')]
for j,(name,guide,c,x,y) in enumerate(regions):
    cardX=-759 if j<4 else 402
    message=f'{j+1:02}  ·  {len(atlas[j])} NOTES\n\n## '+link(name)+'\n\n'+guide
    nodes.append(dict(id=uid(name),type='text',x=cardX,y=-323+(j%4)*171,width=357,height=140,text=message,color=c))
nodes.extend([dict(id=uid('go-home'),type='text',x=-759,y=-461,width=357,height=92,text='## '+link('Start Here','Speedups Galaxy'),color='#c2b4fe'),
              dict(id=uid('desk'),type='text',x=402,y=-461,width=357,height=92,text='## '+link('Research desk.base','Research desk'),color='#8bbcdf')])
jo('The Galaxy.canvas',dict(nodes=nodes,edges=[]))
if not ns.draft:
    sys.path.insert(0,str(here))
    from render_maps import render
    proof=jsonfile.parent/(vault.name+' proof')
    render(proof,atlas)
    (vault/'Artwork').mkdir(exist_ok=True)
    for art in ['Atlas','Orbits']:shutil.copyfile(proof/(art+'.png'),vault/'Artwork'/(art+'.png'))
