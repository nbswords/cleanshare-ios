"""Pipe pairs of original and expected URLs on stdin. No share tokens saved."""
from html import unescape
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.error import HTTPError
import re
import sys
from check import run


class Manual(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def get(url, host, method):
    for _ in range(6):
        assert urlsplit(url).scheme == 'https' and urlsplit(url).netloc == host
        request = Request(url, method=method, headers={
            'User-Agent': 'Shortcuts/3610.0.3.1 CFNetwork/1568.300.101 Darwin/24.2.0'})
        try:
            response = build_opener(Manual).open(request, timeout=12)
        except HTTPError as error:
            response = error
        with response:
            if response.status in (301, 302, 303, 307, 308):
                url = urljoin(url, response.headers['Location'])
                continue
            assert response.status == 200, response.status
            if method == 'HEAD':
                return url, None
            body = response.read(2_000_000).decode('utf8', 'replace')
            tag = re.search(r'<link rel="canonical" href="([^"]+)"', body)
            assert tag, 'Missing canonical link'
            return url, unescape(tag[1])
    raise ValueError('Too many redirects')


def verify(original, expected):
    host = urlsplit(original).netloc
    assert host in ('www.facebook.com', 'www.instagram.com', 'www.threads.com')
    for method in ('HEAD', 'GET'):
        expanded, page = get(original, host, method)
        assert run(original, {original: expanded}) == [expected], (
            method, 'unexpected result', urlsplit(expanded).path[:70])
    final, cleaned_page = get(expected, host, 'GET')
    assert page == cleaned_page, 'Content mismatch'
    assert urlsplit(cleaned_page).netloc == host
    assert run(expected, {}) == [expected]
    print('PASS', expected, 'HEAD + GET, canonical match', flush=True)


if __name__ == '__main__':
    failures = 0
    for i, pair in enumerate(sys.stdin, 1):
        try:
            verify(*pair.split())
        except Exception as error:
            print('FAIL', i, type(error).__name__, error, flush=True)
            failures += 1
    sys.exit(bool(failures))
