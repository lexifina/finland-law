"""Add the dated versions of Suomen perustuslaki (731/1999) to laki/1999/731/, oldest first, on top of main.

    python -X utf8 tools/constitution/history.py <repo>      (run from the repository root; imports tools/)

Uses this repository's own replay (tools/build.py load_act, replay_all, gate; tools/replay.py): the original statute
from the Statute Book (in force 2000-03-01), then each amending act Finlex lists (596/2007, 802/2007, 1112/2011,
817/2018) applied on its in-force day; the end state must pass the gate against Finlex's current consolidation, or
nothing is written. Each version is one commit, author the act ("731/1999", "596/2007" ...), author date noon Helsinki
on its in-force day, committer Lexifina, committer date now and never before main's, with build.py's own messages.
The last version is written as the files already on main (the current consolidation), so the text on main is
unchanged at the end. Commits with git plumbing on a temporary index; it does not push.
"""
import os, subprocess, sys, time
sys.path.insert(0, 'tools')
import build as B, replay as R

FOLDER = 'laki/1999/731'


class Net:
    """Minimal retrieval for build.fetch when no retrieval module is installed: one request at a time."""
    def retrieve(self, url, f):
        import urllib.request, urllib.error
        time.sleep(0.5)
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}),
                                       timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
            b = None
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b if b is not None else b'\x00404')
        return b


if getattr(B, '_net', None) is None:
    B._net = Net()


def git(repo, *a, inp=None, env=None):
    r = subprocess.run(['git', '-C', repo, *a], input=inp, capture_output=True, env=env)
    if r.returncode:
        sys.exit(r.stderr.decode())
    return r.stdout.decode('utf-8')


def main():
    repo = os.path.abspath(sys.argv[1])
    cfg = {'year': 1999, 'no': '731', 'version': '20180817'}
    d = B.prepare(cfg, False, time.strftime('%Y-%m-%d'))
    d['folder'], d['short'] = FOLDER, 'Perustuslaki'
    head = git(repo, 'rev-parse', 'refs/heads/main').strip()
    floor = int(git(repo, 'log', '-1', '--format=%ct', head))
    on_main = {}
    for n in git(repo, 'ls-tree', '--name-only', head + ':' + FOLDER).split():
        if n.endswith('.md') and n != 'README.md':
            on_main[n] = git(repo, 'show', '%s:%s/%s' % (head, FOLDER, n))
    idx = os.path.join(git(repo, 'rev-parse', '--absolute-git-dir').strip(), 'history.index')
    env = dict(os.environ, GIT_INDEX_FILE=idx)
    ev = d['events']
    for e_i, (day, kind, j, state, keys) in enumerate(ev):
        files = B.files_of(state, d['intro']) if e_i + 1 < len(ev) else on_main
        if kind == 'base':
            msg, name = B.base_message(d, d['title']), '731/1999'
        else:
            a = d['ams'][j]
            msg = B.amend_message(d, a, set(R.sections_keys(ev[e_i - 1][3])), set(R.sections_keys(state)), keys,
                                  FOLDER)
            name = '%s/%s' % (a['no'], a['year'])
        git(repo, 'read-tree', head, env=env)
        cur = [n for n in on_main]
        for n in git(repo, 'ls-files', FOLDER + '/', env=env).split('\n'):
            b = n.rsplit('/', 1)[-1]
            if n and n.count('/') == 3 and b.endswith('.md') and b != 'README.md' and b not in files:
                git(repo, 'update-index', '--force-remove', n, env=env)
        info = ''
        for n, t in files.items():
            blob = git(repo, 'hash-object', '-w', '--stdin', inp=t.encode('utf-8')).strip()
            info += '100644 %s\t%s/%s\n' % (blob, FOLDER, n)
        git(repo, 'update-index', '--add', '--index-info', inp=info.encode('utf-8'), env=env)
        stamp = max(int(time.time()), floor + 1) + e_i
        y, no = name.split('/')[1], name.split('/')[0]
        cenv = dict(env, GIT_AUTHOR_NAME=name, GIT_AUTHOR_EMAIL='sd-%s-%s@finlex.invalid' % (y, no),
                    GIT_AUTHOR_DATE=B.stamp(day, 0), GIT_COMMITTER_NAME='Lexifina',
                    GIT_COMMITTER_EMAIL='finland-law@lexifina.com', GIT_COMMITTER_DATE='%d +0000' % stamp)
        tree = git(repo, 'write-tree', env=env).strip()
        head = git(repo, 'commit-tree', tree, '-p', head, '-F', '-', inp=msg.encode('utf-8'), env=cenv).strip()
        print(day, name, head[:10], len(files))
    os.remove(idx)
    git(repo, 'update-ref', 'refs/heads/main', head)


if __name__ == '__main__':
    main()
