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

# December 2026: supplier search-intent guides. These are not live bid listings.
GUIDES["ontario-construction-tenders"] = (
    "How to find Ontario construction tenders and municipal bids",
    "Find official Ontario construction procurement sources, screen bid eligibility and identify early commercial project signals before a tender opens.",
    [
        ("Choose the right procurement source", "Provincial government and participating broader-public-sector competitions can be found through the Ontario Tenders Portal. Municipalities may publish through their own procurement platforms; Peel Region, for example, publishes its open bids on its bids&tenders portal. Federal procurement uses CanadaBuys. Search each relevant owner rather than assuming a single site covers all Ontario construction."),
        ("Search for the work package, not just construction", "Try terms such as mechanical upgrades, electrical distribution, roofing replacement, pumping station, civil works and building rehabilitation. Record the solicitation number, owner, work location, closing time and amendments. Confirm whether the opportunity is a request for tender, proposal or prequalification."),
        ("Check whether you can actually bid", "Read the mandatory qualifications, bonding and insurance requirements, site meeting rules, permitted communication channel and submission instructions. A prequalification notice is not an award or an unrestricted construction tender. If you are a subcontractor, identify the permitted route to qualified prime contractors."),
        ("Build a pipeline before the bid opens", "Municipal capital budgets, planning applications and environmental approvals can identify projects before a formal competition. Label these as early signals and verify whether design, tendering or construction has begun. Do not present an approved capital budget as unawarded supplier spend."),
        ("Use a repeatable weekly checklist", "Keep one record per solicitation or project, log the original source and latest checked date, and separate open bids from future research and awarded work. Use the ComIntel opportunity board for current curated research and the lifecycle register for longer-term project context; confirm every deadline and eligibility condition with the original issuer."),
    ],
    [
        ("Ontario government supplier guidance", "https://www.ontario.ca/page/doing-business-government-ontario"),
        ("Ontario Tenders Portal", "https://ontariotenders.bravosolution.com/esop/nac-host/public/web/about.html"),
        ("Peel Region bids and tenders", "https://peelregion.bidsandtenders.ca/"),
        ("CanadaBuys tender guidance", "https://canadabuys.canada.ca/en/support/searching-tender-opportunities"),
        ("ComIntel project lifecycle register", "https://comintel.ca/project-lifecycles.html"),
    ],
)

GUIDES["upcoming-industrial-projects-ontario"] = (
    "How to find upcoming industrial and factory expansion projects in Ontario",
    "A practical early-stage sales research guide for industrial equipment suppliers, manufacturers, mechanical contractors and electrical contractors.",
    [
        ("Find the first documented signal", "Search environmental notices, municipal development applications, public procurement notices and company announcements for proposed new facilities, expansion, process changes or utility upgrades. Record the legal proponent, site municipality and source date; similarly named companies may operate several sites."),
        ("Map the project lifecycle", "Separate announcement, planning, approval, design, procurement, construction, commissioning and operation. A project may skip a public milestone or return to design. Mark the latest evidenced stage and the date, not an assumed schedule. Use an award notice or direct buyer confirmation to establish purchasing status."),
        ("Match equipment to the documented process", "A production line may involve automation, pumps, compressors, power distribution or ventilation, but these are hypotheses until a specification confirms the scope. Capture named equipment and units exactly as stated, and distinguish existing assets from proposed installations. Use design capacity to assess technical fit, not to estimate an order value without evidence."),
        ("Identify the correct commercial contact", "The plant owner, engineering consultant, equipment integrator and general contractor have different roles. Verify the public business contact and whether that organization controls your package. If a formal solicitation exists, use its stated procurement channel rather than bypassing the competition."),
        ("Keep early opportunities separate from open tenders", "Use a CRM record with project identity, latest source, stage, confirmed equipment, potential trade fit, contact role and next verification action. Recheck when a new permit, procurement notice or milestone is published. ComIntel's lifecycle profiles can support this process, but do not guarantee open orders."),
    ],
    [
        ("Environmental Registry of Ontario", "https://ero.ontario.ca/search"),
        ("Ontario environmental permissions", "https://www.ontario.ca/page/environmental-permissions"),
        ("Ontario government procurement guidance", "https://www.ontario.ca/page/doing-business-government-ontario"),
        ("ComIntel manufacturing research", "https://comintel.ca/industries/manufacturing.html"),
        ("ComIntel industrial equipment research", "https://comintel.ca/industries/equipment.html"),
        ("ComIntel project lifecycle register", "https://comintel.ca/project-lifecycles.html"),
    ],
)


GUIDES["ontario-mining-projects-supplier-procurement"] = (
    "Ontario mining and quarry projects: supplier procurement guide",
    "Find mining, mineral exploration, aggregate and quarry research signals and qualify equipment opportunities by documented project stage.",
    [
        ("Separate exploration from mine development", "Ontario's mining sequence distinguishes exploration, evaluation, development, production and closure. Exploration permits may indicate drilling or field services, but do not authorize every later mining activity or establish a mine construction award. Use the Mining Lands Administration System and the original permit to check the proponent, location, activities and conditions."),
        ("Follow the actual buying milestones", "For a proposed mine, distinguish technical studies, financing, regulatory decisions, owner investment decisions, engineering packages, purchase commitments and construction. Check dated owner disclosures for awarded equipment and delivery commitments before approaching a project. A resource estimate is not an equipment budget."),
        ("Qualify quarry and aggregate equipment", "Quarry operations may require crushing, screening, conveying, dust control and water management. A water-taking renewal may concern existing operations rather than an expansion. The Danford quarry notice is an example of why a supplier should distinguish permitted water volume from pump duty and an actual equipment order."),
        ("Screen mineral processing and site services", "Potential categories include grinding, separation, slurry handling, filtration, tailings management, power distribution and maintenance. Match these categories to the documented process and determine whether an owner, EPC contractor or integrator controls purchasing. Never assume a package is open from a generic equipment list."),
        ("Maintain a dated supplier watchlist", "Record project identity, owner, latest verified milestone, official source, documented equipment, known award status and next verification action. Use ComIntel's mining directory and lifecycle register to review existing research, and verify procurement with the original source."),
    ],
    [
        ("Ontario mining sequence", "https://www.ontario.ca/page/mining-sequence"),
        ("Ontario Mining Lands Administration System", "https://www.ontario.ca/page/mining-lands-administration-system"),
        ("Ontario exploration plan and permit guide", "https://www.ontario.ca/page/exploration-plan-submission-and-permit-application-guide"),
        ("Danford quarry water-taking notice", "https://ero.ontario.ca/notice/026-1284"),
        ("ComIntel mining projects", "https://comintel.ca/industries/mining.html"),
        ("ComIntel industrial equipment research", "https://comintel.ca/industries/equipment.html"),
    ],
)

GUIDES["ontario-pumping-station-equipment-procurement"] = (
    "Ontario pumping station upgrades: pumps, controls and drive package procurement",
    "A practical guide for pump manufacturers, drive suppliers, controls integrators and water infrastructure contractors researching Ontario station projects.",
    [
        ("Determine which station and service are involved", "Identify whether the project is a wastewater lift station, water booster station, stormwater station or industrial pumping facility. Record the site, owner, source date and stated scope. These different services can require different hydraulic and electrical design criteria."),
        ("Who supplies the pump drive package?", "The procurement documents determine responsibility. A municipal owner may buy equipment directly, a prime contractor may procure a specified package, or a pump vendor or electrical integrator may supply the motor, drive and controls. Do not assume the pump OEM supplies the variable frequency drive. Check the equipment schedule, specifications, approved suppliers and division of responsibilities."),
        ("Extract specifications without inventing quantities", "Record design duty, head, pump count, motor rating, drive requirements, standby capacity, controls and installation scope only when documented. Daily permitted water volume cannot establish a pump's design duty or motor rating. Check operating conditions and redundancy requirements in engineering documents."),
        ("Separate new installation from maintenance", "An environmental approval may describe existing assets. A rehabilitation tender may require replacement, testing, servicing or temporary bypass rather than a complete station package. Read the tender and addenda for mandatory site visits, commissioning responsibilities and qualification rules."),
        ("Track the owner and procurement route", "Follow council capital plans, original municipal tender notices, consultant assignments and award announcements. Confirm the current deadline and remaining purchasing scope with the authorized channel. Use ComIntel's station and wastewater directories for source-linked context, not as proof of open orders."),
    ],
    [
        ("Environmental Registry of Ontario", "https://ero.ontario.ca/search"),
        ("Ontario environmental permissions", "https://www.ontario.ca/page/environmental-permissions"),
        ("ComIntel pumping station projects", "https://comintel.ca/industries/pumping-stations.html"),
        ("ComIntel water and wastewater research", "https://comintel.ca/industries/water-treatment.html"),
        ("ComIntel watermain construction research", "https://comintel.ca/industries/watermain-construction.html"),
    ],
)
