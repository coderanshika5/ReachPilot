"""Public business contact audit. Read-only DNS, no test emails or SMTP probes."""
import json, re, argparse
from engine import startups
def audit(mx=False):
    results=[]
    for p in startups():
        address=p["contact"]
        if not address: continue
        if any(r["address"]==address for r in results): continue
        syntax=bool(re.fullmatch(r"[^\s@,;<>]+@[^\s@,;<>]+\.[^\s@,;<>]+",address))
        record={"address":address,"source":p["source"],"type":p["contact_kind"],"syntax":syntax,"mx":"not checked","mailbox":"unknown"}
        if mx and syntax:
            try:
                import dns.resolver
                answer=dns.resolver.resolve(address.split("@")[1],"MX",lifetime=5)
                record["mx"]=[str(r.exchange).rstrip(".") for r in answer if str(r.exchange)!="."]
                if not record["mx"]:record["mx"]="null MX — does not accept mail"
            except Exception as e:record["mx"]="unknown ("+type(e).__name__+")"
        results.append(record)
    return results
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--mx",action="store_true");args=parser.parse_args()
    print(json.dumps(audit(args.mx),indent=2))
