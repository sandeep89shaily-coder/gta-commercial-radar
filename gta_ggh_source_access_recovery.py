"""GTA Radar's evidence-based official municipal source access recovery worklist.

No emails are sent. No blocked ArcGIS access is bypassed. Every normal daily
run emits a concise file-by-file request packet for municipalities without
verified automated application-level collection. This is a *remediation*
worklist, not a lead generator or a source coverage score.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
from pathlib import Path

CONTACTS = {
    "Vaughan": {
        "email": "developmentplanning@vaughan.ca",
        "source": "https://www.vaughan.ca/about-city-vaughan/departments/development-and-parks-planning",
        "blocked": "City public planning notices require a permitted feed or city-approved export; the automated HTTP collector has returned HTTP 403.",
        "requested": "Current public development applications and notice records with City file number, site address, application type, status, project summary, applicant organization where publishable, and the original public notice/posting date.",
        "option": "City-approved PLANit/planning application data feed, downloadable official CSV, public notification email registry, or documented permitted repeat-access method. York Region application data is a separate regional review source, not an exact substitute for municipal PLANit.",
    },
    "Kitchener": {
        "email": "gis@kitchener.ca",
        "source": "https://www.kitchener.ca/council-and-city-administration/data-and-maps/open-data/",
        "blocked": "City Planning Applications Active ArcGIS layer exposes file IDs and named applicant/owner fields, but Radar's policy-aware automated queries have been robots-denied.",
        "requested": "Official Planning Applications Active records with APPLICATION_NO, ADDRESS, DESCRIPTION, APPLICANT, PROPERTY_OWNER, STATUS, FOLDERTYPE, ISSUED_BY, INDATE and original public notice date if available.",
        "option": "A City GeoHub CSV download, approved recurring CSV/GeoJSON export or documented ArcGIS REST API query access consistent with robots policy and open-data licence.",
    },
    "Richmond Hill": {
        "email": "planning@richmondhill.ca",
        "source": "https://www.richmondhill.ca/en/learn-more/Planning-Development.aspx",
        "blocked": "Official GIS development application map has file numbers; policy-aware automated ArcGIS access denied.",
        "requested": "Published active development applications with FILENUMBER, ADDRESS, DESCRIPTIONOFAPPLICATION, OWNER, APPLICATIONTYPE, STATUS, and an explicit posting/change date where available.",
        "option": "Publisher-approved CSV/GeoJSON download, permitted API/FeatureServer endpoint, or an officially supplied recurring export.",
    },
    "Newmarket": {
        "email": "planning@newmarket.ca",
        "source": "https://www.newmarket.ca/business-development/development-planning/development-applications/current-applications",
        "blocked": "Official active development ArcGIS layer exposes FILE_NUM but policy-aware automated ArcGIS access denied.",
        "requested": "Current application records with FILE_NUM, LOCATION, DESCRIPTION, OWNER, APP_TYPE, APP_STATUS, PROPOSE_LAND_USE, and the original notice/posting date if published.",
        "option": "Permitted official public data export from Open Newmarket, a compliant feed, or a publisher-provided recurring CSV.",
    },
    "Innisfil": {
        "email": "planningservices@innisfil.ca",
        "source": "https://www.innisfil.ca/building-development/planning-development/proposed-developments",
        "blocked": "The proposed-developments page lists projects and links to an engagement platform; no verified application-level feed has been identified.",
        "requested": "Current planning application register listing file number, site address, owner/applicant when publicly disclosable, application type, status, summary and original publication date.",
        "option": "A public per-application CSV/Excel/GIS export or an authorized recurring municipal planning register.",
    },
    "New Tecumseth": {
        "email": "planning@newtecumseth.ca",
        "source": "https://www.newtecumseth.ca/build-here/development/proposed-developments/",
        "blocked": "Official planning-notice detail pages link to full-notice PDF URLs that returned HTTP 404 in live checks.",
        "requested": "Accessible current Notice of Complete Application records and PDFs, with File No., site address, application type, public notice posting date, applicant and proposal summary.",
        "option": "Corrected official PDF links, official notice archive, public CSV export, or a permitted RSS/API feed.",
    },
}
# Explicit routes documented in ONTARIO_AUTHORIZED_EXPORT_REQUESTS.md.
# A web request route is not an email address.
ONTARIO_CONTACTS = {
    "Kingston": {"email":"contactus@cityofkingston.ca",
        "source":"https://www.cityofkingston.ca/building-and-renovating/building-permits/",
        "blocked":"Planning and building permit endpoints returned HTTP 503.",
        "option":"Working official CSV or replacement API for planning and building permits."},
    "Belleville": {"email":"GIS@belleville.ca",
        "source":"https://www.belleville.ca/council-and-administration/city-policies/terms-of-use/",
        "blocked":"Specific commercial reuse permission required.",
        "option":"Written permission and an approved non-personal planning export."},
    "Bradford West Gwillimbury": {"email":"",
        "source":"https://www.townofbwg.com/living-in-bwg/interactive-web-apps-and-static-maps/",
        "blocked":"Exact Growth Services Hub export endpoint not confirmed.",
        "option":"GIS Data Agreement for tabular planning and permit export."},
    "Thunder Bay": {"email":"",
        "source":"https://www.thunderbay.ca/city-hall/thunder-bay-open-data/",
        "blocked":"Existing permit GIS endpoint returned HTTP 403.",
        "option":"Official Request a Dataset form for authorized CSV or alternative service."},
    "Quinte West": {"email":"",
        "source":"https://quintewest.ca/planning-development-business/general-development-inquiries/",
        "blocked":"Exact development application map service not verified.",
        "option":"Development inquiry for map dataset and approved CSV/API."},

    "Oxford County (Woodstock, Ingersoll, Tillsonburg)": {
        "cities": ("Woodstock", "Ingersoll", "Tillsonburg"),
        "email":"planning@oxfordcounty.ca",
        "source":"https://www.oxfordcounty.ca/services-for-you/planning-and-development/contact-a-planner/",
        "blocked":"County GIS data request terms require express commercial permission (https://www.oxfordcounty.ca/services-for-you/mapping/data-requests/); public layer metadata does not establish reuse rights or permitted automated access.",
        "option":"Request approval for https://public.oxfordcounty.ca/arcgis/rest/services/CommunityPlanning/DraftPlans_and_SubdivisionsStatus/MapServer/3 (Industrial Development Status: FileNumber, Munic, Name, Status) and /0 (Draft Plans: fileno, Municipality, DATERECEIVED, SUBSTATUS), or a recurring county-approved export covering all three municipalities. Request original publication dates; edit dates alone are not evidence of a new opportunity."},
    "Orillia": {"email":"planning@orillia.ca",
        "source":"https://www.orillia.ca/build-and-invest/planning-and-development/current-development-activity/",
        "blocked":"Public register and project map available; licensed application-level feed not established.",
        "option":"Authorized project register, map export or planning-notice feed."},
    "Fort Erie": {"email":"",
        "source":"https://www.forterie.ca/build-and-invest/planning-and-development/development-approval-staff-contact/",
        "blocked":"Public application register has detail links but automated collection rights not confirmed.",
        "option":"Official approved application register export with exact file numbers and original dates."},
    "Port Colborne": {"email":"planning@portcolborne.ca",
        "source":"https://www.portcolborne.ca/planning-building-infrastructure/planning-development/current-applications",
        "blocked":"Application IDs available in public register; automated reuse terms and first publication dates unresolved.",
        "option":"Authorized register export or planning notices subscription/feed with original dates."},
    "Cornwall": {"email":"planning@cornwall.ca",
        "source":"https://www.cornwall.ca/en/build-invest/planning-and-development/site-plan-approval/",
        "blocked":"Planning notice pages and subscription available; dataset-specific open licence not established.",
        "option":"Approved planning and permits notification ingestion or recurring application export."},
    "St. Thomas": {"email":"planning@stthomas.ca",
        "source":"https://www.stthomas.ca/business-development/planning-and-development/submitting-a-planning-application/",
        "blocked":"Public register has site plans and other application IDs; permitted automated collection not established.",
        "option":"Authorized current application register export including SPC and other exact file numbers."},
    "Stratford": {"email":"planning@stratford.ca",
        "source":"https://www.stratford.ca/live-here/building-and-planning-services/planning/",
        "blocked":"Planning register available; approved machine-readable recurring access not confirmed.",
        "option":"Authorized planning export with status, including withdrawals."},
    "Sault Ste. Marie": {"email":"planning@cityssm.on.ca",
        "source":"https://saultstemarie.ca/government/city-departments/community-development-and-enterprise-services/",
        "blocked":"City website terms restrict reproduction; SooMaps data explicitly non-commercial.",
        "option":"Written permission for factual summaries and approved public-notice RSS access or application/permit export."},
    "Leamington": {"email":"planning@leamington.ca",
        "source":"https://www.leamington.ca/municipal-services/licences-and-permits/planning-applications-and-process/",
        "blocked":"Public notices and Cloudpermit portal exist; no approved application-level public export confirmed.",
        "option":"Approved Cloudpermit public metadata export or planning notification feed."},
}
CSV = "GTA_RADAR_GGH_SOURCE_ACCESS_REQUESTS.csv"
MARKDOWN = "GTA_RADAR_GGH_SOURCE_ACCESS_REQUESTS.md"
STATUS = "GTA_RADAR_GGH_SOURCE_ACCESS_RECOVERY_STATUS.json"
FIELDS = ("municipality","recipient","official_source","current_blocker",
          "request_fields","acceptable_access_methods","automated_status",
          "assisted_export_status","action","subject","email_body")
GIS_STATUS = "GTA_RADAR_GGH_OFFICIAL_GIS_STATUS.json"
GGH_STATUS = "GTA_RADAR_GGH_EXPANSION_SOURCE_STATUS.json"
EXPORT_STATUS = "GTA_RADAR_OFFICIAL_CSV_IMPORT_STATUS.json"
OTHER_GIS_STATUS = "GTA_RADAR_ADDITIONAL_CITY_GIS_STATUS.json"
FIVE_CITY_STATUS = "GTA_RADAR_FIVE_CITY_RECOVERY_STATUS.json"


def _read(path):
    try:
        value=json.loads(Path(path).read_text(encoding="utf-8"))
        return value if isinstance(value,dict) else {}
    except (ValueError,OSError):
        return {}


def _index(report, *, name="city"):
    return {r.get(name):r for r in report.get("source_status",[])
            if isinstance(r,dict) and r.get(name)}


def _email(city,data):
    return (
        "Hello Planning/Open Data team,\n\n"
        "I am working with publicly available municipal development and planning"
        " application data and am trying to access the source in a permitted,"
        " machine-readable format. I have not automated access to any restricted"
        " source endpoints.\n\n"
        f"Could you advise whether the Town/City can provide the following"
        f" publicly disclosable information for {city}:\n"
        f"{data['requested']}\n\n"
        f"An ideal option would be: {data['option']}\n\n"
        "If an official source is already available, please provide its public"
        " URL, download instructions, permitted refresh frequency and any"
        " reuse/license terms. If a published export or corrected notice link"
        " is not available, could you direct me to the appropriate open-data or"
        " records contact and explain the process or applicable fees?\n\n"
        "I only need published public planning metadata; no private applicant"
        " contact details or restricted submissions are requested.\n\n"
        "Thank you."
    )


def run(results, *, today=None, expansion_report=None, output=None):
    root=Path(results)
    root.mkdir(parents=True,exist_ok=True)
    dest=Path(output) if output is not None else root
    dest.mkdir(parents=True,exist_ok=True)
    run_date=(today or dt.date.today()).isoformat()
    gis=_index(_read(root/GIS_STATUS))
    ggh=_index(_read(root/GGH_STATUS))
    exports=_index(_read(root/EXPORT_STATUS))
    other_gis=_index(_read(root/OTHER_GIS_STATUS))
    five_city=_index(_read(root/FIVE_CITY_STATUS))
    rows=[]
    for city,data in CONTACTS.items():
        # Keep live official source observations distinct from assisted
        # exports; neither means a buyer or citywide coverage is verified.
        if city=="Kitchener":
            auto=other_gis.get(city,{})
            state=auto.get("status","NO_LIVE_STATUS")
            count=(int(auto.get("commercial_candidates",0) or 0)
                   if state in ("BASELINE_COMPLETE","COLLECTED") else 0)
        elif city=="Vaughan":
            # This source status may be from the preceding manual run,
            # because five-city collection runs after this request packet.
            auto=five_city.get(city,{})
            state=auto.get("status","NO_LIVE_STATUS")
            count=(int(auto.get("application_id_rows_this_stage",0) or 0)
                   if auto.get("automated_source_recovered_this_stage") else 0)
        else:
            auto=gis.get(city) if city in ("Richmond Hill","Newmarket") else ggh.get(city)
            state=(auto or {}).get("state","NO_LIVE_STATUS")
            count=int((auto or {}).get("application_id_rows",0) or 0)
        e=exports.get(city,{})
        assisted=e.get("status","MISSING_AUTHORIZED_EXPORT")
        need="REVIEW_SOURCE_ACCESS_AND_REQUEST_PERMITTED_EXPORT"
        if count and state in ("BASELINE_COMPLETE","COLLECTED","OFFICIAL_NOTICE_COLLECTION"):
            need="VERIFY_COVERAGE_AND_FIRST_PUBLICATION_DATES"
        elif assisted.startswith("ASSISTED_EXPORT"):
            need="VALIDATE_PUBLISHER_PROVENANCE_AND_REQUEST_RECURRING_FEED"
        rows.append({
            "municipality":city,
            "recipient":data["email"],
            "official_source":data["source"],
            "current_blocker":data["blocked"],
            "request_fields":data["requested"],
            "acceptable_access_methods":data["option"],
            "automated_status":f"{state}; extracted_application_ids={count}",
            "assisted_export_status":assisted,
            "action":need,
            "subject":f"Request for permitted public planning-application data feed — {city}",
            "email_body":_email(city,data),
        })
    if expansion_report is not None:
        current={v["city"]:v for v in expansion_report.get("coverage",[]) if isinstance(v,dict) and v.get("city")}
        for city, data in ONTARIO_CONTACTS.items():
            members=data.get("cities",(city,))
            states=[current.get(member,{}) for member in members]
            live=all(state.get("live_collection") is True for state in states)
            snapshots=sum(int(state.get("snapshot_records",0) or 0) for state in states)
            state=states[0] if len(members)==1 else {
                "status":"; ".join(member+": "+str(item.get("status","NO_LIVE_STATUS"))
                                   for member,item in zip(members,states))}
            need=("VERIFY_COVERAGE_AND_FIRST_PUBLICATION_DATES" if live else
                  "VALIDATE_PUBLISHER_PROVENANCE_AND_REQUEST_RECURRING_FEED" if snapshots else
                  "REVIEW_SOURCE_ACCESS_AND_REQUEST_PERMITTED_EXPORT")
            request=dict(data,requested="Public non-residential application or permit ID, civic site, scope, use/work type, status, application/issue/status-change dates and published valuation; exclude personal data.")
            body=_email(city,request).replace("I am working with publicly available municipal development and planning application data","I am working on ComIntel (https://comintel.ca), a commercial and industrial project intelligence platform, using publicly available municipal development and planning application data").replace("reuse/license terms","terms for read-only automated access and attributed commercial reuse of factual summaries")
            rows.append({"municipality":city,"recipient":data["email"],"official_source":data["source"],
                "current_blocker":data["blocked"],"request_fields":request["requested"],
                "acceptable_access_methods":data["option"],"automated_status":str(state.get("status","NO_LIVE_STATUS")),
                "assisted_export_status":f"AUTHORIZED_SNAPSHOT_ROWS={snapshots}","action":need,
                "subject":f"Request for permitted public planning and permit data — {city}","email_body":body})
    with (dest/CSV).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=FIELDS,extrasaction="ignore")
        w.writeheader()
        for row in rows:
            # CSV injection protection, without mangling multiline emails.
            w.writerow({k:("'"+v if isinstance(v,str) and v.startswith(("=","+","-","@")) else v)
                        for k,v in row.items() if k in FIELDS})
    lines=[
        "# GGH official source access recovery — "+run_date,
        "",
        "These are unsent municipal requests. Radar has not contacted the",
        "municipalities and does not assume access permission or citywide coverage.",
        "An existing ArcGIS source blocked by publisher policy must not be bypassed.",
        "",
    ]
    for row in rows:
        lines.extend([
            "## "+row["municipality"],"",
            "**Recipient:** "+row["recipient"],
            "**Official source:** "+row["official_source"],
            "**Automated status:** "+row["automated_status"],
            "**Assisted export:** "+row["assisted_export_status"],
            "**Next action:** "+row["action"],"",
            "**Subject:** "+row["subject"],"",
            row["email_body"],"","---","",
        ])
    (dest/MARKDOWN).write_text("\n".join(lines),encoding="utf-8")
    audit={
        "municipalities":len(rows),
        "ready_to_send_requests":sum(bool(r["recipient"]) for r in rows),
        "web_request_routes":sum(not r["recipient"] for r in rows),
        "emails_sent":0,
        "automated_access_granted_by_municipality":0,
        "municipal_replies_received":0,
        "source_status_read":{GIS_STATUS:bool(gis),GGH_STATUS:bool(ggh),
                              EXPORT_STATUS:bool(exports),
                              OTHER_GIS_STATUS:bool(other_gis),
                              FIVE_CITY_STATUS:bool(five_city)},
        "request_csv":str(dest/CSV),"request_markdown":str(dest/MARKDOWN),
        "warning":"This is an unsent request packet. Publisher approval, actual application access, source authenticity, and citywide coverage are not established.",
    }
    (dest/STATUS).write_text(json.dumps(audit,indent=2),encoding="utf-8")
    return audit
