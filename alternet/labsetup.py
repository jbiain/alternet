"""Assemble <home>/lab, the folder that alternet/lab.py serves at /lab/: the page and terminal from this package, and
the third-party files, downloaded once and accepted only if they match the hashes below. Nothing downloaded is ever
run here: it is only checked, unpacked and later sent to browsers. Hosting those files is distributing them, with the
duties of their licences (see browser-node/README.md). Standard library only."""
import base64, gzip, hashlib, http.client, os, shutil, tarfile, tempfile, time, urllib.error, urllib.parse, urllib.request, zlib

from .lab import SAFE

_HERE = os.path.dirname(os.path.abspath(__file__))       # package data is found beside this file, frozen builds too
PAGE_DIR, WEB_DIR = os.path.join(_HERE, "labpage"), os.path.join(_HERE, "web")
PAGE_FILES = ("index.html", "lab.js")
WEB_FILES = ("xterm.js", "xterm.css", "LICENSE-xterm.txt")

MB = 1000 * 1000
UNKERNEL = "0.3.0-261130-3ef745b"
UNKERNEL_URLS = ("https://registry.npmjs.org/unkernel/-/unkernel-%s.tgz" % UNKERNEL,)
UNKERNEL_SHA512 = "ukgZqrvkXCq6Z1vEx1c6lbxme8D87pvbTHEXZ9eAPqklg2GkoA6joi2IBydoV/2Z4MgYwPIJV8uOQY3FwDLIPA=="   # npm "integrity"
UNKERNEL_LICENSES = ("LICENSE", "LICENSE-MIT", "THIRD-PARTY.md")
ALPINE_URLS = ("https://github.com/pithings/unkernel/releases/download/v%s/alpine.erofs" % UNKERNEL,
               "https://y-0-x.com/lab/alpine.erofs")       # a mirror, for when the release download fails
ALPINE_SHA256 = "b7f5c84d35dbcb999a8b59e57928fc3411e5f153d7cbf8422dd8efee60da15af"
SNAPSHOT_URLS = ("https://y-0-x.com/lab/vm.snap.gz",)
SNAPSHOT_SHA256 = "aa4a1185faa551b0acfb993045332545d4c269dac0233e794b1a1db9692253ad"

MAX_PACKAGE, MAX_UNPACKED, MAX_MEMBERS = 32 * MB, 64 * MB, 500
MAX_ALPINE, MAX_SNAPSHOT, MAX_SNAPSHOT_RAW = 16 * MB, 128 * MB, 1000 * MB
ATTEMPTS, PAUSE, TIMEOUT, MAX_DOWNLOAD_SECONDS = 4, 2.0, 30, 1800
# without these the page does not work, or lacks the notices of what it serves (a folder assembled by hand before this
# module existed has no LICENSE-xterm.txt and still counts: status() reports it as different)
REQUIRED = PAGE_FILES + ("xterm.js", "xterm.css", "alpine.erofs", "vm.snap.gz", "pkg/web.mjs", "pkg/unkernel.wasm") \
    + tuple("pkg/" + n for n in UNKERNEL_LICENSES)


class _Failed(Exception):
    """A reason, in words for the operator, why the folder cannot be assembled."""


def run(home, snapshot=None, force=False, say=print):
    """Put a complete lab folder at <home>/lab and return True; on any problem say why, leave what was there as it was
    and return False. `snapshot` is a saved machine of your own (browser-node/build-snapshot.sh) to use instead of the
    published one. An existing folder is only replaced with `force`, and then as a whole: files added to it by hand are
    not kept. Everything is built next to it first and swapped in by renaming."""
    target = os.path.join(home.path, "lab")
    if os.path.lexists(target) and not force:
        if snapshot is None and os.path.isdir(target) and not _missing(target):
            say("The lab is already installed at %s (force replaces it)." % target)
            return True
        say("Not changed: %s already exists%s. Run again with force (--force) to replace it."
            % (target, "" if snapshot is None else ", so the saved machine you gave was not installed"))
        return False
    build = None
    try:
        _check_sources(snapshot)
        os.makedirs(home.path, exist_ok=True)
        build = tempfile.mkdtemp(prefix=".lab-new-", dir=home.path)
        _assemble(build, snapshot, say)
        _swap(build, target, say)
    except (_Failed, OSError, EOFError, tarfile.TarError, zlib.error) as e:
        say("Lab setup failed: %s" % e)
        say("Nothing was changed." if not os.path.lexists(target) else "The existing %s was not changed." % target)
        return False
    finally:
        if build and os.path.isdir(build):
            shutil.rmtree(build, ignore_errors=True)
    say("Lab installed at %s (%.0f MB on disk). The gateway serves it at /lab/ and pipes it to the relay on this "
        "machine, port 4242." % (target, _size(target) / MB))
    return True


def status(home):
    """A short description of what is in <home>/lab."""
    target = os.path.join(home.path, "lab")
    if not os.path.isdir(target):
        return "lab: not installed (nothing at %s)" % target
    missing = _missing(target)
    if missing:
        return "lab: incomplete at %s, missing %s. Reinstall with force." % (target, ", ".join(missing))
    out = ["lab: installed at %s (%.0f MB)" % (target, _size(target) / MB)]
    try:
        published = _sha256(os.path.join(target, "vm.snap.gz")) == SNAPSHOT_SHA256
        out.append("saved machine: %s" % ("the published one" if published else "not the published one (your own or another build)"))
        if _sha256(os.path.join(target, "alpine.erofs")) != ALPINE_SHA256:
            out.append("warning: alpine.erofs does not match the expected hash. Reinstall with force.")
        old = [n for n in PAGE_FILES + WEB_FILES
               if not os.path.isfile(os.path.join(target, n))
               or _sha256(os.path.join(target, n)) != _sha256(os.path.join(WEB_DIR if n in WEB_FILES else PAGE_DIR, n))]
        if old:
            out.append("differs from this version of Alternet: %s (force updates the folder)" % ", ".join(old))
    except OSError as e:
        out.append("could not check the files: %s" % e)
    return "\n".join(out)


def _missing(root):
    return [n for n in REQUIRED if not os.path.isfile(os.path.join(root, n))]


def _size(root):
    return sum(os.path.getsize(os.path.join(d, n)) for d, _, names in os.walk(root) for n in names)


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _check_sources(snapshot):
    """Fail before any download if something local is wrong."""
    for folder, names in ((PAGE_DIR, PAGE_FILES), (WEB_DIR, WEB_FILES)):
        for n in names:
            if not os.path.isfile(os.path.join(folder, n)):
                raise _Failed("this installation of Alternet lacks %s (a packaging fault)" % os.path.join(folder, n))
    if snapshot is not None and not os.path.isfile(snapshot):
        raise _Failed("no saved machine at %s" % snapshot)


def _assemble(build, snapshot, say):
    pkg = os.path.join(build, "pkg")
    for folder, names in ((PAGE_DIR, PAGE_FILES), (WEB_DIR, WEB_FILES)):
        for n in names:
            shutil.copyfile(os.path.join(folder, n), os.path.join(build, n))
    # the user's own file first: a bad one is reported before the downloads
    if snapshot is not None:
        say("Copying your saved machine from %s" % snapshot)
        _own_snapshot(snapshot, os.path.join(build, "vm.snap.gz"))
    package = os.path.join(build, ".unkernel.tgz")
    _fetch("unkernel " + UNKERNEL, UNKERNEL_URLS, package, MAX_PACKAGE, "sha512", UNKERNEL_SHA512, say)
    say("Unpacking unkernel")
    os.mkdir(pkg)
    _unpack(package, pkg)
    os.remove(package)
    _fetch("the Alpine Linux image", ALPINE_URLS, os.path.join(build, "alpine.erofs"), MAX_ALPINE, "sha256", ALPINE_SHA256, say)
    if snapshot is None:
        _fetch("the saved machine", SNAPSHOT_URLS, os.path.join(build, "vm.snap.gz"), MAX_SNAPSHOT, "sha256", SNAPSHOT_SHA256, say)
    say("Compressing files for faster downloads")
    compress = [os.path.join(build, "xterm.js")]
    compress += [os.path.join(d, n) for d, _, names in os.walk(pkg) for n in names if n.endswith((".wasm", ".mjs"))]
    for path in compress:
        with open(path, "rb") as src, open(path + ".gz", "wb") as raw:
            with gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=9, mtime=0) as out:
                shutil.copyfileobj(src, out)
    missing = _missing(build)
    if missing:
        raise _Failed("the downloaded package lacks %s" % ", ".join(missing))
    os.chmod(build, 0o755)                                # public files, readable by whichever user runs the gateway
    for d, dirs, names in os.walk(build):
        for n in dirs:
            os.chmod(os.path.join(d, n), 0o755)
        for n in names:
            os.chmod(os.path.join(d, n), 0o644)


def _own_snapshot(source, dest):
    if os.path.getsize(source) > MAX_SNAPSHOT:
        raise _Failed("%s is larger than %d MB" % (source, MAX_SNAPSHOT // MB))
    shutil.copyfile(source, dest)
    total = 0
    try:                                                   # the page unpacks it with gzip: catch a wrong or cut file now
        with gzip.open(dest, "rb") as f:
            while True:
                chunk = f.read(1 << 20)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_SNAPSHOT_RAW:
                    raise _Failed("%s unpacks to more than %d MB" % (source, MAX_SNAPSHOT_RAW // MB))
    except (OSError, EOFError, zlib.error) as e:
        raise _Failed("%s is not a complete gzip file (%s). Give the vm.snap.gz made by build-snapshot.sh." % (source, e))
    if not total:
        raise _Failed("%s is empty" % source)


def _open(url):
    request = urllib.request.Request(url, headers={"User-Agent": "alternet-labsetup", "Accept-Encoding": "identity"})
    return urllib.request.urlopen(request, timeout=TIMEOUT)


def _fetch(what, urls, dest, cap, algorithm, expected, say):
    """Download to `dest` from the first of `urls` that gives exactly the expected content. Network errors are retried;
    a wrong hash is never accepted and moves on to the next address."""
    problems = []
    for url in urls:
        host = urllib.parse.urlparse(url).netloc or url
        for attempt in range(1, ATTEMPTS + 1):
            say("Downloading %s from %s%s" % (what, host, "" if attempt == 1 else " (attempt %d of %d)" % (attempt, ATTEMPTS)))
            try:
                digest = _download(url, dest, cap, algorithm, say)
            except _Failed as e:                           # too large: asking again will not help
                problems.append("%s: %s" % (host, e))
                say("  %s" % e)
                break
            except (OSError, http.client.HTTPException) as e:
                # includes GitHub's passing "HTTP 618 jwt:expired": a new request gets a new link
                say("  failed: %s" % e)
                if "CERTIFICATE_VERIFY_FAILED" in str(e):
                    say("  This Python cannot check web certificates: install its CA certificates and try again.")
                gone = isinstance(e, urllib.error.HTTPError) and e.code in (403, 404, 410)
                if gone or attempt == ATTEMPTS:
                    problems.append("%s: %s" % (host, e))
                    break
                time.sleep(PAUSE * attempt)
                continue
            if digest == expected:
                say("  verified (%.1f MB, %s matches)" % (os.path.getsize(dest) / MB, algorithm.upper()))
                return
            os.remove(dest)
            reason = "the content does not match the expected %s, so it was refused" % algorithm.upper()
            problems.append("%s: %s" % (host, reason))
            say("  %s" % reason)
            break
    raise _Failed("could not get %s. %s" % (what, "; ".join(problems)))


def _download(url, dest, cap, algorithm, say):
    """One attempt. Returns the hash (sha256 as hex, sha512 as base64, the forms their publishers print)."""
    digest, got, shown, start = hashlib.new(algorithm), 0, 0, time.time()
    with _open(url) as response, open(dest, "wb") as f:
        length = response.headers.get("Content-Length", "")
        length = int(length) if length.isdigit() else None
        if length is not None and length > cap:
            raise _Failed("the file is larger than the %d MB limit" % (cap // MB))
        while True:
            chunk = response.read(65536)
            if not chunk:
                break
            got += len(chunk)
            if got > cap:
                raise _Failed("the file is larger than the %d MB limit" % (cap // MB))
            if time.time() - start > MAX_DOWNLOAD_SECONDS:
                raise _Failed("the download took more than %d minutes" % (MAX_DOWNLOAD_SECONDS // 60))
            digest.update(chunk)
            f.write(chunk)
            if got - shown >= 5 * MB:
                shown = got
                say("  %.0f%s MB" % (got / MB, " of %.0f" % (length / MB) if length else ""))
    if length is not None and got != length:
        raise OSError("the connection ended after %d of %d bytes" % (got, length))
    return digest.hexdigest() if algorithm == "sha256" else base64.b64encode(digest.digest()).decode()


def _unpack(archive, pkg):
    """From the npm package take dist/ and the licence files into `pkg`. Members are written one by one under checked
    names; an archive holding links, devices or paths that leave its folder is refused as a whole."""
    total = count = 0
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar:
            count += 1
            name = member.name
            if count > MAX_MEMBERS:
                raise _Failed("the package holds too many files")
            if name.startswith("/") or "\\" in name or "\0" in name or ".." in name.split("/"):
                raise _Failed("the package holds an unsafe path: %r" % name)
            if member.isdir():
                continue
            if not member.isfile():
                raise _Failed("the package holds a link or special file: %r" % name)
            top, _, rest = name.partition("/")
            if top != "package":
                raise _Failed("the package holds a file outside package/: %r" % name)
            if rest.startswith("dist/"):
                rest = rest[len("dist/"):]
            elif rest not in UNKERNEL_LICENSES:
                continue
            if not SAFE.match(rest):
                raise _Failed("the package holds an unsafe path: %r" % name)
            total += member.size
            if total > MAX_UNPACKED:
                raise _Failed("the package unpacks to more than %d MB" % (MAX_UNPACKED // MB))
            dest = os.path.join(pkg, *rest.split("/"))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with tar.extractfile(member) as src, open(dest, "xb") as out:       # "x": a name twice is refused
                shutil.copyfileobj(src, out)


def _swap(build, target, say):
    """Rename the finished folder into place. An older one is moved aside first and put back if that fails."""
    old = None
    if os.path.lexists(target):
        old = tempfile.mkdtemp(prefix=".lab-old-", dir=os.path.dirname(target))
        os.rmdir(old)
        os.rename(target, old)
    try:
        os.rename(build, target)
    except BaseException:
        if old:
            os.rename(old, target)
        raise
    if old:
        say("Removing the previous lab folder")
        if os.path.isdir(old) and not os.path.islink(old):
            shutil.rmtree(old, ignore_errors=True)
        else:
            os.remove(old)                                 # a link or file: what a link points to is left alone
