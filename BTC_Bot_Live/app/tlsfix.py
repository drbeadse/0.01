"""9.9.7: the certificate check of every HTTPS call of the bot (urllib), so that it also works on a computer where Python's own check
fails with CERTIFICATE_VERIFY_FAILED "unable to get local issuer certificate" while a browser on the same computer opens the site.
Why that happens on Windows: Python reads the certificates that Windows already has. Windows itself downloads a missing root or
intermediate certificate when one of its programs needs it (and a site that does not send its intermediate certificate still opens in
a browser), but it does not do that for Python. A new certificate authority of a site (as Coin Metrics in 2026-11 on one computer) is
then unknown to Python only.

The check is never switched off. In order:
  1. on Windows and macOS, truststore: Python asks the operating system to check the certificate, exactly as the browser does
     (missing certificates are downloaded by Windows; an antivirus that inspects HTTPS with its own certificate is accepted when
     Windows accepts it). From the truststore package when it is installed, otherwise the copy inside pip (pip 24.2 and later);
  2. if that check fails (or there is no truststore): the certificates of the computer together with certifi's list (Mozilla's list of
     the public certificate authorities, from the certifi package or the copy inside pip);
  3. Python's default, as before 9.9.7, when neither exists.
A retry with the next way happens only after the certificate check failed, so nothing was sent yet (safe for orders too).
install() puts this under every urllib call of the process that does not bring its own context. Off: live.safety.tls_os_check=false
(config) or BOT_TLS=default (environment)."""
import http.client, os, ssl, sys, threading, urllib.error, urllib.request

STATE = dict(mode=None, chain=[], retries=0, last_retry=None, installed=False)
_L = threading.Lock()


def _truststore():
    try:
        import truststore as T; return T, 'truststore'
    except Exception: pass
    try:
        from pip._vendor import truststore as T; return T, 'truststore (pip)'
    except Exception: return None, None


def _certifi():
    try:
        import certifi as C; return C.where(), 'certifi'
    except Exception: pass
    try:
        from pip._vendor import certifi as C; return C.where(), 'certifi (pip)'
    except Exception: return None, None


def contexts(mode=None, platform=None):
    """The ways to check a certificate, in order: [(name, SSLContext), ...]. mode='default': Python's default only. platform: for the
    tests (the order another system gets), default this computer's."""
    mode = mode or os.environ.get('BOT_TLS') or 'auto'; out = []; platform = platform or sys.platform
    if mode == 'default': return [('ברירת המחדל של Python', ssl.create_default_context())]
    T, tn = _truststore()
    if T is not None and (platform in ('win32', 'darwin') or mode == 'truststore'):
        try: out.append((tn, T.SSLContext(ssl.PROTOCOL_TLS_CLIENT)))
        except Exception: pass
    ca, cn = _certifi(); ctx = ssl.create_default_context()
    if ca:
        try: ctx.load_verify_locations(ca); out.append((f'אישורי המחשב ועוד {cn}', ctx))
        except Exception: out.append(('ברירת המחדל של Python', ctx))
    else: out.append(('ברירת המחדל של Python', ctx))
    return out


def _cert_failed(e):
    r = getattr(e, 'reason', e)
    return isinstance(r, ssl.SSLCertVerificationError) or 'CERTIFICATE_VERIFY_FAILED' in str(r)


class Handler(urllib.request.HTTPSHandler):
    """HTTPS through the first way that accepts the certificate (the next one only after a certificate failure)."""

    def __init__(self, chain):
        super().__init__(context=chain[0][1]); self.chain = chain

    def https_open(self, req):
        for i, (name, ctx) in enumerate(self.chain):
            try: return self.do_open(http.client.HTTPSConnection, req, context=ctx)
            except urllib.error.URLError as e:
                if i == len(self.chain) - 1 or not _cert_failed(e): raise
                with _L: STATE['retries'] += 1; STATE['last_retry'] = dict(host=req.host, failed=name, next=self.chain[i + 1][0], err=str(getattr(e, 'reason', e))[:160])


def install(enabled=True, mode=None):
    """Called once at the start of the engine. Returns the way in use (its name) for the data page and the diagnostics."""
    if not enabled: mode = 'default'
    try:
        ch = contexts(mode)
        urllib.request.install_opener(urllib.request.build_opener(Handler(ch)))
        with _L: STATE.update(mode=ch[0][0], chain=[n for n, _ in ch], installed=True)
    except Exception as e:
        with _L: STATE.update(mode=f'ברירת המחדל של Python (ההתקנה נכשלה: {type(e).__name__})', chain=[], installed=False)
    return STATE['mode']


def view():
    with _L: return dict(STATE)


def explain(e):
    """A failure of the certificate check in words (for the data page); None for any other error."""
    if not _cert_failed(e): return None
    return ('בדיקת אישור האבטחה של האתר נכשלה במחשב הזה (CERTIFICATE_VERIFY_FAILED). הבוט בודק עכשיו: ' + ' ואז '.join(STATE.get('chain') or ['ברירת המחדל'])
            + '. אם זה ממשיך: אנטי-וירוס או סינון רשת שבודק HTTPS, או ששעון המחשב לא מדויק.')
