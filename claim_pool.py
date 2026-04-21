"""
WorkSafe Queensland Demo — Reference Data & Claim Pool Generator
================================================================
QLD workers' compensation claims domain data including:
- QLD regions, postcodes, hospitals
- Industry classifications (WorkCover QLD industry groups)
- Injury types, body locations, mechanisms of injury
- Employer pool, provider pool, assessor pool
- Fraud rule definitions
"""

import random
from datetime import date, timedelta

_SEED = 42

# ---------------------------------------------------------------------------
# QLD Regions (Statistical Areas / Hospital & Health Services)
# Population weights from ABS Census 2021 (~5.3M total QLD)
# ---------------------------------------------------------------------------

QLD_REGIONS = {
    "Brisbane South": {
        "pop_weight": 0.22,
        "postcodes": {
            "4000": "Brisbane City", "4101": "South Brisbane", "4102": "Woolloongabba",
            "4103": "Annerley", "4104": "Yeronga", "4105": "Moorooka",
            "4108": "Archerfield", "4109": "Sunnybank", "4110": "Acacia Ridge",
            "4112": "Parkinson", "4113": "Eight Mile Plains", "4114": "Woodridge",
            "4115": "Algester", "4116": "Calamvale", "4118": "Browns Plains",
            "4119": "Underwood", "4120": "Greenslopes", "4122": "Mansfield",
            "4123": "Rochedale", "4127": "Springwood", "4131": "Meadowbrook",
            "4132": "Marsden", "4133": "Waterford", "4152": "Camp Hill",
            "4154": "Gumdale", "4157": "Capalaba", "4160": "Cleveland",
            "4163": "Birkdale", "4165": "Victoria Point", "4169": "East Brisbane",
            "4170": "Morningside", "4171": "Balmoral",
        },
        "hospitals": [
            "Princess Alexandra Hospital", "Logan Hospital",
            "Queen Elizabeth II Jubilee Hospital", "Redland Hospital",
            "Beaudesert Hospital",
        ],
    },
    "Brisbane North": {
        "pop_weight": 0.19,
        "postcodes": {
            "4005": "New Farm", "4006": "Fortitude Valley", "4007": "Ascot",
            "4010": "Albion", "4011": "Clayfield", "4012": "Nundah",
            "4013": "Northgate", "4014": "Banyo", "4017": "Sandgate",
            "4018": "Fitzgibbon", "4030": "Lutwyche", "4031": "Gordon Park",
            "4032": "Chermside", "4034": "Aspley", "4035": "Albany Creek",
            "4036": "Bald Hills", "4051": "Ashgrove", "4053": "Stafford",
            "4059": "Kelvin Grove", "4060": "The Gap", "4064": "Milton",
            "4066": "Toowong", "4068": "Indooroopilly", "4069": "Chapel Hill",
            "4500": "Brendale", "4502": "Petrie", "4503": "Kallangur",
            "4505": "Burpengary", "4509": "North Lakes", "4510": "Caboolture",
        },
        "hospitals": [
            "Royal Brisbane and Women's Hospital", "The Prince Charles Hospital",
            "Redcliffe Hospital", "Caboolture Hospital",
        ],
    },
    "Gold Coast": {
        "pop_weight": 0.13,
        "postcodes": {
            "4207": "Beenleigh", "4210": "Guanaba", "4211": "Mudgeeraba",
            "4212": "Mermaid Waters", "4215": "Southport", "4216": "Biggera Waters",
            "4217": "Surfers Paradise", "4218": "Broadbeach", "4220": "Burleigh Heads",
            "4221": "Palm Beach", "4223": "Robina", "4224": "Varsity Lakes",
            "4225": "Coolangatta", "4226": "Merrimac", "4227": "Reedy Creek",
        },
        "hospitals": [
            "Gold Coast University Hospital", "Robina Hospital",
            "Pindara Private Hospital",
        ],
    },
    "Sunshine Coast": {
        "pop_weight": 0.08,
        "postcodes": {
            "4551": "Caloundra", "4553": "Mooloolah Valley", "4556": "Buderim",
            "4557": "Mooloolaba", "4558": "Maroochydore", "4559": "Woombye",
            "4560": "Nambour", "4564": "Coolum Beach", "4566": "Noosaville",
            "4567": "Noosa Heads",
        },
        "hospitals": [
            "Sunshine Coast University Hospital", "Nambour General Hospital",
            "Caloundra Hospital",
        ],
    },
    "Ipswich / West Moreton": {
        "pop_weight": 0.08,
        "postcodes": {
            "4300": "Springfield", "4301": "Redbank Plains", "4303": "Goodna",
            "4304": "Booval", "4305": "Ipswich", "4306": "Karalee",
            "4340": "Rosewood", "4341": "Laidley", "4350": "Toowoomba",
            "4352": "Highfields", "4370": "Warwick", "4380": "Stanthorpe",
        },
        "hospitals": [
            "Ipswich Hospital", "Toowoomba Hospital", "Gatton Hospital",
            "Laidley Hospital",
        ],
    },
    "Cairns / Far North": {
        "pop_weight": 0.06,
        "postcodes": {
            "4868": "Gordonvale", "4869": "Edmonton", "4870": "Cairns",
            "4871": "Mareeba", "4878": "Palm Cove", "4879": "Port Douglas",
            "4880": "Atherton", "4895": "Mission Beach",
        },
        "hospitals": [
            "Cairns Hospital", "Mareeba Hospital", "Atherton Hospital",
            "Innisfail Hospital",
        ],
    },
    "Townsville / North QLD": {
        "pop_weight": 0.05,
        "postcodes": {
            "4810": "Townsville", "4811": "Aitkenvale", "4812": "Cranbrook",
            "4814": "Kirwan", "4815": "Annandale", "4817": "Bohle Plains",
            "4820": "Charters Towers",
        },
        "hospitals": [
            "Townsville University Hospital", "Charters Towers Hospital",
        ],
    },
    "Mackay / Whitsunday": {
        "pop_weight": 0.04,
        "postcodes": {
            "4740": "Mackay", "4741": "North Mackay", "4750": "Bucasia",
            "4800": "Proserpine", "4802": "Airlie Beach",
        },
        "hospitals": ["Mackay Base Hospital", "Proserpine Hospital"],
    },
    "Central QLD": {
        "pop_weight": 0.05,
        "postcodes": {
            "4700": "Rockhampton", "4701": "North Rockhampton",
            "4710": "Yeppoon", "4720": "Emerald", "4670": "Bundaberg",
            "4680": "Gladstone",
        },
        "hospitals": [
            "Rockhampton Hospital", "Gladstone Hospital",
            "Bundaberg Hospital", "Emerald Hospital",
        ],
    },
    "Wide Bay": {
        "pop_weight": 0.05,
        "postcodes": {
            "4650": "Maryborough", "4655": "Hervey Bay", "4660": "Childers",
        },
        "hospitals": ["Hervey Bay Hospital", "Maryborough Hospital"],
    },
    "Darling Downs / South West": {
        "pop_weight": 0.03,
        "postcodes": {
            "4350": "Toowoomba", "4400": "Dalby", "4405": "Chinchilla",
            "4455": "Roma", "4470": "Longreach", "4490": "Charleville",
        },
        "hospitals": [
            "Toowoomba Hospital", "Dalby Hospital", "Roma Hospital",
        ],
    },
    "North West / Mount Isa": {
        "pop_weight": 0.02,
        "postcodes": {
            "4825": "Mount Isa", "4830": "Cloncurry",
        },
        "hospitals": ["Mount Isa Hospital"],
    },
}

# ---------------------------------------------------------------------------
# WorkCover QLD Industry Groups (ANZSIC-aligned)
# Weights reflect QLD employment distribution + claim frequency
# ---------------------------------------------------------------------------

INDUSTRIES = [
    ("Construction", 0.14, ["Civil Construction", "Residential Building", "Commercial Building", "Plumbing", "Electrical", "Roofing", "Scaffolding", "Demolition"]),
    ("Manufacturing", 0.09, ["Food Processing", "Metal Fabrication", "Machinery", "Timber Products", "Chemical Manufacturing", "Concrete Products"]),
    ("Mining", 0.04, ["Coal Mining", "Metalliferous Mining", "Quarrying", "Oil & Gas Extraction", "Mine Services"]),
    ("Agriculture", 0.05, ["Cattle Farming", "Sugar Cane", "Fruit & Vegetables", "Cotton", "Grain Growing", "Poultry Farming"]),
    ("Healthcare & Social", 0.12, ["Hospitals", "Aged Care", "Disability Services", "Medical Practices", "Allied Health", "Ambulance Services"]),
    ("Transport & Logistics", 0.08, ["Road Freight", "Rail Transport", "Warehousing", "Postal Services", "Air Transport", "Ports & Stevedoring"]),
    ("Retail Trade", 0.10, ["Supermarkets", "Hardware", "Clothing", "Fuel Retail", "Pharmacy"]),
    ("Accommodation & Food", 0.07, ["Hotels", "Restaurants", "Cafes", "Takeaway", "Catering", "Pubs & Clubs"]),
    ("Education & Training", 0.06, ["Primary Schools", "Secondary Schools", "Universities", "TAFE", "Childcare"]),
    ("Public Administration", 0.06, ["State Government", "Local Government", "Emergency Services", "Defence"]),
    ("Professional Services", 0.05, ["Legal", "Accounting", "Engineering Consulting", "IT Services", "Architecture"]),
    ("Wholesale Trade", 0.04, ["Grocery Wholesale", "Building Materials", "Machinery Wholesale", "Agricultural Supplies"]),
    ("Electricity / Gas / Water", 0.03, ["Electricity Generation", "Electricity Distribution", "Water Supply", "Gas Supply"]),
    ("Arts & Recreation", 0.02, ["Sport & Recreation", "Amusement Parks", "Gambling", "Performing Arts"]),
    ("Information & Telecomm", 0.02, ["Telecommunications", "Broadcasting", "Publishing", "ISPs"]),
    ("Rental & Real Estate", 0.02, ["Property Services", "Real Estate", "Equipment Hire"]),
    ("Administrative Services", 0.03, ["Labour Hire", "Cleaning", "Security", "Pest Control"]),
]

# ---------------------------------------------------------------------------
# Injury Types (based on Type of Occurrence Classification System — TOOCS)
# Used by WorkCover QLD / Safe Work Australia
# ---------------------------------------------------------------------------

INJURY_TYPES = [
    ("Musculoskeletal", [
        "Sprain/strain of back", "Sprain/strain of shoulder", "Sprain/strain of knee",
        "Sprain/strain of neck", "Sprain/strain of ankle", "Sprain/strain of wrist",
        "Hernia", "Disc displacement", "Tendonitis", "Rotator cuff tear",
        "Carpal tunnel syndrome", "Muscle tear",
    ], 0.40),
    ("Fracture", [
        "Fracture of finger", "Fracture of wrist", "Fracture of arm",
        "Fracture of leg", "Fracture of foot", "Fracture of rib",
        "Fracture of ankle", "Fracture of collarbone",
    ], 0.10),
    ("Wound / Laceration", [
        "Cut/laceration of hand", "Cut/laceration of finger",
        "Cut/laceration of arm", "Cut/laceration of face",
        "Puncture wound", "Degloving injury",
    ], 0.10),
    ("Contusion / Crush", [
        "Bruising of torso", "Bruising of limb", "Crush injury to hand",
        "Crush injury to foot", "Crush injury to finger",
    ], 0.08),
    ("Burns", [
        "Thermal burn — hand", "Thermal burn — arm", "Chemical burn",
        "Electrical burn", "Friction burn", "Sunburn",
    ], 0.04),
    ("Mental Health", [
        "Post-traumatic stress disorder", "Work-related anxiety",
        "Work-related depression", "Adjustment disorder",
        "Psychological injury — bullying", "Psychological injury — harassment",
    ], 0.08),
    ("Amputation", [
        "Amputation of finger", "Amputation of toe",
        "Amputation of hand", "Partial amputation — finger tip",
    ], 0.02),
    ("Eye Injury", [
        "Foreign body in eye", "Chemical splash to eye",
        "Welding flash", "Eye laceration",
    ], 0.03),
    ("Hearing Loss", [
        "Noise-induced hearing loss", "Tinnitus",
        "Acoustic trauma",
    ], 0.03),
    ("Respiratory", [
        "Occupational asthma", "Pneumoconiosis",
        "Silicosis", "Asbestosis", "Toxic inhalation",
    ], 0.03),
    ("Poisoning / Toxic Effect", [
        "Chemical poisoning", "Gas inhalation",
        "Pesticide exposure", "Solvent exposure",
    ], 0.02),
    ("Dislocation", [
        "Dislocation of shoulder", "Dislocation of knee",
        "Dislocation of finger", "Dislocation of elbow",
    ], 0.03),
    ("Heat / Cold Illness", [
        "Heat exhaustion", "Heat stroke", "Hypothermia", "Frostbite",
    ], 0.02),
    ("Electric Shock", [
        "Electric shock — low voltage", "Electric shock — high voltage",
        "Lightning strike",
    ], 0.01),
    ("Other", [
        "Foreign body other", "Insect bite/sting", "Animal bite",
        "Infectious disease exposure", "Needlestick injury",
    ], 0.01),
]

BODY_LOCATIONS = [
    "Lower back", "Shoulder", "Knee", "Hand", "Wrist", "Ankle",
    "Neck", "Elbow", "Foot", "Finger", "Head", "Eye",
    "Upper arm", "Forearm", "Hip", "Thigh", "Chest", "Abdomen",
    "Lower leg", "Upper back", "Multiple locations", "Internal organs",
]

BODY_SIDES = ["Left", "Right", "Both", "N/A"]

MECHANISMS_OF_INJURY = [
    ("Manual handling — lifting", 0.20),
    ("Manual handling — carrying", 0.08),
    ("Manual handling — pushing/pulling", 0.07),
    ("Falls from height", 0.08),
    ("Falls on same level — slip/trip", 0.10),
    ("Struck by moving object", 0.08),
    ("Struck against stationary object", 0.04),
    ("Caught in/between machinery", 0.03),
    ("Vehicle incident", 0.05),
    ("Exposure to chemicals", 0.03),
    ("Exposure to noise", 0.02),
    ("Repetitive movement", 0.06),
    ("Mental stress — work pressure", 0.05),
    ("Mental stress — workplace violence", 0.02),
    ("Contact with electricity", 0.01),
    ("Contact with heat/cold", 0.02),
    ("Bite/sting by animal", 0.01),
    ("Other/unspecified", 0.05),
]

AGENCIES_OF_INJURY = [
    "Powered equipment/machinery", "Hand tool — non-powered", "Hand tool — powered",
    "Forklift", "Truck/heavy vehicle", "Light vehicle", "Ladder",
    "Scaffold", "Floor/ground surface", "Stairs/ramp", "Chemical substance",
    "Animal", "Timber/wood", "Metal sheet/beam", "Concrete/masonry",
    "Electrical wiring/equipment", "Material being handled", "Conveyor",
    "Furniture/fittings", "Person (assailant)", "Environmental condition",
]

# ---------------------------------------------------------------------------
# Claim statuses and types
# ---------------------------------------------------------------------------

CLAIM_STATUSES = [
    ("Lodged", 0.15), ("Under Assessment", 0.12), ("Accepted — Statutory", 0.30),
    ("Accepted — Common Law", 0.05), ("Declined", 0.08), ("Withdrawn", 0.03),
    ("Under Review", 0.05), ("Settled", 0.10), ("Closed", 0.12),
]

CLAIM_TYPES = [
    ("Statutory — Weekly Compensation", 0.35),
    ("Statutory — Medical Only", 0.30),
    ("Statutory — Rehabilitation", 0.10),
    ("Statutory — Lump Sum", 0.05),
    ("Common Law — Damages", 0.08),
    ("Common Law — Work Injury Damages", 0.05),
    ("Fatality", 0.01),
    ("Self-Insurer Claim", 0.06),
]

WORK_CAPACITIES = [
    ("Full capacity", 0.10), ("Suitable duties", 0.25),
    ("Partial capacity", 0.30), ("No current capacity", 0.25),
    ("Not yet assessed", 0.10),
]

SEVERITIES = [
    ("Minor", 0.35), ("Moderate", 0.35), ("Serious", 0.20), ("Critical", 0.08), ("Fatal", 0.02),
]

LODGEMENT_CHANNELS = ["Online", "Phone", "Paper Form", "Employer Portal", "Hospital Referral"]

# ---------------------------------------------------------------------------
# Treating Providers
# ---------------------------------------------------------------------------

PROVIDER_TYPES = [
    ("GP", 0.40), ("Physiotherapist", 0.20), ("Surgeon", 0.08),
    ("Psychologist", 0.08), ("Occupational Therapist", 0.06),
    ("Chiropractor", 0.04), ("Exercise Physiologist", 0.04),
    ("Specialist Physician", 0.05), ("Rehabilitation Counsellor", 0.03),
    ("Podiatrist", 0.02),
]

PROVIDER_NAMES = [
    "Dr Sarah Mitchell", "Dr James Thompson", "Dr Priya Sharma",
    "Dr Michael O'Brien", "Dr Emily Chen", "Dr David Nguyen",
    "Dr Rachel Patel", "Dr Andrew Williams", "Dr Lisa Wang",
    "Dr Daniel Harris", "Dr Sophie Clark", "Dr Mark Johnson",
    "Dr Kate Robinson", "Dr Peter Lee", "Dr Amy Martin",
    "Physiotherapy Works Pty Ltd", "QLD Sports Physio",
    "Brisbane Occupational Therapy", "North QLD Rehab Services",
    "Sunshine Coast Allied Health", "Gold Coast Physio Centre",
    "Dr Ahmed Hassan", "Dr Fatima Ibrahim", "Dr Raj Kumar",
    "Dr Maria Santos", "Dr George Papadopoulos", "Mind Matters Psychology",
    "Townsville Chiropractic", "CQ Rehabilitation Services",
    "WorkFit Exercise Physiology",
]

# ---------------------------------------------------------------------------
# Assessors (WorkCover claims officers)
# ---------------------------------------------------------------------------

ASSESSORS = [
    ("A001", "Kim Nguyen"), ("A002", "Brett Sullivan"), ("A003", "Tamara Patel"),
    ("A004", "Chris Morley"), ("A005", "Danielle Foster"), ("A006", "Sam Tran"),
    ("A007", "Rebecca Hall"), ("A008", "Jason Cooper"), ("A009", "Megan Burke"),
    ("A010", "David Russo"), ("A011", "Laura Jenkins"), ("A012", "Nathan Clarke"),
    ("A013", "Priya Desai"), ("A014", "Tony Azzopardi"), ("A015", "Helen Zhang"),
]

# ---------------------------------------------------------------------------
# Employer Pool (QLD businesses)
# ---------------------------------------------------------------------------

QLD_EMPLOYERS = [
    ("E001", "BHP Mitsubishi Alliance", "49 006 666 000", "Mining"),
    ("E002", "Glencore Coal Queensland", "26 009 121 629", "Mining"),
    ("E003", "Rio Tinto Alcan Weipa", "51 009 672 705", "Mining"),
    ("E004", "Aurizon Holdings Ltd", "14 146 335 622", "Transport & Logistics"),
    ("E005", "Suncorp Group Ltd", "66 145 290 124", "Professional Services"),
    ("E006", "Queensland Health", "66 329 169 412", "Healthcare & Social"),
    ("E007", "Metro North Hospital & Health Service", "55 901 873 420", "Healthcare & Social"),
    ("E008", "Woolworths QLD", "88 000 014 675", "Retail Trade"),
    ("E009", "Coles QLD Distribution", "45 004 189 708", "Wholesale Trade"),
    ("E010", "JBS Australia Pty Ltd", "14 011 062 338", "Manufacturing"),
    ("E011", "Boral Ltd QLD", "13 000 560 312", "Manufacturing"),
    ("E012", "BMD Constructions Pty Ltd", "59 010 126 100", "Construction"),
    ("E013", "Hutchinson Builders Pty Ltd", "24 010 623 709", "Construction"),
    ("E014", "John Holland Group", "11 004 282 268", "Construction"),
    ("E015", "Ergon Energy", "50 087 646 062", "Electricity / Gas / Water"),
    ("E016", "Energex Ltd", "40 078 849 055", "Electricity / Gas / Water"),
    ("E017", "Queensland Rail", "68 598 872 546", "Transport & Logistics"),
    ("E018", "Star Entertainment Group", "85 149 629 023", "Accommodation & Food"),
    ("E019", "Flight Centre Travel Group", "25 003 377 188", "Professional Services"),
    ("E020", "Griffith University", "78 106 094 461", "Education & Training"),
    ("E021", "University of Queensland", "63 942 912 684", "Education & Training"),
    ("E022", "Queensland University of Technology", "83 791 724 622", "Education & Training"),
    ("E023", "Brisbane City Council", "72 178 020 439", "Public Administration"),
    ("E024", "Gold Coast City Council", "51 557 506 076", "Public Administration"),
    ("E025", "Queensland Police Service", "29 409 225 509", "Public Administration"),
    ("E026", "Queensland Fire & Emergency", "18 478 946 160", "Public Administration"),
    ("E027", "Townsville City Council", "44 741 992 072", "Public Administration"),
    ("E028", "Cannonvale Reef Gateway Hotel", "45 123 456 789", "Accommodation & Food"),
    ("E029", "Mackay Sugar Ltd", "12 007 553 311", "Agriculture"),
    ("E030", "Bundaberg Sugar Ltd", "33 009 803 766", "Agriculture"),
    ("E031", "Teys Australia Pty Ltd", "19 009 774 109", "Manufacturing"),
    ("E032", "Downer EDI Mining", "22 003 872 848", "Mining"),
    ("E033", "Thiess Pty Ltd", "87 000 179 263", "Construction"),
    ("E034", "CPB Contractors", "40 000 161 557", "Construction"),
    ("E035", "Cleanaway Waste Management", "74 101 079 122", "Administrative Services"),
    ("E036", "Spotless Group QLD", "56 012 890 873", "Administrative Services"),
    ("E037", "Bunnings Warehouse QLD", "26 008 672 179", "Retail Trade"),
    ("E038", "McDonald's Australia (QLD Stores)", "48 008 496 928", "Accommodation & Food"),
    ("E039", "Toll Group QLD", "64 004 355 258", "Transport & Logistics"),
    ("E040", "Linfox QLD", "45 078 840 886", "Transport & Logistics"),
]

# ---------------------------------------------------------------------------
# Fraud Rules & Types
# ---------------------------------------------------------------------------

FRAUD_TYPES = [
    ("Worker Fraud", [
        "Exaggerated injury claim",
        "Fabricated injury",
        "Working while receiving compensation",
        "Pre-existing condition claimed as new",
        "Multiple claims — same injury",
        "Staged accident",
        "False incapacity",
        "Identity fraud",
    ], 0.40),
    ("Employer Fraud", [
        "Understated wages declaration",
        "Worker misclassification",
        "Failure to declare workers",
        "Premium evasion — phoenix company",
        "Falsified return-to-work documentation",
        "Collusion with worker",
    ], 0.25),
    ("Provider Fraud", [
        "Inflated billing",
        "Services not rendered",
        "Upcoding treatment",
        "Unnecessary treatment extension",
        "Kickback arrangement",
        "Phantom patient billing",
        "Duplicate billing",
    ], 0.25),
    ("Organised Fraud", [
        "Fraud ring — coordinated claims",
        "Systematic premium evasion network",
        "Identity theft ring",
        "Staged workplace incident ring",
    ], 0.10),
]

FRAUD_SEVERITIES = ["Low", "Medium", "High", "Critical"]

FRAUD_RULES = [
    ("FR001", "Velocity Rule — Multiple claims in 90 days", "Frequency Analysis"),
    ("FR002", "Provider billing anomaly — 2σ above average", "Statistical Anomaly"),
    ("FR003", "Inconsistent injury description vs medical records", "Document Analysis"),
    ("FR004", "Surveillance mismatch — activity vs claim", "Investigation"),
    ("FR005", "Employer wage declaration variance >20%", "Premium Audit"),
    ("FR006", "Duplicate claim — different employer", "Cross-Reference"),
    ("FR007", "Provider referral network clustering", "Network Analysis"),
    ("FR008", "Claim timing anomaly — Monday/Friday spike", "Temporal Pattern"),
    ("FR009", "Geographic anomaly — worker address vs workplace distance", "Geospatial"),
    ("FR010", "Treatment duration outlier — 3σ above peer group", "Duration Analysis"),
    ("FR011", "Return-to-work non-compliance pattern", "Compliance Check"),
    ("FR012", "Phoenix employer detection — ABN/director match", "Entity Resolution"),
    ("FR013", "Social media activity inconsistency", "Open Source Intel"),
    ("FR014", "Historical fraud association — linked entities", "Graph Analysis"),
    ("FR015", "Claim amount outlier for injury type/industry", "Statistical Anomaly"),
]

INVESTIGATION_STATUSES = [
    ("New Alert", 0.20), ("Under Review", 0.25), ("Investigation Active", 0.20),
    ("Evidence Gathering", 0.10), ("Referred to SIU", 0.08),
    ("Closed — Substantiated", 0.07), ("Closed — Unsubstantiated", 0.05),
    ("Closed — Insufficient Evidence", 0.03), ("Referred to Police", 0.02),
]

RESOLUTION_OUTCOMES = [
    "Fraud confirmed — claim denied", "Fraud confirmed — recovery action",
    "Fraud confirmed — prosecution", "Fraud confirmed — penalty applied",
    "Suspicious but insufficient evidence", "False positive — cleared",
    "Referred to external agency", "Under ongoing monitoring",
]

INVESTIGATORS = [
    ("INV001", "Greg Patterson"), ("INV002", "Simone Lee"),
    ("INV003", "Marcus Webb"), ("INV004", "Tanya Kaur"),
    ("INV005", "Ben Fitzgerald"), ("INV006", "Angela Tran"),
    ("INV007", "Steve Moriarty"), ("INV008", "Karen Osei"),
]

# ---------------------------------------------------------------------------
# Name pools — QLD multicultural population
# ---------------------------------------------------------------------------

NAMES_ANGLO = {
    "male": ["James", "Jack", "Oliver", "Liam", "Noah", "William", "Thomas", "Ethan", "Lucas", "Benjamin", "Matt", "Andrew", "Daniel", "David", "Michael", "Chris", "Mark", "Scott", "Craig", "Ryan", "Jake", "Sam", "Brayden", "Cooper", "Riley", "Angus"],
    "female": ["Charlotte", "Olivia", "Emily", "Sophie", "Grace", "Mia", "Amelia", "Ella", "Chloe", "Isla", "Sarah", "Jessica", "Emma", "Jen", "Michelle", "Karen", "Lisa", "Nicole", "Bec", "Hannah", "Kate", "Zoe", "Sienna", "Ruby", "Willow"],
    "last": ["Smith", "Jones", "Williams", "Brown", "Wilson", "Taylor", "Anderson", "Thomas", "Jackson", "White", "Harris", "Martin", "Thompson", "Robinson", "Clark", "Lewis", "Walker", "Hall", "Young", "King", "Wright", "Hill", "Scott", "Mitchell", "Roberts", "Phillips", "Turner", "Parker", "Edwards", "Collins", "Stewart", "Morris", "Murphy", "O'Brien", "Kelly", "Campbell", "Cook", "Morgan", "Bell"],
}

NAMES_PACIFIC = {
    "male": ["Sione", "Manu", "Tui", "Sefa", "Latu", "Tevita", "Pita", "Apisai", "Josefa", "Isireli"],
    "female": ["Mele", "Sela", "Ana", "Malia", "Losana", "Litia", "Mere", "Sera", "Sina", "Seini"],
    "last": ["Taufa", "Fifita", "Vunipola", "Manu", "Fainu", "Tupou", "Fotu", "Havea", "Tuiaki", "Folau"],
}

NAMES_INDIGENOUS = {
    "male": ["Jarrah", "Kai", "Bodhi", "Jedda", "Baxter", "Darcy", "Shane", "Wayne", "Travis", "Clayton", "Dennis", "Murray"],
    "female": ["Kirra", "Marlee", "Alinta", "Jedda", "Yindi", "Sharna", "Tamika", "Keisha", "Narelle", "Jade", "Leanne"],
    "last": ["Williams", "Johnson", "Brown", "Walker", "Edwards", "Murray", "Duncan", "Foster", "Thompson", "Robinson", "Ross", "Watson"],
}

NAMES_CHINESE = {
    "male": ["Wei", "Jun", "Ming", "David", "Michael", "William", "Kevin", "Tony", "Henry", "Eric"],
    "female": ["Xin", "Ying", "Mei", "Michelle", "Lisa", "Amy", "Jenny", "Emily", "Grace", "Lily"],
    "last": ["Chen", "Wang", "Zhang", "Li", "Liu", "Yang", "Huang", "Wu", "Zhou", "Lin"],
}

NAMES_INDIAN = {
    "male": ["Raj", "Amit", "Vikram", "Arjun", "Rohit", "Sanjay", "Deepak", "Ravi", "Karthik", "Arun"],
    "female": ["Priya", "Anita", "Lakshmi", "Neha", "Pooja", "Divya", "Shreya", "Nisha", "Anjali", "Meera"],
    "last": ["Patel", "Singh", "Kumar", "Sharma", "Gupta", "Nair", "Reddy", "Rao", "Verma", "Mehta"],
}

CULTURAL_BACKGROUNDS = [
    ("anglo", 0.68, NAMES_ANGLO),
    ("pacific", 0.04, NAMES_PACIFIC),
    ("indigenous", 0.05, NAMES_INDIGENOUS),
    ("chinese", 0.06, NAMES_CHINESE),
    ("indian", 0.05, NAMES_INDIAN),
    ("anglo", 0.12, NAMES_ANGLO),
]

_total_w = sum(w for _, w, _ in CULTURAL_BACKGROUNDS)
CULTURAL_BACKGROUNDS = [(k, w / _total_w, n) for k, w, n in CULTURAL_BACKGROUNDS]


def _weighted_choice(rng, items_with_weights):
    items = [i[:-1] if isinstance(i[-1], (int, float)) and len(i) > 2 else i[:2] if len(i) >= 2 else i for i in items_with_weights]
    weights = [i[-1] for i in items_with_weights]
    return rng.choices(items, weights=weights, k=1)[0]


def build_worker_pool(n=20000):
    rng = random.Random(_SEED)
    workers = []

    regions = list(QLD_REGIONS.keys())
    region_weights = [QLD_REGIONS[r]["pop_weight"] for r in regions]

    for i in range(n):
        region_name = rng.choices(regions, weights=region_weights, k=1)[0]
        region = QLD_REGIONS[region_name]
        postcode = rng.choice(list(region["postcodes"].keys()))
        suburb = region["postcodes"][postcode]

        bg_choice = rng.choices(CULTURAL_BACKGROUNDS, weights=[w for _, w, _ in CULTURAL_BACKGROUNDS], k=1)[0]
        culture_key, _, names = bg_choice
        sex = rng.choice(["Male", "Female"])
        fname = rng.choice(names["male"] if sex == "Male" else names["female"])
        lname = rng.choice(names["last"])

        dob = date.today() - timedelta(days=rng.randint(6570, 24820))
        age = (date.today() - dob).days // 365

        employer = rng.choice(QLD_EMPLOYERS)

        phone_prefix = rng.choice(["07", "04"])
        if phone_prefix == "04":
            phone = f"04{rng.randint(10,99)} {rng.randint(100,999)} {rng.randint(100,999)}"
        else:
            phone = f"07 {rng.randint(3000,3999)} {rng.randint(1000,9999)}"

        email_domain = rng.choice(["gmail.com", "outlook.com", "yahoo.com.au", "hotmail.com", "bigpond.com", "icloud.com"])
        email = f"{fname.lower()}.{lname.lower().replace(' ', '')}{rng.randint(1,999)}@{email_domain}"

        workers.append({
            "WORKER_ID": f"WRK{100000 + i}",
            "WORKER_FIRST_NAME": fname,
            "WORKER_LAST_NAME": lname,
            "WORKER_DOB": dob,
            "WORKER_GENDER": sex,
            "WORKER_PHONE": phone,
            "WORKER_EMAIL": email,
            "WORKER_POSTCODE": postcode,
            "WORKER_SUBURB": suburb,
            "WORKER_STATE": "QLD",
            "EMPLOYER_ID": employer[0],
            "EMPLOYER_NAME": employer[1],
            "EMPLOYER_ABN": employer[2],
            "EMPLOYER_INDUSTRY": employer[3],
            "EMPLOYER_POSTCODE": postcode[:3] + "0",
            "REGION": region_name,
            "CULTURE": culture_key,
            "AGE": age,
        })
    return workers
