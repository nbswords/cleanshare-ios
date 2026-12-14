"""Windows test harness. Run after python src/build.py from the repo root."""
import ctypes as c
from functools import lru_cache
from pathlib import Path
import plistlib
import re
import sys
from itertools import permutations
import lzfse

root = Path(__file__).resolve().parents[1]
signed = (root / ('build/CleanShare.candidate.shortcut' if '--candidate' in sys.argv
                  else 'CleanShare.shortcut')).read_bytes()
assert signed.startswith(b'AEA1')
raw = lzfse.decompress(signed[re.search(b'bvx[12n-]', signed).start():])
workflow = plistlib.loads(raw[raw.index(b'bplist00'):])
original = plistlib.loads((root / 'build' / 'CleanShare.unsigned.shortcut').read_bytes())
original['WFWorkflowClientVersion'] = workflow['WFWorkflowClientVersion']
assert workflow == original, 'Signer changed the workflow'
actions = workflow['WFWorkflowActions']
assert set(workflow['WFWorkflowInputContentItemClasses']) == {'WFURLContentItem', 'WFStringContentItem'}
assert 'ActionExtension' not in workflow['WFWorkflowTypes']
assert not workflow['WFWorkflowHasShortcutInputVariables']
assert 'ExtensionInput' not in repr(actions)
assert actions[0]['WFWorkflowActionIdentifier'] == 'is.workflow.actions.getclipboard'
assert sum(a['WFWorkflowActionIdentifier'].endswith('.setclipboard') for a in actions) == 1


def validate_refs(value, defined):
    if isinstance(value, dict):
        if 'OutputUUID' in value:
            assert value['OutputUUID'] in defined, 'Missing or forward reference'
        if 'attachmentsByRange' in value:
            offsets = {f'{{{i}, 1}}' for i, ch in enumerate(value['string']) if ch == '\ufffc'}
            assert offsets == set(value['attachmentsByRange'])
        for item in value.values():
            validate_refs(item, defined)
    elif isinstance(value, list):
        for item in value:
            validate_refs(item, defined)


defined = set()
for item in actions:
    params = item['WFWorkflowActionParameters']
    validate_refs(params, defined)
    if 'UUID' in params:
        assert params['UUID'] not in defined
        defined.add(params['UUID'])

# Exercise the literal ICU patterns and $n replacement strings in the signed file.
icu = c.CDLL('icu')
ptr, integer, string = c.c_void_p, c.c_int32, c.c_wchar_p
err = c.POINTER(integer)


def api(name, result, *args):
    fn = getattr(icu, 'uregex_' + name)
    fn.restype = result
    fn.argtypes = [ptr, *args, err]
    return fn


compile_pattern = api('open', ptr, integer, integer, ptr)
set_text = api('setText', None, string, integer)
matches = api('matches', c.c_int8, integer)
sub = api('replaceAll', integer, string, integer, string, integer)


@lru_cache(None)
def pattern(s):
    status = integer()
    rx = compile_pattern(c.c_wchar_p(s), -1, 0, None, c.byref(status))
    assert status.value <= 0 and rx, (status.value, s)
    return rx


def regex(s, value, replacement=None):
    rx = pattern(s)
    status = integer()
    buf = c.create_unicode_buffer(value)
    set_text(rx, buf, -1, c.byref(status))
    if replacement is None:
        result = value if matches(rx, 0, c.byref(status)) else ''
    else:
        out = c.create_unicode_buffer(16384)
        sub(rx, replacement, -1, out, len(out), c.byref(status))
        result = out.value
    assert status.value <= 0, (status.value, s)
    return result


def run(clipboard, redirects, diagnostic=None):
    values, stack, writes, calls, messages = {}, [], [], [], []
    active, last = True, ''

    def read(obj):
        if isinstance(obj, str):
            return obj
        ref = obj['Value']
        if 'attachmentsByRange' in ref:
            ref = next(iter(ref['attachmentsByRange'].values()))
        return values[ref['OutputUUID']]

    for item in actions:
        op = item['WFWorkflowActionIdentifier'].removeprefix('is.workflow.actions.')
        p = item['WFWorkflowActionParameters']
        if op == 'conditional':
            mode, group = p['WFControlFlowMode'], p['GroupingIdentifier']
            if mode == 0:
                assert p['WFCondition'] == 100
                stack.append((active, group))
                active = active and bool(read(p['WFInput']['Variable']))
            elif mode == 1:
                assert stack[-1][1] == group
                active = stack[-1][0] and not active
            else:
                active, start = stack.pop()
                assert group == start
                if active:
                    values[p['UUID']] = last
            continue
        if not active:
            continue
        if op == 'gettext':
            last = read(p['WFTextActionText'])
        elif op == 'getclipboard':
            last = clipboard
        elif op == 'detect.link':
            # Approximate iOS URL detection and list-to-text conversion.
            last = '\n'.join(re.findall(r'https?://\S+', read(p['WFInput'])))
        elif op == 'text.match':
            last = regex(p['WFMatchTextPattern'], read(p['text']))
        elif op == 'text.replace':
            last = regex(p['WFReplaceTextFind'], read(p['WFInput']), p['WFReplaceTextReplace'])
        elif op == 'url.expand':
            url = read(p['URL'])
            calls.append(url)
            last = redirects[url]
        elif op == 'setclipboard':
            writes.append(read(p['WFInput']))
        elif op == 'showresult':
            messages.append(read(p['Text']))
        else:
            raise AssertionError(op)
        if 'UUID' in p:
            values[p['UUID']] = last
    assert not stack and len(messages) == 1 and calls == list(redirects)
    if diagnostic:
        assert messages[0].startswith(diagnostic), messages
    if writes:
        assert writes == [messages[0]]
    return writes


F = 'https://www.facebook.com/'
I = 'https://www.instagram.com/'
T = 'https://www.threads.com/'
cases = []


def case(url, expected=None, expanded=None):
    cases.append((url, expected, {url: expanded} if expanded is not None else {}))


for path in ['person/posts/pfbidAB12', 'person/posts/123', 'groups/12/posts/33/',
             'groups/demo/permalink/45/', 'reel/124', 'person/videos/789/',
             'person/photos/a.11/222/', 'person/photos/333', 'photos/444/']:
    case(F + path + '?mibextid=abc&fbclid=test#x', F + path)
case(F+'photo.php?set=a.22&fbclid=X&fbid=111', F+'photo.php?fbid=111&set=a.22')
case(F+'photo/?fbid=111&set=pcb.32&mibextid=abc', F+'photo/?fbid=111&set=pcb.32')
case(F+'photo?fbid=555&ref=share', F+'photo?fbid=555')
case(F+'story.php?id=55&story_fbid=pfbidABC&mibextid=T', F+'story.php?story_fbid=pfbidABC&id=55')
case(F+'permalink.php?story_fbid=23&id=55&fbclid=A', F+'permalink.php?story_fbid=23&id=55')
case(F+'watch/?v=77&fbclid=x', F+'watch/?v=77')
case('https://m.facebook.com/story.php?story_fbid=123&mibextid=A',
     'https://m.facebook.com/story.php?story_fbid=123')
case(F+'share/p/abc/?mibextid=x', F+'photo.php?fbid=1', F+'photo.php?fbid=1&fbclid=X')
case(F+'share/r/abc/', F+'reel/123', F+'reel/123?mibextid=X')
case('https://fb.watch/abc/', F+'watch/?v=4', F+'watch/?v=4')
for path in ['p/AbC-_/', 'demo.name/p/AbC/', 'reel/AbC1/', 'demo.name/']:
    case(I + path + '?igsh=abc==&utm_source=ig_web_copy_link#abc', I+path)
case(I+'p/A/?igsh=a&img_index=3&igsi=x', I+'p/A/?img_index=3')
case(I+'p/B/?img_index=2&igshid=x', I+'p/B/?img_index=2')
case(I+'share/reel/XYZ/', I+'reel/ABC/', I+'reel/ABC/?igsh=z')
case(I+'share/XYZ/', I+'p/ABC/', I+'p/ABC/?igsh=z')
for host in [T, 'https://threads.net/', 'https://www.threads.net/', 'https://threads.com/']:
    url = host + '@demo.name/post/ABC-_'
    case(url+'?xmt=TEST#test', url)
    case(url+'/#test', url+'/')
case(T+'t/XYZ', T+'@demo/post/ABC', T+'@demo/post/ABC?xmt=abc')
case('Shared post\n' + I+'p/C/?igsh=a', I+'p/C/')
case(F+'photo/?set=gm.987&fbid=333&mibextid=Z', F+'photo/?fbid=333&set=gm.987')
case(F+'photo.php?fbid=444&set=pcb.555#photo', F+'photo.php?fbid=444&set=pcb.555')
case(F+'photo.php?fbid=445&set=pcb.555#photo', F+'photo.php?fbid=445&set=pcb.555')
case(F+'share/XYZ/', F+'person/photos/a.11/22/', F+'person/photos/a.11/22/?fbclid=A')
case(I+'share/p/A/', I+'p/C/?img_index=4', I+'p/C/?img_index=4&igsh=xyz')
case(I+'p/C/?img_index=1#media', I+'p/C/?img_index=1')
case(T+'@artist/post/photo_01?xmt=share', T+'@artist/post/photo_01')
case(T+'@artist/post/album_02?utm_source=ig#media', T+'@artist/post/album_02')
case('https://cdn.example.org/photo.jpg')
case(F+'photo.php?fbid=1&set=a.2&set=a.3')
case(I+'p/C/?img_index=2x')
case(I+'p/C/?img_index=2'+'\n'+I+'p/C/?img_index=3')
for url in [F+'photo.php?set=a.2', F+'photo/?fbid=1&fbid=2', F+'story.php?story_fbid=12x',
            F+'story.php?story_fbid=1&id=2&id=3', F+'watch/?x=1', F+'login/?next=123',
            I+'p/A/?img_index=0', I+'p/A/?img_index=2&img_index=3', I+'explore/',
            I+'direct/', I+'stories/demo/12/', I+'reel/AA/?unknown=1',
            T+'login?next=ABC', T+'@user/post/XX?unknown=1', T+'@demo/post/',
            'https://www.instagram.com.example.org/p/X/', 'https://www.facebook.com@other.com/reel/3',
            'http://instagram.com/p/X/', I+'p/A/ '+F+'reel/2', 'no links', '',
            I+'p/'+'a'*4100]:
    case(url)
for url, destination in [(F+'share/v/X', I+'p/A/'), (I+'share/Y', I+'accounts/login/'),
                         (T+'t/Z', T+'t/Z'), (F+'share/p/A', ''), (I+'share/p/X', 'https://example.org/')]:
    case(url, None, destination)

# Exercise every permutation of these content fields and real-world tracking
# field shapes. Share tokens and IDs here are synthetic.
for start, route, fields, noise in [
    (F+'share/p/X/', F+'story.php', ['story_fbid=123', 'id=567'], ['mibextid=X', 'rdid=Y', 'share_url=https%3A%2F%2Fexample.org%2F']),
    (F+'share/p/Y/', F+'permalink.php', ['story_fbid=pfbidAbc123', 'id=567'], ['rdid=Y','share_url=URL']),
    (F+'share/p/Z/', F+'photo/', ['fbid=33','set=pcb.12'], ['rdid=X','mibextid=Y','share_url=URL']),
    (F+'share/r/X/', F+'reel/123/', [], ['fs=e','mibextid=X','rdid=Y','share_url=URL']),
    (F+'share/v/X/', F+'watch/', ['v=567'], ['mibextid=X','rdid=Y','share_url=URL']),
    (I+'share/A/', I+'p/Ab_c-/', ['img_index=2'], ['fqnt=NzNhZmhzdjF1M3Nz','utm_source=X']),
    (I+'share/B', I+'reel/ABC/', [], ['cnvx=MW9uZ2IyajkyNG5oZw%3D%3D','igsh=X']),
    (T+'share/_X', T+'@a.b/post/ABC', [], ['xmt=X','slof=1']),
    ('https://threads.net/share/XY', T+'@abc/post/DEF', [], ['xmt=X','slof=1']),
]:
    clean_url = route + ('?' + '&'.join(fields) if fields else '')
    for parts in permutations(fields + noise):
        destination = route + '?' + '&'.join(parts)
        case(start, clean_url, destination)
        case(destination, clean_url)
    for field in fields:
        key = field.partition('=')[0]
        for invalid in ['', '0xZZ', 'a/b', '%26id%3D8']:
            if key == 'set' and invalid == '0xZZ':
                continue
            case(start, None, clean_url.replace(field, key+'='+invalid))
        case(start, None, clean_url+'&'+field)
    for bad in [start, '', 'https://example.org/', route+'?unknown=1', F+'login/', I+'accounts/login/']:
        case(start, None, bad)
case(F+'user/posts/%E6%88%BF-a/123/?fbclid=Y', F+'user/posts/%E6%88%BF-a/123/')
case(I+'reel/X/?abcd=short')
case(T+'@demo/post/X?abcd=NzNhZmhzdjF1M3Nz')
case(I+'p/X/?slof=1')
case(F+'story.php?share_url=https%3A%2F%2Fexample.org%2F')
checks = 0
probe = F+'share/p/TEST/'
for response, reason in [(probe, 'FB01'), (F+'login/', 'FB02'), ('', 'FB02')]:
    assert not run(probe, {probe: response}, reason)
    checks += 1
for url, expected, redirects in cases:
    got = run(url, redirects)
    assert got == ([expected] if expected else []), (url[:120], expected, got)
    checks += 1
    if expected:
        assert run(expected, {}) == [expected], expected
        checks += 1
print(f'PASS: {len(cases)} synthetic cases, {checks} simulated runs, {len(actions)} signed actions')
