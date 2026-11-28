"""Evergreen, editorial research guides; not live opportunities or procurement claims."""
GUIDES = {
    "reading-ontario-development-notices": (
        "How to read Ontario development and building permit notices",
        "A practical qualification checklist for Ontario commercial construction suppliers.",
        [
            ("Start with the original application", "Record the application number, civic address, municipality, scope and source date. Search the municipal register for amendments. An address identifies a proposed site, not necessarily the applicant's office or a contractor's location."),
            ("Distinguish planning from construction", "A rezoning or official plan amendment is a land-use proposal. Site-plan review concerns development details. A building permit application may still be under review or on hold. An issued permit is stronger evidence of authorization, but it does not establish that construction has started or a subcontract remains available."),
            ("Identify your trade's actual scope", "Look for the mechanical, electrical, structural or civil work described in the record. If the notice only says renovation, do not infer quantities or an HVAC replacement. Check the supporting drawings or publicly available procurement documents."),
            ("Qualify before approaching", "Confirm project identity, current status, responsible organization, consultant or general contractor, and whether the relevant package is open. Keep the original source link and date in your CRM. Treat unresolved items as unknown, rather than as a confirmed lead."),
        ],
        [("Toronto building permit status","https://www.toronto.ca/services-payments/building-construction/building-permit/after-you-apply-for-a-building-permit/search-the-status-of-a-building-permit-application/"),("Toronto active permits open data","https://open.toronto.ca/dataset/building-permits-active-permits/")]),
    "environmental-approvals-equipment-signals": (
        "How to find industrial equipment signals in Ontario environmental approvals",
        "Learn to distinguish a proposed installation, existing equipment and approved operating scope.",
        [
            ("Search the registry by equipment or process", "Use the Environmental Registry of Ontario to look for filtration, boilers, generators, cooling towers, industrial sewage, dust collection or process upgrades. Record the ERO notice number, instrument type, proponent and location."),
            ("Read the notice stage", "A proposal is not a decision. A decision may authorize construction or operation, including equipment already installed. Read what changed compared with the existing approval; do not count every listed emission source as a new purchase."),
            ("Extract measurable scope", "Capture equipment counts, design flows, ratings and building areas only when the source supplies them. For example, a daily sewage design flow is not a pump's operating flow or a contract price. Equipment named in an approval may not have been ordered."),
            ("Verify the procurement window", "Ask whether engineering is complete, equipment is specified, vendors have been selected or commissioning has occurred. Keep the evidence separate from your sales hypothesis. For mobile facilities, distinguish registered offices from confirmed operating sites."),
        ],
        [("Environmental Registry search","https://ero.ontario.ca/search"),("Ontario environmental permissions","https://www.ontario.ca/page/environmental-permissions")]),
    "federal-tender-qualification": (
        "A supplier's guide to qualifying federal tenders in Ontario",
        "Use CanadaBuys to distinguish open competitive procurement from restricted invitations.",
        [
            ("Identify the solicitation", "Search CanadaBuys by product, service or solicitation number. Record the closing date, amendments, delivery location and procurement contact from the actual notice. A buyer's office address may differ from the delivery location."),
            ("Check eligibility first", "Read the procurement procedure and any supply-arrangement restrictions. Some competitions are restricted to qualified or invited suppliers. Do not treat a public notice as proof that any vendor can bid."),
            ("Read the requirements", "Check quantities, performance specifications, mandatory certifications, delivery schedule, installation responsibility and site-visit requirements. Verify whether amendments change the scope or deadline."),
            ("Make a bid decision", "Evaluate your technical fit, capacity, compliance, lead time and pricing. Use the solicitation's stated communication channel and question deadline. An unspecified budget should remain unknown; do not derive one from quantities alone."),
        ],
        [("CanadaBuys tender search guidance","https://canadabuys.canada.ca/en/support/searching-tender-opportunities"),("Finding tender opportunities","https://canadabuys.canada.ca/en/getting-started/preparing-sell-government/how-find-tender-opportunities")]),
    "project-value-vs-procurement": (
        "Project value versus supplier procurement: a qualification framework",
        "A practical way to interpret capital budgets, permit estimates, equipment specifications and buying status.",
        [
            ("Classify the number", "An announced capital investment may include land, engineering, construction, contingencies and installed assets. A municipal permit estimate is a declared construction estimate. Neither is a supplier's available contract value."),
            ("Separate physical scale from spend", "Floor area, equipment counts and design capacity are useful for matching capabilities, but are not prices. Record each with its unit, source and date. Do not add physical quantities to financial figures or estimate an addressable budget without a documented basis."),
            ("Use a qualification matrix", "Record four independent fields: project stage, trade fit, buyer or procurement contact, and verified package availability. Mark each as confirmed, inferred or unknown. A strong trade fit does not establish that a purchase is open."),
            ("Recheck before spending sales time", "Look for a solicitation, contractor selection notice, tender package or direct confirmation from the organization. If the project is commissioned or a permit is on hold, distinguish future service prospects from active construction work. ComIntel research is a starting point, not a guarantee of awards."),
        ],
        [("Toronto active permits open data","https://open.toronto.ca/dataset/building-permits-active-permits/"),("CanadaBuys tender guidance","https://canadabuys.canada.ca/en/getting-started/preparing-sell-government/how-find-tender-opportunities")]),
}

# Historical release-level counts only: no archived buyer contacts or expired lead records.
GUIDES["ontario-opportunity-research-snapshot-november-2026"] = (
    "Ontario commercial opportunity research: November 24–28, 2026 snapshot",
    "A dated ComIntel research sample of 27 approved public signals, not a province-wide investment or tender census.",
    [
        ("What this sample contains", "The ComIntel public release dated November 28 contained 27 records with source dates from November 24 through 27: 19 industrial and equipment records and 8 commercial development records. These are counts of published research records, not necessarily unique investments, procurement packages or new construction starts."),
        ("Procurement maturity matters", "Six records carried a public bid deadline. Four were classified as open competitive RFPs and two as restricted supply-arrangement solicitations. The other records were research signals, including proposed or granted environmental approvals, openings, development applications, funding announcements and two building applications on hold. Status is historical, not current."),
        ("What suppliers can learn", "The sample demonstrates why equipment descriptions, approvals and capital costs need separate interpretation. Screen for trade fit and current buying status rather than treating all 27 signals as open contracts. Confirm deadlines and eligibility directly with the publisher."),
        ("Method and limitations", "This snapshot counts the approved November 28 ComIntel release only; it is not a random or comprehensive sample of Ontario activity. Coverage and publication rights vary by source. No supplier revenue estimate or province-wide growth rate is inferred. Historical aggregate counts remain useful for explaining the research method; individual leads continue to expire from the five-day public board."),
    ],
    [("Current ComIntel opportunity monitor","https://comintel.ca/opportunities.html"),("Environmental Registry of Ontario","https://ero.ontario.ca/search"),("CanadaBuys procurement guidance","https://canadabuys.canada.ca/en/support/searching-tender-opportunities"),("Toronto active building permits","https://open.toronto.ca/dataset/building-permits-active-permits/")],
)
