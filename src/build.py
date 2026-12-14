"""Build CleanShare using only native Shortcuts actions. No network or signing."""
from pathlib import Path
import plistlib
import uuid

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / 'build' / 'CleanShare.unsigned.shortcut'
actions = []


def uid():
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f'CleanShare/action/{len(actions)}')).upper()


def action(name, label='', **params):
    if label:
        params['UUID'] = uid()
    actions.append(dict(WFWorkflowActionIdentifier='is.workflow.actions.' + name,
                        WFWorkflowActionParameters=params))
    if label:
        return dict(Type='ActionOutput', OutputUUID=params['UUID'], OutputName=label)


def token(ref):
    return dict(WFSerializationType='WFTextTokenAttachment', Value=ref)


def text(ref, prefix=''):
    return dict(WFSerializationType='WFTextTokenString',
                Value=dict(string=prefix + '\ufffc',
                           attachmentsByRange={'{%d, 1}' % len(prefix): ref}))


def branch(ref, yes, no):
    group = str(uuid.uuid5(uuid.NAMESPACE_URL, 'if/' + uid())).upper()

    def control(mode, label='', **params):
        return action('conditional', label, WFControlFlowMode=mode,
                      GroupingIdentifier=group, **params)

    control(0, WFCondition=100, WFInput=dict(Type='Variable', Variable=token(ref)))
    yes()
    control(1)
    no()
    return control(2, 'If Result')


def match(ref, pattern):
    return action('text.match', 'Matches', text=text(ref),
                  WFMatchTextPattern=r'\A(?:' + pattern + r')\z',
                  WFMatchTextCaseSensitive=True)


def replace(ref, pattern, result):
    return action('text.replace', 'Updated Text', WFInput=text(ref),
                  WFReplaceTextFind=r'\A' + pattern + r'\z', WFReplaceTextReplace=result,
                  WFReplaceTextCaseSensitive=True, WFReplaceTextRegularExpression=True)


fb = r'https://(?:www\.|m\.)?facebook\.com/'
ig = r'https://(?:www\.)?instagram\.com/'
th = r'https://(?:www\.)?threads\.(?:net|com)/'
code = r'[A-Za-z0-9_-]+'
user = r'(?!\.)(?![A-Za-z0-9_.]*\.\.)[A-Za-z0-9_.]{1,30}(?<!\.)'
post = r'(?:[0-9]+|pfbid[A-Za-z0-9]+)'
number = r'[0-9]+'
owner = r'[A-Za-z0-9_][A-Za-z0-9_.-]*'
album = r'[a-zA-Z0-9_-]+(?:\.[a-zA-Z0-9_-]+)*'
photo = fb + r'photo(?:\.php)?/?'
story = fb + r'(?:story|permalink)\.php'
watch = fb + r'watch/?'
ig_post = ig + r'(?:' + user + r'/)?p/' + code + '/?'
reserved = ('accounts|explore|direct|login|settings|share|p|reels?|stories|about|'
            'developer|legal|privacy|challenge|oauth|tv|web|api|emails|help|graphql')
profile = ig + '(?!(?i:' + reserved + r')(?=[/?#]|\z))' + user + '/?'
paths = [
    fb + r'(?:groups/' + owner + r'/(?:posts|permalink)|' + owner + r'/posts)/' + post + '/?',
    # Facebook's canonical links can include a percent-encoded title before the ID.
    fb + owner + r'/posts/(?:[A-Za-z0-9_-]|%[A-Fa-f0-9]{2})+/' + number + '/?',
    fb + r'(?:reel|(?:' + owner + r'/)?videos)/' + number + '/?',
    fb + r'(?:' + owner + r'/)?photos/(?:' + album + '/)?' + number + '/?',
    ig + r'(?:' + user + r'/)?reel/' + code + '/?',
    profile, ig_post, th + '@' + user + '/post/' + code + '/?',
]
fragment = r'(?:#[^\s]*)?'
common = (r'(?:utm_[a-zA-Z0-9_]+|fbclid|mibextid|xmt|igsh|igshid|igsi|'
            r'__cft__%5B0%5D|__tn__|rdid|refsrc|ref|sfnsn|sfnsnmo|locale|'
            r'vanity|fs|d|s)=[^&#\s]*')
# IG currently varies the name of its encoded share token. Restrict this
# heuristic to IG content, never to FB IDs or Threads post parameters.
tracking_by_host = {
    fb: '(?:' + common + r'|share_url=[^&#\s]*)',
    th: '(?:' + common + r'|slof=[01])',
    ig: '(?:' + common + r'|[a-z]{4}=[A-Za-z0-9_-]{12,128}(?:%3[Dd]|=){0,2})',
}
shorts = [
    (fb + r'share/(?:[prv]/)?' + code + r'/?|https://fb\.watch/' + code + '/?', fb),
    (ig + r'share/(?:(?:p|reel|r)/)?' + code + '/?', ig),
    (th + '(?:t|share)/' + code + '/?', th),
]


def resolve(ref, index=0):
    if index == len(shorts):
        return action('gettext', 'Text', WFTextActionText=text(ref))
    short, host = shorts[index]
    candidate = match(ref, '(?:' + short + r')(?:\?[^\s#]*)?' + fragment)

    def expand():
        expanded = action('url.expand', 'Expanded URL', URL=text(candidate))
        match(expanded, host + r'[^\s\\]{1,4096}')

    return branch(candidate, expand, lambda: resolve(ref, index + 1))


def clean(ref):
    # Consume the entire query. Mandatory content fields may occur in either
    # order, but each must occur exactly once. Unknown fields fail closed.
    outputs = list(paths)
    for path, key, value, extra, other in [
        (photo, 'fbid', number, 'set', album),
        (story, 'story_fbid', post, 'id', number),
        (watch, 'v', number, '', ''),
        (ig_post, 'img_index', '[1-9][0-9]*', '', ''),
    ]:
        tracking = tracking_by_host[ig if path == ig_post else fb]
        left = '(' + path + r')\?(?:' + tracking + '&)*'
        right = '(?:&' + tracking + ')*' + fragment
        field = key + '=(' + value + ')'
        result = '$1?' + key + '=$2'
        canonical = path + r'\?' + key + '=' + value
        if extra:
            middle = '&(?:' + tracking + '&)*'
            second = extra + '=(' + other + ')'
            ref = replace(ref, left + field + middle + second + right, result + '&' + extra + '=$3')
            ref = replace(ref, left + second + middle + field + right,
                          '$1?' + key + '=$3&' + extra + '=$2')
            canonical += '(?:&' + extra + '=' + other + ')?'
        ref = replace(ref, left + field + right, result)
        outputs.append(canonical)
    for host, tracking in tracking_by_host.items():
        templates = '|'.join(path for path in paths if path.startswith(host))
        ref = replace(ref, '(' + templates + r')(?:\?' + tracking +
                      '(?:&' + tracking + ')*)?' + fragment, '$1')
    return match(ref, '|'.join(outputs))


def build():
    actions.clear()
    source = action('getclipboard', 'Clipboard')
    urls = action('detect.link', 'URLs', WFInput=text(source))
    single = match(urls, r'(?=.{1,4096}\z)https://[^\s\\]+')
    destination = resolve(single)
    result = clean(destination)

    def success():
        output = action('gettext', 'Text', WFTextActionText=text(result))
        action('setclipboard', 'Clipboard', WFInput=token(output))
        action('showresult', Text=text(output, '已複製連結\n'))

    def failure():
        short = match(single, '(?:' + shorts[0][0] + r')(?:\?[^\s#]*)?' + fragment)

        def fb_error():
            unresolved = match(destination, '(?:' + shorts[0][0] + r')(?:\?[^\s#]*)?' + fragment)
            branch(unresolved,
                   lambda: action('showresult', Text='FB01：Facebook 未展開短網址。請用瀏覽器開啟原始貼文，複製網址後再啟動 CleanShare。剪貼簿未變更。'),
                   lambda: action('showresult', Text='FB02：無法辨識 Facebook 轉址後的貼文。剪貼簿未變更。'))

        branch(short, fb_error, lambda: action('showresult', Text=(
            '未更動剪貼簿。請複製單一 Facebook、Instagram 或 Threads 貼文網址，再執行捷徑。'
            '若為短網址，請先開啟原始貼文再複製網址。')))

    branch(result, success, failure)
    return dict(WFWorkflowActions=actions, WFWorkflowClientVersion='5114.0.8.3',
                WFWorkflowMinimumClientVersion=900, WFWorkflowMinimumClientVersionString='900',
                WFWorkflowIcon=dict(WFWorkflowIconStartColor=463140863, WFWorkflowIconGlyphNumber=59685),
                WFWorkflowTypes=['WFWorkflowTypeShowInSearch'],
                WFWorkflowInputContentItemClasses=['WFURLContentItem', 'WFStringContentItem'],
                WFWorkflowImportQuestions=[], WFWorkflowOutputContentItemClasses=[],
                WFWorkflowHasShortcutInputVariables=False, WFWorkflowHasOutputFallback=False,
                WFQuickActionSurfaces=[])


if __name__ == '__main__':
    FILE.parent.mkdir(exist_ok=True)
    FILE.write_bytes(plistlib.dumps(build(), fmt=plistlib.FMT_BINARY))
    print(FILE.name, len(actions), 'actions')
