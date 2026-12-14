"""Ontario corporate capital-project discovery. Review-only; no publishing."""
from __future__ import annotations
import argparse, csv, datetime as dt, hashlib, json, os, re, time
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote, urlsplit, urljoin, parse_qs
from urllib.error import HTTPError

# Starter candidates, not verified Ontario projects. Resolve to SEC CIK at runtime.
TICKERS = "GM F STLA TM HMC MGA LEA APTV BWA ALV LIN APD NUE STLD CLF X DOW DD BASF B TECK AEM AGI KGC IAG NEM WPM FNV PAAS ERO LAC MP UUUU CCJ NXE CCO CNQ SU IMO ENB TRP FTS BEP BIP CNI CP WCN RSG WM EQIX DLR AMZN MSFT GOOGL META IBM ORCL SHOP ABT JNJ PFE".split()
FORMS = {"8-K","6-K","10-K","10-Q","20-F","40-F","F-1","F-3","S-1","S-3"}
FORMS |= {form+"/A" for form in FORMS}
# Prospectus supplements often describe use of proceeds and project milestones.
FORMS |= {"424B1","424B2","424B3","424B4","424B5","424B7","F-10","F-10/A","F-10 POS"}
# SEC filing identities confirmed against original issuer filings, 2026-12-13.
# Direct CIK fallback covers OTC issuers and missing symbol-map entries.
PINNED_ISSUERS = {
    "FFMGF": {"cik_str":1641229,"title":"First Mining Gold Corp."},
    "MINE": {"cik_str":1823255,"title":"Mayfair Gold Corp."},
    "ELBM": {"cik_str":1907184,"title":"Electra Battery Materials Corp"},
    "DNN": {"cik_str":1063259,"title":"Denison Mines Corp."},
    "MUX": {"cik_str":314203,"title":"McEwen Inc."},
    # Historical/alternate symbols verified from issuer filings, Dec 13 2026.
    "CCO": {"cik_str":1009001,"title":"Cameco Corp"},
    "CGI": {"cik_str":1061574,"title":"CGI Inc"},
    "AECOM": {"cik_str":868857,"title":"AECOM"},
    "PSTG": {"cik_str":1474432,"title":"Everpure Inc"},
    # Verified same legal issuer; SEC 8-K dated Jan 26, 2026 (AXL -> DCH).
    "AXL": {"cik_str":1062231,"title":"Dauch Corporation"},
    "DCH": {"cik_str":1062231,"title":"Dauch Corporation"},
    "CDE": {"cik_str":215466,"title":"Coeur Mining, Inc."},
    "AG": {"cik_str":1308648,"title":"First Majestic Silver Corp."},
    "QXO": {"cik_str":1236275,"title":"QXO, Inc."},
}
def historical_issuer_review():
    path = Path(__file__).resolve().parent / "config/sec_historical_issuer_review.json"
    review = json.loads(path.read_text(encoding="utf-8"))
    return {**review["historical_acquisitions"], **review.get("historical_non_acquisitions", {})}

def resolve_issuer(ticker, index):
    pinned=PINNED_ISSUERS.get(ticker)
    current=index.get(ticker)
    if pinned and current and int(current["cik_str"])!=pinned["cik_str"]:
        raise ValueError("Ticker mapping conflicts with verified CIK; identity review required")
    return pinned or current
EXHIBIT_TYPE = re.compile(r"^EX-(?:99|10|96)(?:\.[\w.]+)?$", re.I)
MAX_EXHIBITS = 35
class AccessHold(RuntimeError): pass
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
FIELDS += ["document_type","accession","filing_index_url","pdf_page_number"]
MAX_PDF_PAGES = 250
MAX_PDF_PAGE_TEXT = 250_000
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
# Named Ontario project anchors checked against live filing evidence. A named
# project is a contextual hint, not independent proof of the event or its site.
PROJECT_ANCHORS={
    "1641229":r"\bSpringpole(?: Gold Project)?\b",
    "1823255":r"\bFenn[- ]Gib(?: Gold Project)?\b",
    "1178819":r"\b(?:Island Gold(?: Mine| District)?|Magino(?: Mine| Mill)?)\b",
    "1907184":r"\b(?:Temiskaming Shores|Electra(?:'s|’s)? (?:cobalt )?refinery)\b",
}
PROJECT_MILESTONE=re.compile(r"\b(?:environmental (?:assessment |impact )?approv\w*|permitting|detailed engineering|definitive feasibility study|construction decision|site preparation|all.weather access road|construction camp|aggregate sourcing|power connection|mechanical completion|commission\w*|term sheet|project financ\w*|equipment order|contract award|procurement|capacity expansion|construction commencement)\b",re.I)
def contextual_signals(lines,cik):
    anchor=PROJECT_ANCHORS.get(str(cik))
    if not anchor:return
    seen=set()
    for line in lines:
        for hit in re.finditer(anchor,line,re.I):
            excerpt=line[max(0,hit.start()-550):hit.end()+850].strip()
            terms=sorted({m.group(0).lower() for m in PROJECT_MILESTONE.finditer(excerpt)})
            if not terms or excerpt in seen:continue
            seen.add(excerpt)
            stage=next((name for name,pattern in STAGES if re.search(pattern,excerpt,re.I)),"planning")
            # Location field is explicitly the source's named project mention,
            # not a guessed city or a Toronto press-release dateline.
            yield hit.group(0),stage,"; ".join(terms),excerpt
def extract(text):
    parser=FilingText(); parser.feed(text)
    yield from extract_lines(parser.lines())
def extract_lines(lines):
    seen=set()
    for line in lines:
        # Require co-location within a bounded excerpt; city name alone is ambiguous.
        for location in GEO.finditer(line):
            excerpt=line[max(0,location.start()-350):location.end()+350].strip()
            if not (ACTION.search(excerpt) and ASSET.search(excerpt)): continue
            if excerpt in seen: continue
            seen.add(excerpt)
            terms=sorted({m.group(0).lower() for m in ACTION.finditer(excerpt)})
            stage=next((name for name,pattern in STAGES if re.search(pattern,excerpt,re.I)),"investment")
            yield location.group(0), stage, "; ".join(terms), excerpt
def document_signals(data, url, cik=None):
    """Return (signals, coverage gaps); page numbers are 1-based PDF indices."""
    if not (urlsplit(url).path.lower().endswith(".pdf") or data.lstrip().startswith(b"%PDF-")):
        parser=FilingText();parser.feed(data.decode("utf-8",errors="replace"))
        lines=parser.lines()
        rows=list(extract_lines(lines))
        if cik is not None:rows.extend(contextual_signals(lines,cik))
        return [(None,*signal) for signal in dict.fromkeys(rows)], []
    from pypdf import PdfReader
    if not data.lstrip().startswith(b"%PDF-"):
        raise ValueError("Expected PDF signature")
    reader=PdfReader(BytesIO(data),strict=False)
    if reader.is_encrypted: raise ValueError("Encrypted PDF held for manual review")
    total=len(reader.pages)
    rows=[]; gaps=[]
    if total==0: raise ValueError("Empty PDF")
    if total>MAX_PDF_PAGES:
        gaps.append({"reason":"PDF page cap","page_count":total,"pages_attempted":MAX_PDF_PAGES})
    for index in range(min(total,MAX_PDF_PAGES)):
        try:
            text=reader.pages[index].extract_text() or ""
        except Exception as exc:
            gaps.append({"reason":"PDF page extraction failed","page":index+1,"error_type":type(exc).__name__})
            continue
        if not text.strip():
            gaps.append({"reason":"PDF page has no extractable text; manual review required","page":index+1})
            continue
        if len(text)>MAX_PDF_PAGE_TEXT:
            gaps.append({"reason":"PDF page text cap","page":index+1})
            text=text[:MAX_PDF_PAGE_TEXT]
        # PDFs frequently wrap sentences at line breaks; keep match windows bounded.
        line=" ".join(text.split())
        signals=list(extract_lines([line]))
        if cik is not None:signals.extend(contextual_signals([line],cik))
        rows.extend((index+1,*signal) for signal in dict.fromkeys(signals))
    return rows,gaps
class DocumentTable(HTMLParser):
    """Read the SEC filing index Document Format Files table, not link labels alone."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_table=False; self.in_row=False; self.in_cell=False
        self.found=False; self.rows=[]; self.cells=[]; self.links=[]; self.buf=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=="table" and attrs.get("summary","").lower()=="document format files":
            self.in_table=True; self.found=True
        elif self.in_table and tag=="tr":
            self.in_row=True; self.cells=[]; self.links=[]
        elif self.in_row and tag in {"td","th"}:
            self.in_cell=True; self.buf=[]
        elif self.in_cell and tag=="a" and len(self.cells)==2 and attrs.get("href"):
            self.links.append(attrs["href"])
    def handle_data(self,data):
        if self.in_cell: self.buf.append(data)
    def handle_endtag(self,tag):
        if tag in {"td","th"} and self.in_cell:
            self.cells.append(" ".join("".join(self.buf).split())); self.in_cell=False
        elif tag=="tr" and self.in_row:
            if len(self.cells)>=4: self.rows.append((self.cells[:],self.links[:]))
            self.in_row=False
        elif tag=="table" and self.in_table:
            self.in_table=False
def exhibit_documents(html,index_url):
    parser=DocumentTable(); parser.feed(html)
    if not parser.found or not parser.rows: raise ValueError("SEC document table missing or empty")
    parent=urlsplit(index_url).path.rsplit("/",1)[0]+"/"
    accession=parent.rstrip("/").rsplit("/",1)[-1]
    if not re.fullmatch(r"\d{18}",accession): raise ValueError("Invalid filing accession directory")
    docs=[]; unsupported=[]; seen=set()
    for cells,links in parser.rows:
        kind=cells[3].upper()
        if not EXHIBIT_TYPE.fullmatch(kind): continue
        if len(links)!=1:
            unsupported.append({"type":kind,"name":cells[2],"reason":"missing or ambiguous link"}); continue
        href=urljoin(index_url,links[0]); parsed=urlsplit(href)
        if parsed.path in {"/ix","/ixviewer/doc/action"} and parsed.hostname=="www.sec.gov":
            direct=parse_qs(parsed.query).get("doc",[])
            if len(direct)==1 and direct[0].startswith("/Archives/"):
                href=urljoin(index_url,direct[0]); parsed=urlsplit(href)
        # Joint SEC filings can store exhibits under a co-filer's CIK.
        # Trust only explicit index links to the exact same accession, never
        # an arbitrary alternate filing, host, or traversal path.
        valid_path=re.fullmatch(r"/Archives/edgar/data/\d{1,10}/"+re.escape(accession)+r"/[A-Za-z0-9_.-]+\.(?:htm|html|txt|pdf)",parsed.path,re.I)
        if parsed.scheme!="https" or parsed.hostname!="www.sec.gov" or parsed.port not in {None,443} or parsed.username or parsed.password or parsed.query or parsed.fragment or not valid_path:
            unsupported.append({"type":kind,"name":cells[2],"reason":"unsupported format or nonlocal exhibit"}); continue
        if href in seen: continue
        seen.add(href)
        if len(docs)>=MAX_EXHIBITS:
            unsupported.append({"type":kind,"name":cells[2],"reason":"exhibit cap"}); continue
        docs.append((kind,href))
    return docs,unsupported
def get_index(base,accession,agent):
    for suffix in ("htm","html"):
        url=base+accession+"-index."+suffix
        try: return url,download(url,agent,limit=5_000_000).decode("utf-8",errors="replace")
        except HTTPError as exc:
            if exc.code!=404: raise
    raise ValueError("filing index not found")
def download(url,agent,limit=25_000_000):
    if urlsplit(url).hostname not in {"www.sec.gov","data.sec.gov"}: raise ValueError("unapproved source")
    time.sleep(0.25) # sequential, at most four requests per second
    try:
        with urlopen(Request(url,headers={"User-Agent":agent,"Accept-Encoding":"identity"}),timeout=35) as response:
            if urlsplit(response.geturl()).hostname not in {"www.sec.gov","data.sec.gov"}: raise ValueError("unexpected redirect")
            data=response.read(limit+1)
            if len(data)>limit: raise ValueError("filing exceeds configured size limit")
            if b"Your Request Originates from an Undeclared Automated Tool" in data: raise AccessHold("SEC access rejected")
            return data
    except HTTPError as exc:
        if exc.code in {403,429}: raise AccessHold("SEC HTTP "+str(exc.code)+"; collection stopped") from exc
        raise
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
    processed=set(state.get("processed_v2",[])); signals=state["signals"]
    # Revisit v1 primary-only accessions inside the requested lookback.
    processed_docs=set(state.get("processed_documents",[]))
    cutoff=dt.date.today()-dt.timedelta(days=days-1)
    now=dt.datetime.now(dt.timezone.utc).isoformat()
    errors=[]; unresolved=[]; fresh=[]; issuers=set(); checked=0; documents_checked=0; exhibits_checked=0; unsupported=[]; hold=False
    try:
        index=json.loads(download("https://www.sec.gov/files/company_tickers.json",agent))
    except Exception as exc:
        save_json(root/"GTA_RADAR_CORPORATE_STATUS.json",{"run_utc":now,"status":"FAILED","error":str(exc),"publication":"REVIEW_ONLY"})
        return 1
    by_ticker={v["ticker"].upper():v for v in index.values()}
    historical = historical_issuer_review()
    retired = []
    canadian_source_holds = []
    requested = set(tickers)
    for ticker in dict.fromkeys(tickers):
        if ticker == "WSP":
            unresolved.append(ticker)
            canadian_source_holds.append({"ticker": ticker, "issuer": "WSP Global Inc.", "source_url": "https://www.wsp.com/en-gl/investors/reports-and-filings", "status": "SEC_IDENTITY_NOT_VERIFIED_CANADIAN_SOURCE_REVIEW"})
            continue
        if ticker in historical:
            info = historical[ticker]
            # Do not attribute a parent filing to the former subsidiary or a reused symbol.
            retired.append(dict(info, ticker=ticker,
                successor_requested=bool(info.get("successor_ticker") in requested),
                historical_filings_require_separate_review=dt.date.fromisoformat(info["closed_on"]) >= cutoff,
                qualification="HISTORICAL_IDENTITY_NOT_CURRENT_ISSUER"))
            continue
        try:
            issuer=resolve_issuer(ticker,by_ticker)
        except ValueError as exc:
            errors.append({"ticker":ticker,"error":str(exc)})
            unresolved.append(ticker); continue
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
                accession=recent["accessionNumber"][i]
                if not re.fullmatch(r"\d{10}-\d{2}-\d{6}",accession):
                    errors.append({"ticker":ticker,"error":"invalid accession"}); continue
                acc=accession.replace("-","")
                doc=recent["primaryDocument"][i]
                key=cik+":"+acc
                if key in processed: continue
                if not doc or not re.fullmatch(r"[A-Za-z0-9_.-]+",doc):
                    errors.append({"ticker":ticker,"accession":acc,"error":"missing or unsupported primary document"}); continue
                base=f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/"
                url=base+quote(doc)
                try:
                    index_url, index_html=get_index(base,accession,agent)
                    exhibits, skipped=exhibit_documents(index_html,index_url)
                    unsupported.extend(dict(item,ticker=ticker,accession=acc) for item in skipped)
                    for doc_type, doc_url in [(form,url)]+exhibits:
                        dkey=key+":"+doc_url
                        if dkey in processed_docs: continue
                        try:
                            rows, gaps=document_signals(download(doc_url,agent),doc_url,cik=cik)
                        except AccessHold: raise
                        except Exception as exc:
                            gap={"type":doc_type,"url":doc_url,"reason":"document read failed","error_type":type(exc).__name__}
                            skipped.append(gap)
                            unsupported.append(dict(gap,ticker=ticker,accession=acc))
                            continue
                        for gap in gaps:
                            item=dict(gap,type=doc_type,url=doc_url)
                            skipped.append(item)
                            unsupported.append(dict(item,ticker=ticker,accession=acc))
                        for page,location,stage,terms,excerpt in rows:
                            sid=hashlib.sha256((key+"|"+excerpt).encode()).hexdigest()[:24]
                            if sid in signals: continue
                            row=dict(zip(FIELDS,[sid,"SEC_EDGAR",sub.get("name",issuer["title"]),ticker,cik,form,date,doc_url,location,stage,terms,excerpt,now,"UNVERIFIED_CORPORATE_SIGNAL","","False","False","Confirm Ontario location, project name, current status and evidence; match existing lifecycle ID first; check procurement separately."]))
                            row.update({"document_type":doc_type,"accession":accession,"filing_index_url":index_url,"pdf_page_number":page})
                            signals[sid]=row; fresh.append(row)
                        if not gaps: processed_docs.add(dkey)
                        documents_checked+=1
                        if doc_type!=form: exhibits_checked+=1
                    # Unsupported exhibits are explicit coverage gaps, not silent success.
                    if not skipped: processed.add(key); checked+=1
                except AccessHold: raise
                except Exception as exc:
                    errors.append({"ticker":ticker,"accession":acc,"error":str(exc)})
        except AccessHold as exc:
            errors.append({"ticker":ticker,"error":str(exc)}); hold=True
        except Exception as exc:
            errors.append({"ticker":ticker,"error":str(exc)})
        state["processed_v2"]=sorted(processed)
        state["processed_documents"]=sorted(processed_docs)
        save_json(ledger,state)
        if hold: break
    def write(name,rows):
        path=root/name; tmp=path.with_suffix(".tmp")
        with tmp.open("w",encoding="utf-8-sig",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=FIELDS); writer.writeheader()
            writer.writerows({k:csv_safe(v) for k,v in row.items()} for row in rows)
        tmp.replace(path)
    write("GTA_RADAR_CORPORATE_REVIEW_QUEUE.csv",signals.values())
    write("GTA_RADAR_CORPORATE_NEW_SIGNALS.csv",fresh)
    status={"run_utc":now,"cutoff":str(cutoff),"resolved_issuers":len(issuers),"requested_tickers":len(set(tickers)),"unresolved_tickers":unresolved,"historical_issuer_review":retired,"historical_issuer_count":len(retired),"canadian_source_holds":canadian_source_holds,"completed_accessions":checked,"new_documents_checked":documents_checked,"new_exhibits_checked":exhibits_checked,"unsupported_exhibits":unsupported,"new_candidate_signals":len(fresh),"cumulative_candidate_signals":len(signals),"errors":errors,"status":"ACCESS_HOLD" if hold else ("PARTIAL" if errors or unresolved or unsupported or any(not r["successor_requested"] or r["historical_filings_require_separate_review"] for r in retired) else "PASSED"),"publication":"REVIEW_ONLY","coverage":"Primary documents and local HTML/text/PDF EX-99/10/96 exhibits; PDF extraction is bounded and has no OCR; no historical archive coverage; keyword signals are not verified projects."}
    save_json(root/"GTA_RADAR_CORPORATE_STATUS.json",status)
    print(json.dumps(status,indent=2))
    return 1 if hold or errors or unresolved or unsupported or any(not r["successor_requested"] or r["historical_filings_require_separate_review"] for r in retired) else 0
def self_test():
    assert list(extract("<p>We plan expansion of our Ontario battery plant.</p>"))
    assert not list(extract("<p>Ontario registered office</p><p>Expansion of factory in Texas</p>"))
    assert not list(extract("<p>Ontario revenue increased.</p>"))
    assert list(extract("<p>Procurement of equipment at Sudbury mine.</p>"))[0][1]=="procurement"
    assert csv_safe("=1+1")=="'=1+1"
    idx="https://www.sec.gov/Archives/edgar/data/123/000000012326000001/0000000123-26-000001-index.htm"
    fixture='<table summary="Document Format Files"><tr><td>2</td><td>Press release</td><td><a href="ex99.htm">ex99.htm</a></td><td>EX-99.1</td><td>100</td></tr><tr><td>3</td><td>Technical report</td><td><a href="report.pdf">report.pdf</a></td><td>EX-96.1</td><td>100</td></tr><tr><td>4</td><td>Graphic</td><td><a href="chart.png">chart.png</a></td><td>GRAPHIC</td><td>100</td></tr></table>'
    docs,skipped=exhibit_documents(fixture,idx)
    assert docs==[("EX-99.1",urljoin(idx,"ex99.htm")),("EX-96.1",urljoin(idx,"report.pdf"))]
    assert not skipped
    try: exhibit_documents("<html>error</html>",idx)
    except ValueError: pass
    else: raise AssertionError("missing table must fail")
    assert resolve_issuer("FFMGF",{})["cik_str"]==1641229
    assert "424B5" in FORMS
    print("Ten offline smoke checks passed.")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results",type=Path)
    p.add_argument("--days",type=int,default=14)
    selection=p.add_mutually_exclusive_group()
    selection.add_argument("--tickers",nargs="+")
    selection.add_argument("--watchlist",type=Path,help="CSV candidate register with ticker and sector columns")
    p.add_argument("--sector",help="Only collect this sector from --watchlist")
    p.add_argument("--batch-size",type=int,help="Optional diagnostic batch size; omitted scans the entire selected watchlist")
    p.add_argument("--batch-index",type=int,default=0,help="Zero-based deterministic watchlist batch")
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test: self_test(); raise SystemExit(0)
    agent=os.environ.get("SEC_USER_AGENT","").strip()
    if not a.results or not 1<=a.days<=365 or "@" not in agent:
        p.error("Set SEC_USER_AGENT to real organization/contact email; provide --results and --days 1-365.")
    if a.sector and not a.watchlist: p.error("--sector requires --watchlist")
    if a.batch_index<0 or (a.batch_size is not None and a.batch_size<1): p.error("Invalid batch arguments")
    if (a.batch_size is not None or a.batch_index!=0) and not a.watchlist: p.error("Batch arguments require --watchlist")
    if a.batch_index!=0 and a.batch_size is None: p.error("--batch-index requires --batch-size")
    tickers=a.tickers or TICKERS
    if a.watchlist:
        with a.watchlist.open(encoding="utf-8-sig",newline="") as handle:
            rows=list(csv.DictReader(handle))
        tickers=list(dict.fromkeys(row["ticker"].strip().upper() for row in rows if not a.sector or row["sector"]==a.sector))
        if not tickers or any(not re.fullmatch(r"[A-Z0-9.-]{1,15}",t) for t in tickers): p.error("Empty or invalid watchlist selection")
        if a.batch_size is not None:
            start=a.batch_index*a.batch_size
            if start>=len(tickers): p.error("Batch exceeds selected watchlist")
            print(f"Diagnostic batch {a.batch_index}: {start+1}-{min(start+a.batch_size,len(tickers))} of {len(tickers)}")
            tickers=tickers[start:start+a.batch_size]
        else:
            print(f"Full selected watchlist: {len(tickers)} ticker candidates")
    raise SystemExit(run(a.results,agent,[s.upper() for s in tickers],a.days))
