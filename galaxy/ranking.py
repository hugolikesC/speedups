"""Add the ranking experiments to the offline team directory from archived data."""

import ast
from collections import defaultdict
import json
from statistics import median

LOC = 'benchmarks/accelerator/'
INTRO = 'The cost of breaking a tie'
VERSIONS = ('313', '315')


def load(path):
    return json.loads(path.read_bytes())


def literal(path, name):
    """Read text constants from published files without running any of the studies."""
    for line in ast.parse(path.read_text(encoding='utf-8')).body:
        if (isinstance(line, ast.Assign) and len(line.targets) == 1
                and isinstance(line.targets[0], ast.Name) and line.targets[0].id == name):
            text = ast.literal_eval(line.value)
            assert type(text) is str and '[[' not in text
            return text
    raise ValueError((path, name))


def medians(order, rows):
    values = defaultdict(list)
    assert len(rows) == len(order)
    for sequence, times in zip(order, rows):
        assert len(sequence) == len(times)
        for key, ns in zip(sequence, times):
            assert type(ns) is int and ns > 0
            values[key].append(ns)
    assert all(len(series) == len(order) for series in values.values())
    return {name: median(series) for name, series in values.items()}


def request(k):
    return 'all rows' if k is None else f'{k:,} rows' if k != 1 else '1 row'


class Evidence:
    def __init__(self, root, ext, local, link):
        self.base = root / LOC
        self.ext, self.local, self.link = ext, local, link
        self.jobs = {}
        self.times = {}
        self.best = {}
        for folder in ('rank-route', 'tie-specialists', 'rank-launch', 'frontier'):
            path = self.base / folder
            plan = load(path / 'jobs.json')
            tasks = []
            for case in plan.get('cases', plan.get('jobs')):
                if folder == 'rank-route':
                    tasks.append(((case['panel'], case['code']), case))
                elif folder == 'tie-specialists':
                    for job in case['tasks']:
                        tasks.append(((case['code'], job['limit']), {**case, **job}))
                elif folder == 'rank-launch':
                    tasks.append(((case['code'], case['output_sha']), case))
                else:
                    tasks.append(((case['code'], case['n']), case))
            assert len(tasks) == len(dict(tasks))
            self.jobs[folder] = dict(tasks)
            for v in VERSIONS:
                raw = load(path / f'py{v}.json')['data']
                assert len(raw) == len(tasks)
                table = {}
                for (key, job), (a, b, rows) in zip(tasks, raw):
                    assert (a, b) == key
                    table[key] = medians(job['rounds'], rows)
                self.times[folder, v] = table
                if folder == 'rank-route':
                    keys = [k for k in table if k[0] == 'Natural']
                    assert len(keys) == 99
                    controls = [name for name in table[keys[0]] if name != 'Automatic']
                    assert len(controls) == 6
                    self.best[v] = min(controls, key=lambda m: sum(table[k][m] for k in keys))

    def report(self, study, text):
        return self.local(LOC + study + '/SUMMARY.md', text)

    def original(self, path, title):
        return self.ext(LOC + path, title)

    def application(self, code):
        key = 'Natural', code
        job = self.jobs['rank-route'][key]
        title = job['title']
        source = f'rank-route/new/{code}.py'
        columns = ['field index ' + str(x) if x is not None else 'a calculated key'
                   for x in job['fields']]
        text = (f'## {title}\n\n' + literal(self.base / source, 'DESCRIPTION') +
                f"\n\nThe request asks for **{request(job['limit'])}** from a set of 4,096. "
                f"The first rule uses {columns[0]}. The second uses {columns[1]}. "
                f"The package chose **{job['route']}**. "
                f"The second key was needed for {job['required']:,} of the rows.\n\n"
                'The table gives medians in microseconds from 14 calls with rows in memory. '
                'The control was the fastest fixed method across all 99 applications on that build. '
                'A ratio above one favors the automatic method.\n\n'
                '| Python | Control | Control µs | Automatic µs | Ratio |\n'
                '| :-- | :-- | --: | --: | --: |\n')
        props = {'application': title, 'choice': job['route'], 'tie_rows': job['required']}
        for v in VERSIONS:
            t = self.times['rank-route', v][key]
            control = self.best[v]
            ratio = t[control] / t['Automatic']
            props['ratio_' + v] = round(ratio, 4)
            text += (f"| 3.{v[1:]} | {control} | {t[control]/1e3:.3f} | "
                     f"{t['Automatic']/1e3:.3f} | {ratio:.4f}× |\n")
        text += ('\n' + self.report('rank-route', 'All 99 applications') + '  ·  ' +
                 self.original(source, 'Generator') + '  ·  ' +
                 self.original('rank-route/RESULTS.md', 'All medians'))
        specialist = f'tie-specialists/entries/{code}.py'
        entry = self.jobs['tie-specialists'][code, 16]
        text += ('\n\n## The earlier specialist\n\n**' + entry['title'] + '**\n\n' +
                 literal(self.base / specialist, 'IDEA') +
                 '\n\nThis earlier task used a different application with 2,048 rows. '
                 'The ratios below divide Native time by the tailored Python method’s time. '
                 'Above one favors the specialist.\n\n'
                 '| Request | Python 3.13 | Python 3.15 |\n| :-- | --: | --: |\n')
        for k in (16, None):
            samples = [self.times['tie-specialists', v][code, k] for v in VERSIONS]
            values = [f"{t['Native']/t['Specialist']:.3f}×" for t in samples]
            text += f'| {request(k)} | ' + ' | '.join(values) + ' |\n'
        task = next((self.base / 'ties/cases').glob(f'*/{code}.py')).relative_to(self.base)
        text += ('\n' + self.report('tie-specialists', 'What changed with domain knowledge') +
                 '  ·  ' + self.original(task.as_posix(), 'Earlier application') +
                 '  ·  ' + self.original(specialist, 'Specialist code') + '  ·  ' +
                 self.link(INTRO, 'Ranking guide'))
        return text, props

    def launch(self, code):
        key = next(key for key in self.jobs['rank-launch'] if key[0] == code)
        job = self.jobs['rank-launch'][key]
        spec = load(self.base / 'rank-launch/inputs' / (code + '.json'))
        entry = f'ties/entries/{code}/README.md'
        title = (self.base / entry).read_text().splitlines()[0].removeprefix('# ')
        panel = self.jobs['frontier'][code, 4096]
        text = (f"## {job['title']}\n\n{spec['task']}\n\n"
                f"The {job['input_bytes']:,}-byte file has 32,768 records. The request is for "
                f"{request(job['limit'])}. The table shows the original process-launch medians "
                "in milliseconds. File and Sortfile are the two specialized commands. EagerCLI "
                "uses the same executable as Sortfile and folds every first label.\n\n"
                "| Python | File | EagerCLI | Sortfile |\n| :-- | --: | --: | --: |\n")
        for v in VERSIONS:
            t = self.times['rank-launch', v][key]
            text += (f"| 3.{v[1:]} | {t['File']/1e6:.3f} | {t['EagerCLI']/1e6:.3f} | "
                     f"{t['Sortfile']/1e6:.3f} |\n")
        text += ('\n' + self.report('rank-launch', 'End-to-end results') + '  ·  ' +
                 self.original('rank-launch/inputs/' + code + '.json', 'Example data') + '  ·  ' +
                 self.original('rank-launch/REPEAT.md', 'Lighter Python repeat') +
                 '\n\n## A different application in memory\n\n**' + panel['title'] +
                 '**\n\n' + literal(self.base / 'frontier' / panel['source'], 'DESCRIPTION') +
                 '\n\nThis was one of the 15 new examples in the column experiment. ' +
                 self.report('frontier', 'Where the methods changed places') + '  ·  ' +
                 self.original('frontier/' + panel['source'], 'Application source') +
                 '\n\n## Earlier portable entry\n\n' + self.original(entry, title) + '  ·  ' +
                 self.report('ties', 'How the original candidates compared') + '  ·  ' +
                 self.link(INTRO, 'Ranking guide'))
        return text


def teaching(base, inputs, code, note, heading, team, label, link, report):
    """Keep the initial question, subsequent evidence and proposed next test together."""
    a = load(base / 'ties/lessons' / (code + '.json'))
    b = load(base / 'ties/updates' / (code + '.json'))
    c = load(inputs / (code + '.json'))
    demo, update = label(a['title']), label(b['title'])
    lesson = heading(a['title']) + '**' + a['question'] + '**\n\n' + a['explanation']
    lesson += ('\n\n> [!warning] Limits\n> ' + a['caveat'] + '\n\n## Try it\n\n' +
               a['next_test'] + '\n\n' + link(update, 'See the experiment') + '  ·  ' +
               report('ties', 'The portable comparison'))
    nav = link(INTRO) + '  ·  ' + link(team(code))
    note(demo, 1, 'Lesson', lesson, section='Examples', foot=nav,
         props={'owner': code}, origin=LOC+'ties/lessons/'+code+'.json')
    study = {'CV': 'rank-launch', 'CY': 'frontier'}.get(code, 'tie-boundaries')
    start = 'ties' if code == 'CV' else 'native-ties'
    body = (heading(b['title']) + link(team(code)) + '  ·  ' + link(demo, 'Worked example') +
            '\n\n' + b['finding'] + '\n\n> [!warning] Timing boundary\n> ' + b['caveat'] +
            '\n\n## What we asked next\n\n' + b['next_test'] + '\n\n## What happened\n\n' +
            c['answer'] + '\n\n' + c['lesson'] + '\n\n' +
            report(start, 'Original comparison') + '  ·  ' + report(study, 'Follow-up evidence') +
            '\n\n## Next question\n\n- [ ] ' + c['challenge'] + '\n\n' + c['metric'])
    note(update, 7, 'Update', body, section='Updates', foot=nav,
         props={'owner': code, 'published': '2026-12-30', 'next_step': c['challenge']},
         origin=LOC+'ties/updates/'+code+'.json')
    return demo, update
