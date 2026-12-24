"""Install and verify a Windows reader. A short-lived invitation is read from stdin only."""
import base64
import hashlib
import http.client
import io
import ipaddress
import json
import os
import re
from pathlib import Path
import ssl
import subprocess
import sys
import tempfile
import zipfile


PIN = "2577bf981f6b797d2ba60d13e532cf89159a219ef05ae353d9a0eb1566788f2a"
PACKAGE = "616acaf9db3ec862e27776fe2aa5d8930541e880578a59a6d2a20691e934d1ff"

# Retrieve the public leaf certificate over a pin-checked handshake. No HTTP
# data is sent here. The subsequent HTTPS connection checks the IP and dates.
PROBE = r"""
$ErrorActionPreference = 'Stop'
$ip = $env:AW_BOOT_HOST
$tcp = [Net.Sockets.TcpClient]::new()
$check = [Net.Security.RemoteCertificateValidationCallback]{
    param($sender, $cert, $chain, $errors)
    if (!$cert) { return $false }
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $hex = [BitConverter]::ToString($sha.ComputeHash($cert.GetRawCertData())).Replace('-','')
        return $hex -eq $env:AW_BOOT_PIN
    } finally { $sha.Dispose() }
}
try {
    $tcp.Connect($ip,443)
    $stream = [Net.Security.SslStream]::new($tcp.GetStream(),$false,$check)
    $stream.AuthenticateAsClient($ip)
    [Console]::Write([Convert]::ToBase64String($stream.RemoteCertificate.GetRawCertData()))
} finally {
    if ($stream) { $stream.Dispose() }
    $tcp.Dispose()
}
"""


def fail(status):
    print(json.dumps({"ok": False, "status": status}))
    raise SystemExit(1)


def fetch(host, clean):
    powershell = Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
    p = subprocess.run([str(powershell), "-NoProfile", "-NonInteractive", "-Command", PROBE],
                       env=dict(clean, AW_BOOT_HOST=host, AW_BOOT_PIN=PIN), stdin=subprocess.DEVNULL,
                       capture_output=True, timeout=25)
    if p.returncode:
        fail("gateway_or_pin_error")
    der = base64.b64decode(p.stdout.strip(), validate=True)
    if hashlib.sha256(der).hexdigest() != PIN:
        fail("certificate_mismatch")
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.load_verify_locations(cadata=der)
    conn = http.client.HTTPSConnection(host, 443, context=ctx, timeout=25)
    try:
        conn.connect()
        if hashlib.sha256(conn.sock.getpeercert(binary_form=True)).hexdigest() != PIN:
            fail("certificate_mismatch")
        conn.request("GET", "/agent-wiki/reader-" + PACKAGE[:16] + ".zip")
        response = conn.getresponse()
        if response.status != 200:
            fail("download_http_" + str(response.status))
        payload = response.read(2*1024*1024)
    finally:
        conn.close()
    if hashlib.sha256(payload).hexdigest() != PACKAGE:
        fail("package_mismatch")
    return payload, ctx


def enroll(host, ctx, code):
    conn = http.client.HTTPSConnection(host, 443, context=ctx, timeout=20)
    try:
        conn.connect()
        if hashlib.sha256(conn.sock.getpeercert(binary_form=True)).hexdigest() != PIN:
            fail("certificate_mismatch")
        conn.request("POST", "/agent-wiki/enroll", json.dumps({"invite": code}),
                     {"Content-Type":"application/json","Connection":"close"})
        response = conn.getresponse()
        if response.status == 403:
            fail("invitation_unavailable")
        if response.status != 201:
            fail("enrollment_http_" + str(response.status))
        account = json.loads(response.read(1024))
        if not (re.fullmatch(r"[a-zA-Z0-9_-]{48}",account.get("token","")) and
                re.fullmatch(r"invite_[a-f0-9]{12}_[a-f0-9]{12}",account.get("reader",""))):
            fail("invalid_registration_result")
        return account
    finally:
        conn.close()


def provision(tmp, env):
    proc = subprocess.run([sys.executable, "-B", "provision.py"], cwd=tmp, env=env,
                          stdin=subprocess.DEVNULL, capture_output=True, timeout=300)
    if not proc.stdout.strip():
        fail("provision_failed")
    result = json.loads(proc.stdout.strip().splitlines()[-1].decode("utf-8"))
    if proc.returncode and result.get("status") != "credential_missing":
        fail(result.get("status","provision_failed"))
    return result


def dependencies(clean):
    probe = [sys.executable,"-B","-c","import yaml,win32cred,pywintypes"]
    def present():
        return subprocess.run(probe, env=clean, stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=30).returncode == 0
    if present():
        return
    args = [sys.executable,"-B","-m","pip","install","--no-input","--disable-pip-version-check",
            "--only-binary=:all:","--retries","1","--timeout","15"]
    if sys.prefix == sys.base_prefix:
        args.append("--user")
    args.extend(["PyYAML>=6,<7","pywin32>=306"])
    p = subprocess.run(args, env=clean, stdin=subprocess.DEVNULL,capture_output=True,timeout=180)
    if p.returncode or not present():
        fail("dependencies_missing")


def main():
    if sys.platform != "win32" or sys.version_info < (3,10):
        fail("windows_python_310_required")
    if len(sys.argv) != 1 or sys.stdin.isatty():
        fail("invitation_input_required")
    match = re.fullmatch(r"#?gw=([0-9.]{7,15})&invite=([a-zA-Z0-9_-]{43})",sys.stdin.readline(128).strip())
    if not match:
        fail("invalid_invitation_format")
    host = ipaddress.IPv4Address(match[1])
    if not any(host in ipaddress.ip_network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16")):
        fail("invalid_gateway")
    clean = {k:v for k,v in os.environ.items() if not k.upper().startswith(("AGENT_WIKI_","LLM_WIKI_"))}
    payload, ctx = fetch(str(host), clean)
    print(json.dumps({"download_verified":True, "bytes":len(payload)}), flush=True)
    dependencies(clean)
    with tempfile.TemporaryDirectory(prefix="wiki-reader-") as tmp:
        with zipfile.ZipFile(io.BytesIO(payload)) as z:
            for entry in z.infolist():
                if Path(entry.filename).is_absolute() or ".." in Path(entry.filename).parts or ":" in entry.filename:
                    fail("bad_archive")
            z.extractall(tmp)
        import msvcrt
        home=Path(os.environ.get("CODEX_HOME") or Path.home()/".codex")
        if not home.is_absolute():
            fail("invalid_home")
        state=home/"agent-wiki"
        state.mkdir(parents=True,exist_ok=True)
        with (state/"reader-setup.lock").open("a+b") as lock:
            lock.seek(0)
            try:
                msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
            except OSError:
                fail("setup_already_running")
            result = provision(tmp,os.environ.copy())
            created = False
            if result.get("status") == "credential_missing":
                account = enroll(str(host),ctx,match[2])
                created = True
                result = provision(tmp,dict(clean,AGENT_WIKI_TOKEN=account.pop("token")))
                if result.get("status")=="ready":
                    (state/"reader-id.txt").write_text(account["reader"]+"\n",encoding="ascii")
            if (result.get("status")!="ready" or result.get("ok") is not True or
                result.get("context_verified") is not True or result.get("returned",0)<1):
                fail("verification_failed")
            print(json.dumps(dict(result, registered=created)))


if __name__ == "__main__":
    try:
        main()
    except ssl.SSLError:
        fail("certificate_error")
    except (TimeoutError, subprocess.TimeoutExpired):
        fail("timeout")
    except PermissionError:
        fail("access_denied")
    except (OSError,ValueError,zipfile.BadZipFile):
        fail("bootstrap_failed")
