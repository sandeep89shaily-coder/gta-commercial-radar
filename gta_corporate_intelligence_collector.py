"""Ontario corporate capital-project discovery. Review-only; no publishing."""
from __future__ import annotations
import argparse, csv, datetime as dt, hashlib, json, os, re, time
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote, urlsplit

# Starter candidates, not verified Ontario projects. Resolve to SEC CIK at runtime.
TICKERS = "GM F STLA TM HMC MGA LEA APTV BWA ALV LIN APD NUE STLD CLF X DOW DD BASF B TECK AEM AGI KGC IAG NEM WPM FNV PAAS ERO LAC MP UUUU CCJ NXE CCO CNQ SU IMO ENB TRP FTS BEP BIP CNI CP WCN RSG WM EQIX DLR AMZN MSFT GOOGL META IBM ORCL SHOP ABT JNJ PFE".split()
FORMS = {"8-K","6-K","10-K","10-Q","20-F","40-F","F-1","F-3","S-1","S-3"}
GEO = re.compile(r"\b(?:Ontario|Toronto|Brampton|Mississauga|Hamilton|Windsor|Oshawa|Oakville|Sarnia|Sudbury|Timmins|Thunder Bay|Kingston|Kitchener|Waterloo|Guelph|Ottawa|Pickering|Darlington|Chatham|St\. Catharines|North Bay|Sault Ste\. Marie|Woodstock|Ingersoll|Alliston|Cambridge|Barrie|Peterborough|Brantford|Port Colborne|Niagara|Red Lake|Marathon|Dryden)\b",re.I)
ACTION = re.compile(r"\b(?:capital expenditure|capital investment|capital spending|expansion|expand(?:ing|ed)?|construct(?:ion|ing)?|moderniz\w+|retool\w+|procurement|long.lead|feasibility study|commission\w+|financial close|final investment decision|engineering contract|equipment order|contract award|project financ\w+|project suspens\w+)\b",re.I)
ASSET = re.compile(r"\b(?:plant|facilit(?:y|ies)|factory|mine|mining|mill|refiner\w+|smelter|warehouse|distribution cent\w+|data cent\w+|power station|substation|transmission|pipeline|reactor|battery|production line|equipment|infrastructure|processing|manufacturing|construction|project)\b",re.I)
STAGES = [
 ("risk",r"\b(?:suspend\w*|delay\w*|cancel\w*|defer\w*)\b"),
 ("commissioning",r"\b(?:commission\w*|start.up)\b"),
 ("procurement",r"\b(?:procurement|long.lead|equipment order|contract award)\b"),
 ("construction",r"\bconstruct\w*\b"),
 ("financing",r"\b(?:financial close|project financ\w+|final investment decision)\b"),
 ("planning",r"\b(?:feasibility|engineering|expansion|moderniz\w*|retool\w*)\b")]
FIELDS = ["signal_id","source","company","ticker","cik","form","filing_date","source_url","location_mentioned","stage_hint","signal_terms","evidence_excerpt","first_seen_utc","classification","existing_project_id","open_supplier_package_verified","buyer_verified","next_verification_action"]
class FilingText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts=[]; self.hidden=0
    def handle_starttag(self,tag,attrs):
        if tag in {"script","style","ix:hidden"}: self.hidden+=1
        if tag in {"p","div","br","tr","li","section"}: self.parts.append("\n")
    def handle_endtag(self,tag):
        if tag in {"script","style","ix:hidden"}: self.hidden=max(0,self.hidden-1)
        if tag in {"p","div","tr","li","section"}: self.parts.append("\n")
    def handle_data(self,data):
        if not self.hidden: self.parts.append(data)
    def lines(self):
        return [" ".join(x.split()) for x in "".join(self.parts).splitlines() if x.strip()]
def extract(text):
    parser=FilingText(); parser.feed(text)
    seen=set()
    for line in parser.lines():
        # Require co-location within a bounded excerpt; city name alone is ambiguous.
        for location in GEO.finditer(line):
            excerpt=line[max(0,location.start()-350):location.end()+350].strip()
            if not (ACTION.search(excerpt) and ASSET.search(excerpt)): continue
            if excerpt in seen: continue
            seen.add(excerpt)
            terms=sorted({m.group(0).lower() for m in ACTION.finditer(excerpt)})
            stage=next((name for name,pattern in STAGES if re.search(pattern,excerpt,re.I)),"investment")
            yield location.group(0), stage, "; ".join(terms), excerpt
def download(url,agent,limit=25_000_000):
    if urlsplit(url).hostname not in {"www.sec.gov","data.sec.gov"}: raise ValueError("unapproved source")
    time.sleep(0.25) # sequential, at most four requests per second
    with urlopen(Request(url,headers={"User-Agent":agent,"Accept-Encoding":"identity"}),timeout=35) as response:
        if urlsplit(response.geturl()).hostname not in {"www.sec.gov","data.sec.gov"}: raise ValueError("unexpected redirect")
        data=response.read(limit+1)
        if len(data)>limit: raise ValueError("filing exceeds configured size limit")
        return data
def save_json(path,value):
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(value,indent=2,ensure_ascii=False),encoding="utf-8")
    tmp.replace(path)
def csv_safe(value):
    return "'"+value if isinstance(value,str) and value.lstrip().startswith(("=","+","-","@")) else value
def run(root,agent,tickers,days):
    root.mkdir(parents=True,exist_ok=True)
    ledger=root/"GTA_RADAR_CORPORATE_LEDGER.json"
    state=json.loads(ledger.read_text(encoding="utf-8")) if ledger.exists() else {"processed":[],"signals":{}}
    processed=set(state["processed"]); signals=state["signals"]
    cutoff=dt.date.today()-dt.timedelta(days=days-1)
    now=dt.datetime.now(dt.timezone.utc).isoformat()
    errors=[]; unresolved=[]; fresh=[]; issuers=set(); checked=0
    index=json.loads(download("https://www.sec.gov/files/company_tickers.json",agent))
    by_ticker={v["ticker"].upper():v for v in index.values()}
    for ticker in dict.fromkeys(tickers):
        issuer=by_ticker.get(ticker)
        if not issuer:
            unresolved.append(ticker); continue
        cik=str(issuer["cik_str"])
        if cik in issuers: continue
        issuers.add(cik)
        try:
            sub=json.loads(download("https://data.sec.gov/submissions/CIK"+cik.zfill(10)+".json",agent))
            recent=sub["filings"]["recent"]
            # Submissions history only, no claim of complete historic coverage.
            for i,form in enumerate(recent["form"]):
                if form not in FORMS: continue
                date=recent["filingDate"][i]
                if dt.date.fromisoformat(date)<cutoff: continue
                acc=recent["accessionNumber"][i].replace("-","")
                doc=recent["primaryDocument"][i]
                key=cik+":"+acc
                if key in processed: continue
                if not doc or not re.fullmatch(r"[A-Za-z0-9_.-]+",doc):
                    errors.append({"ticker":ticker,"accession":acc,"error":"missing or unsupported primary document"}); continue
                url=f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{quote(doc)}"
                try:
                    body=download(url,agent).decode("utf-8",errors="replace")
                    if "Your Request Originates from an Undeclared Automated Tool" in body: raise ValueError("SEC access rejected")
                    for location,stage,terms,excerpt in extract(body):
                        sid=hashlib.sha256((key+"|"+excerpt).encode()).hexdigest()[:24]
                        if sid in signals: continue
                        row=dict(zip(FIELDS,[sid,"SEC_EDGAR",sub.get("name",issuer["title"]),ticker,cik,form,date,url,location,stage,terms,excerpt,now,"UNVERIFIED_CORPORATE_SIGNAL","","False","False","Confirm Ontario location, project name, current status and evidence; match existing lifecycle ID first; check exhibits and procurement separately."]))
                        signals[sid]=row; fresh.append(row)
                    processed.add(key); checked+=1
                except Exception as exc:
                    errors.append({"ticker":ticker,"accession":acc,"error":str(exc)})
        except Exception as exc:
            errors.append({"ticker":ticker,"error":str(exc)})
        state["processed"]=sorted(processed)
        save_json(ledger,state)
    def write(name,rows):
        path=root/name; tmp=path.with_suffix(".tmp")
        with tmp.open("w",encoding="utf-8-sig",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=FIELDS); writer.writeheader()
            writer.writerows({k:csv_safe(v) for k,v in row.items()} for row in rows)
        tmp.replace(path)
    write("GTA_RADAR_CORPORATE_REVIEW_QUEUE.csv",signals.values())
    write("GTA_RADAR_CORPORATE_NEW_SIGNALS.csv",fresh)
    status={"run_utc":now,"cutoff":str(cutoff),"resolved_issuers":len(issuers),"requested_tickers":len(set(tickers)),"unresolved_tickers":unresolved,"new_primary_filings_checked":checked,"new_candidate_signals":len(fresh),"cumulative_candidate_signals":len(signals),"errors":errors,"status":"PARTIAL" if errors or unresolved else "PASSED","publication":"REVIEW_ONLY","coverage":"Primary documents only; no exhibit or historical archive coverage; keyword signals are not verified projects."}
    save_json(root/"GTA_RADAR_CORPORATE_STATUS.json",status)
    print(json.dumps(status,indent=2))
    return 1 if errors or unresolved else 0
def self_test():
    assert list(extract("<p>We plan expansion of our Ontario battery plant.</p>"))
    assert not list(extract("<p>Ontario registered office</p><p>Expansion of factory in Texas</p>"))
    assert not list(extract("<p>Ontario revenue increased.</p>"))
    assert list(extract("<p>Procurement of equipment at Sudbury mine.</p>"))[0][1]=="procurement"
    assert csv_safe("=1+1")=="'=1+1"
    print("Five offline smoke checks passed.")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results",type=Path)
    p.add_argument("--days",type=int,default=14)
    p.add_argument("--tickers",nargs="+",default=TICKERS)
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test: self_test(); raise SystemExit(0)
    agent=os.environ.get("SEC_USER_AGENT","").strip()
    if not a.results or not 1<=a.days<=365 or "@" not in agent:
        p.error("Set SEC_USER_AGENT to real organization/contact email; provide --results and --days 1-365.")
    raise SystemExit(run(a.results,agent,[s.upper() for s in a.tickers],a.days))
