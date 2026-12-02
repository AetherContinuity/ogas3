"""YVA O–Ö 406 -diagnoosi: HTTP-tilat ja hakemistolinkit."""
import re, urllib.request, urllib.parse
B = "https://www.ymparisto.fi"
UA = [("python", {"User-Agent": "OGAS3/0.1"}), ("selain", {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36", "Accept": "text/html,application/xhtml+xml,*/*;q=0.8", "Accept-Language": "fi"})]
def get(p, h):
    try:
        with urllib.request.urlopen(urllib.request.Request(B + p, headers=h), timeout=60) as r:
            return r.status, r.geturl(), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, p, e.read()[:200].decode("utf-8", "replace")
st, u, t = get("/fi/yva-hankkeiden-n-lyhytosoitteet-ymparistofissa", UA[0][1])
print("A-N", st, len(t))
for l in sorted(set(re.findall(r'href="([^"]*(?:lyhytosoit|yva-hank|hankkeiden-[a-z]-)[^"]*)"', t, re.I))):
    print("  linkki:", l)
for p in ["/fi/yva-hankkeiden-o-o-lyhytosoitteet-ymparistofissa", "/fi/yva-hankkeiden-o-%C3%B6-lyhytosoitteet-ymparistofissa",
          "/fi/yva-hankkeiden-o-lyhytosoitteet-ymparistofissa", "/fi/yva-hankkeet"]:
    for n, h in UA:
        st, u, t = get(p, h); print(p, n, st, u if u != p else "", len(t), t[:80].replace("\n", " ") if st != 200 else "")
