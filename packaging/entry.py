"""Entry point of the packaged (PyInstaller) build. Fixes up the few things that differ from a source install,
then runs the ordinary command line."""
import os, shlex, stat, subprocess, sys, tempfile

CA_BUNDLES = ("/etc/ssl/certs/ca-certificates.crt",      # Debian, Ubuntu, Arch
              "/etc/pki/tls/certs/ca-bundle.crt",        # Fedora, RHEL
              "/etc/ssl/ca-bundle.pem",                  # openSUSE
              "/etc/ssl/cert.pem")                       # macOS, Alpine


def use_system_certificates():
    """The bundled OpenSSL looks for certificates where they were on the build machine. Use this system's."""
    if "SSL_CERT_FILE" in os.environ:
        return
    for path in CA_BUNDLES:
        if os.path.isfile(path):
            os.environ["SSL_CERT_FILE"] = path
            return


TERMINFO = ("/etc/terminfo", "/lib/terminfo", "/usr/share/terminfo")


def use_system_terminfo():
    """Likewise for the terminal descriptions curses needs: look where this system keeps them."""
    found = [d for d in TERMINFO if os.path.isdir(d)]
    if found and "TERMINFO_DIRS" not in os.environ:
        os.environ["TERMINFO_DIRS"] = ":".join(found)


def restore_library_path():
    """On Linux the bootloader points LD_LIBRARY_PATH at the bundled libraries. This process has loaded what it
    needs; programs it starts (bwrap, apps) must see the user's own setting, not ours."""
    if not sys.platform.startswith("linux"):
        return
    original = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
    if original is None:
        os.environ.pop("LD_LIBRARY_PATH", None)
    else:
        os.environ["LD_LIBRARY_PATH"] = original


def opened_from_finder(args):
    """True when the macOS app was double-clicked: inside an .app, no arguments, input from /dev/null."""
    if sys.platform != "darwin" or args or ".app/Contents/MacOS/" not in sys.executable:
        return False
    try:
        return not os.isatty(0) and stat.S_ISCHR(os.fstat(0).st_mode)
    except OSError:
        return True


def open_in_terminal():
    """Show the setup menu in a Terminal window. A one-off .command file needs no automation permission."""
    folder = tempfile.mkdtemp(prefix="alternet-app-")
    script = os.path.join(folder, "Alternet.command")
    with open(script, "w") as f:
        f.write("#!/bin/sh\nrm -f %s; rmdir %s\nclear\nexec %s setup\n"
                % (shlex.quote(script), shlex.quote(folder), shlex.quote(sys.executable)))
    os.chmod(script, 0o700)
    return subprocess.call(["/usr/bin/open", "-a", "Terminal", script])


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-psn_")]
    if opened_from_finder(args):
        sys.exit(open_in_terminal())
    restore_library_path()
    use_system_certificates()
    use_system_terminfo()
    from alternet.cli import main as cli
    cli(args)


if __name__ == "__main__":
    main()
