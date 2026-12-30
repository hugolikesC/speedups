"""Compile the curated paths, independent of the measured source artifacts."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / 'input' / 'edition4'
PAPER = INPUT / 'reading'
ACTIONS = {
    'Skip': ('Skip unnecessary work', 'Which records can you leave untouched?'),
    'Share': ('Share earlier results', 'When do different requests have a common answer?'),
    'Prepare': ('Reduce setup time', 'How much do you pay before the first answer?'),
    'Order': ('Choose the order', 'Which step should run first?'),
    'Move': ('Move fewer bytes', 'Where are records copied, decoded or materialized?'),
    'Check': ('Test a performance claim', 'What would make the result change?'),
}


def alphabetical(n):
    if n == 0:
        return 'LEADER'
    result = ''
    while n:
        n, j = divmod(n-1, 26)
        result = chr(65+j) + result
    return result


def reading(file):
    return (PAPER/file).read_text(encoding='utf-8').strip()


def data(path):
    return json.loads(path.read_bytes())


def frontmatter(contents, stem, **props):
    before, rest = contents[stem].split('\n---\n', 1)
    for key, value in props.items():
        assert '\n'+key+':' not in before
        before += '\n'+key+': '+json.dumps(value, ensure_ascii=False)
    contents[stem] = before+'\n---\n'+rest


def before_navigation(contents, stem, text):
    body, rule, navigation = contents[stem].rpartition('\n---\n')
    assert body and rule and navigation, stem
    contents[stem] = body.rstrip()+'\n\n'+text+'\n\n---\n'+navigation


def opening(contents, stem, text):
    parts = contents[stem].split('\n---\n', 1)
    first, sep, rest = parts[1].lstrip().partition('\n')
    assert first.startswith('# '), (stem, first)
    contents[stem] = parts[0]+'\n---\n\n'+first+'\n\n'+text+'\n\n'+rest.lstrip()


def binder(link, note, out, contents, team, paths, hub, ledger, source):
    # Preserve every old note path. New routes live in three shallow folders.
    regional = [data(INPUT/'groups'/(x+'.json')) for x in ('DZ','EA','EB','EC','ED','EE','EF','EG')]
    def append(section, title, names):
        slot, = [g for g in regional[section] if g['title']==title]
        slot['members'].extend(names)
    def cluster(section, title, purpose, why, members):
        assert members
        regional[section].append(dict(title=title, purpose=purpose, why=why,
                                      pick=members[0], members=members))

    def join(pairs):
        return '  ·  '.join(link(*p) if isinstance(p,tuple) else link(p) for p in pairs)
    def listing(names):
        return '\n'.join('- '+link(name) for name in names)

    static = {'Try a comparison': ('quick.md', 0), 'Choose a tool': ('choose.md', 1),
              'Find a topic': ('find.md', 6), 'Compare two requests': ('compare.md', 6),
              'Record a tiny test': ('example.md', 7)}
    for title, (fn, region) in static.items():
        copy = re.sub(r'^# [^\n]+\n+', '', reading(fn))
        note(title,region,'Path','# '+title+'\n\n'+copy,section='Shortcuts',
             foot=join(['Start Here', 'All topics', 'Guided reading' if region != 7 else 'Update checklist']))
    tour = '# Guided reading\n\nChoose a route. Open the first note and use the back arrow to return for the next question.'
    for i, route in enumerate(data(PAPER/'tours.json'), 1):
        tour+='\n\n## '+str(i)+' · '+route['title']+'\n\n**'+route['audience']+'**  ·  '+route['introduction']+'\n'
        for j, step in enumerate(route['steps'], 1):
            assert step['note'] in out
            tour+='\n'+str(j)+'. '+link(step['note'])+' — '+step['action']
    note('Guided reading',6,'Path',tour,section='Shortcuts',foot=join(['Start Here','Reading list','Find a topic']))

    append(0,'Time the first answer',['Try a comparison'])
    append(1,'Choose a pipeline',['Choose a tool'])
    append(6,'Reading benchmark results',['Find a topic','Compare two requests','Guided reading'])
    append(7,'Plan a fair test',['Record a tiny test'])
    for k, stem, name, result, key in ledger:
        if key == 'rank-prefix':
            append(1,'Break ties in rankings',[stem,paths['benchmarks/accelerator/rank-prefix/SUMMARY.md']])
            before_navigation(contents,'The cost of breaking a tie',link(stem,'Compare the short prefix method')+
                              ' on 24 new applications, including a reverse-ordered rail archive where it lost.')
            before_navigation(contents,paths['benchmarks/accelerator/rank-width/SUMMARY.md'],
                              link(stem,'Next study · What if we compare a short prefix of each key first?'))
        if key == 'work-queues':
            append(3,'Plan a batch of jobs',[stem,paths['benchmarks/accelerator/work-queues/SUMMARY.md']])
            before_navigation(contents,'Teams',link(stem,'How many workers should run at once?'))
            before_navigation(contents,'LEADER','## Decide how many workers to use\n\n'+
                              'For short independent reviews, 24 workers plus a coordinator led batches. '+
                              'Twenty plus a coordinator led queues that were refilled as results arrived. '+
                              'The count depends on the task. '+link(stem,'Compare all 33 runs'))
        if key == 'rank-width':
            append(1,'Break ties in rankings',[stem,paths['benchmarks/accelerator/rank-width/SUMMARY.md']])
            before_navigation(contents,'The cost of breaking a tie','## Follow the same input across twelve limits\n\n'+link(stem,'Read the next experiment')+' to see what happens between 16 rows and the whole list.')

    roles = data(INPUT/'roles.json')
    assert [r['code'] for r in roles]==[alphabetical(i) for i in range(120,151)]
    for r in roles:
        c = r['code']
        body = f"# Team {c}\n\n## {r['name']}\n\n{r['goal']}\n\n"
        body += join([(r['link'],'Open the example'),('Team directory','Directory')])
        body += '\n\n## Try it\n\n'+r['task']
        note(team(c),5,'Team',body,section='Directory',
             foot=join(['Teams', 'Start Here']),props=dict(position=r['idx'],slot=c,role=r['lane'],
             topic=r['name'],status='Reviewed'))
    cluster(5,'Artwork and reading view','Follow the design of the sky, its symbols and the reading layout.',
            'Use the printed names and the numbered links when a chart is small.',[team(r['code']) for r in roles[:10]])
    cluster(5,'Topic editors','Look up the team that organized each of the eight regions.',
            'Each group names one starting note and links every member.',[team(r['code']) for r in roles[10:18]])
    cluster(5,'Navigation and quality','Check the shortcuts, handoffs and editorial tests.',
            'Follow a path to a result and see whether you can get back in a few steps.',[team(r['code']) for r in roles[18:]])
    named = [team(alphabetical(i)) for i in range(151)]
    directory = '# Team directory\n\n'+link('LEADER')+'  ·  '+link('Research desk.base','Open the sortable table')+'\n\n'
    directory += link(paths['benchmarks/accelerator/work-queues/SUMMARY.md'],'Compare active worker counts')+'\n\n'
    directory += 'These are research roles. Editing a page changes only the vault. Use the numeric Order column to keep Z before AA.'
    for i,j,label in [(1,99,'Original researchers'),(100,104,'Curators'),(105,119,'Additional researchers'),
                      (120,129,'Artwork and reading view'),(130,137,'Topic editors'),(138,143,'Navigation'),
                      (144,149,'Organization'),(150,150,'Ranking exercise')]:
        directory+='\n\n## '+label+'\n'
        for a in range(i,j+1,9):
            directory+='\n'+'  ·  '.join(link(named[n], alphabetical(n)) for n in range(a,min(j+1,a+9)))+'\n'
    note('Team directory',5,'Index',directory,foot=join(['Start Here','Teams']))
    append(5,'Team lookup by letter',['Team directory'])
    for i in range(1,100,9):
        stem = alphabetical(i)+'–'+alphabetical(i+8)
        for first, other, label in [('Team group ', 'Ideas ', 'Original proposals'), ('Ideas ', 'Team group ', 'Later applications')]:
            before_navigation(contents,first+stem,link(other+stem,label+' using the same letters')+'. A code can identify different work in another experiment.')
    before_navigation(contents,'Accelerator',link('The cost of breaking a tie','Worked ranking examples')+'  ·  '+link('Choose a tool'))
    before_navigation(contents,'Update checklist',link('Record a tiny test','Complete a practice review'))
    cards = data(INPUT/'reader-index.json')
    assert set(cards)=={p for p in paths if out[paths[p]][2]=='Report'}
    sections = defaultdict(list)
    for origin, d in sorted(cards.items()):
        kind = d['action']
        title = paths[origin]
        assert kind in ACTIONS and d['evidence'] in source(origin)
        sections[kind].append((title, d['question']))
        assert d['vary'] in ('Size', 'Order', 'Repetition', 'Setup', 'Representation', 'Control')
        frontmatter(contents, title, method=kind, question=d['question'], vary=d['vary'])
        before_navigation(contents, title, '> [!sky-note] Try a variation\n> '+d['test']+
                          '\n>\n> '+link(ACTIONS[kind][0], 'Browse related questions'))
    search = '# Find a shortcut\n\nEach question opens a full report. Pick a way to save time or open the Research desk to filter the questions yourself.\n'
    for code, (label, sub) in ACTIONS.items():
        records = sections[code]
        assert records
        search+='\n- **'+link(label)+'**  ·  '+sub+'  ('+str(len(records))+')'
        text = '# '+label+'\n\n'+sub+'  ·  '+join(['Find a shortcut', ('Research desk.base','Question table')])
        for i in range(8):
            matches = [(name,q) for name,q in records if out[name][0]==i]
            if not matches:continue
            text+='\n\n## '+hub(i)+'\n\n'+'\n'.join('- '+link(name,q) for name,q in sorted(matches,key=lambda row:row[1].casefold()))
        note(label,6,'Questions',text,section='Questions',props={'method':code,'size':len(records)},
             foot=join(['Find a shortcut','All topics','Start Here']))
    note('Find a shortcut',6,'Index',search,foot=join(['All topics','Start Here']))
    cluster(6,'Questions by method','Choose a report by the work you hope to save.',
            'Look at the strongest control and the inputs that lost before applying the technique.',
            ['Find a shortcut']+[x[0] for x in ACTIONS.values()])

    cross = '# All topics\n\n'
    cross += '**'+str(sum(map(len,regional)))+' subgroups**  ·  '+join([('Research desk.base','Sort the groups'), 'Find a topic', 'Team directory'])
    cross += '\n\n![[Milestones.png]]\n'
    count = Counter()
    topic_locations = []
    for k, entries in enumerate(regional):
        tag = hub(k)
        plate = f'Map {k+1:02} · {tag}.canvas'
        outline = []
        for i, group in enumerate(entries):
            name,members=group['title'],group['members']
            code=f'{k+1:02}.{i+1:02}'
            assert group['pick'] in members and len(members)==len(set(members))
            for n in members:
                assert n in out and out[n][0]==k,(tag,name,n)
                count[n]+=1
                frontmatter(contents,n,subgroup=name)
                # Place return navigation at the end of each note, outside the source.
                s=contents[n].rstrip()
                footer = s.rsplit('\n', 1)[-1]
                links = [link(name)]
                if not re.search(r'\[\[Start Here(?:\]|\|)', footer):
                    links.append(link('Start Here','Home'))
                contents[n] = s+'  ·  '+'  ·  '.join(links)+'\n'
            outline.append(code+'  ·  **'+link(name)+'**  ·  '+str(len(members)))
            page = '# '+name+'\n\n'+link('Start Here','Home')+'  /  '+link(tag)+'  /  '+code+'  ·  '+link(plate,'Topic map')+'\n\n'
            page+=group['purpose']+'\n\n> [!sky-route] Start with '+link(group['pick'])+'\n> '+group['why']
            page+='\n\n## In this group\n\n'+listing(members)
            prev, nxt=entries[(i-1)%len(entries)],entries[(i+1)%len(entries)]
            page+='\n\n'+link(prev['title'],'← '+prev['title'])+'  ·  '+link(nxt['title'],nxt['title']+' →')
            note(name,k,'Subgroup',page,section='Topics',
                 props={'slot':code,'size':len(members),'purpose':group['purpose']},
                 foot=join([tag,'All topics','Start Here']),opt='sky-subgroup')
        region_open = join([('Start Here','Home'), (plate,'Open this map'), 'All topics'])
        if k==1:region_open+='  ·  '+link('The cost of breaking a tie','Ranking examples')
        if k==5:region_open+='  ·  '+link('Team directory','LEADER to ET')
        region_open+='\n\n'+'\n'.join('- '+t for t in outline)
        opening(contents,tag,region_open)
        cross+=f'\n## {k+1:02} · '+link(tag)+'\n\n'+join([g['title'] for g in entries])+'\n'
        topic_locations.append((plate,entries))
    expected={name for name,(k,p,kind) in out.items() if kind not in ('Subgroup','Constellation','Atlas')}
    assert set(count)==expected and max(count.values())==1,(expected-set(count),set(count)-expected)
    note('All topics',6,'Index',cross,foot=join(['Find a topic','Start Here']))
    return topic_locations


def home_page(total, reports, studies, topics):
    return f"""![[First light.jpg|Speedups Galaxy]]

# Where would you like to start?

- [[The Galaxy.canvas|Explore the galaxy]]
- [[Choose a tool|Choose a tool]]
- [[Try a comparison|Try a comparison]]

## Find your way

- [[All topics|All {topics} subgroups]] · Browse the eight regions in text.
- [[Find a shortcut|Questions by method]] · Find the work you can skip.
- [[Research desk.base|Research desk]] · Sort applications and update reviews.
- [[Team directory|Team directory]] · Find a role from LEADER to ET.

## Follow the evidence

[[Guided reading|Reading paths]]  ·  [[The strongest results|Findings]]  ·  [[Compare two requests|A win and a loss]]  ·  [[Record a tiny test|Add a test]]

**{total} notes**  ·  {reports} reports  ·  {studies} paired studies  ·  [[How the atlas works|About the map]]
"""
