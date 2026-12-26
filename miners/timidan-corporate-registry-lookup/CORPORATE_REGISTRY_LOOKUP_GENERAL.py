"""Return a GLEIF entity status by exact LEI or unique legal name and jurisdiction."""
import json
import re
from public_data import fetch

EXAMPLE = dict(company="5493001KJTIIGC8Y1R12", jurisdiction="US-DE")

US_CODES = "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC".split()
US_NAMES = "Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming|District of Columbia".upper().split("|")

# Country labels from the World Bank economy directory, excluding aggregates.
COUNTRIES = {
    'ARUBA': 'AW',
    'AFGHANISTAN': 'AF',
    'ANGOLA': 'AO',
    'ALBANIA': 'AL',
    'ANDORRA': 'AD',
    'UNITED ARAB EMIRATES': 'AE',
    'ARGENTINA': 'AR',
    'ARMENIA': 'AM',
    'AMERICAN SAMOA': 'AS',
    'ANTIGUA AND BARBUDA': 'AG',
    'AUSTRALIA': 'AU',
    'AUSTRIA': 'AT',
    'AZERBAIJAN': 'AZ',
    'BURUNDI': 'BI',
    'BELGIUM': 'BE',
    'BENIN': 'BJ',
    'BURKINA FASO': 'BF',
    'BANGLADESH': 'BD',
    'BULGARIA': 'BG',
    'BAHRAIN': 'BH',
    'BAHAMAS, THE': 'BS',
    'BOSNIA AND HERZEGOVINA': 'BA',
    'BELARUS': 'BY',
    'BELIZE': 'BZ',
    'BERMUDA': 'BM',
    'BOLIVIA': 'BO',
    'BRAZIL': 'BR',
    'BARBADOS': 'BB',
    'BRUNEI DARUSSALAM': 'BN',
    'BHUTAN': 'BT',
    'BOTSWANA': 'BW',
    'CENTRAL AFRICAN REPUBLIC': 'CF',
    'CANADA': 'CA',
    'SWITZERLAND': 'CH',
    'CHANNEL ISLANDS': 'JG',
    'CHILE': 'CL',
    'CHINA': 'CN',
    "COTE D'IVOIRE": 'CI',
    'CAMEROON': 'CM',
    'CONGO, DEM. REP.': 'CD',
    'CONGO, REP.': 'CG',
    'COLOMBIA': 'CO',
    'COMOROS': 'KM',
    'CABO VERDE': 'CV',
    'COSTA RICA': 'CR',
    'CUBA': 'CU',
    'CURACAO': 'CW',
    'CAYMAN ISLANDS': 'KY',
    'CYPRUS': 'CY',
    'CZECHIA': 'CZ',
    'GERMANY': 'DE',
    'DJIBOUTI': 'DJ',
    'DOMINICA': 'DM',
    'DENMARK': 'DK',
    'DOMINICAN REPUBLIC': 'DO',
    'ALGERIA': 'DZ',
    'ECUADOR': 'EC',
    'EGYPT, ARAB REP.': 'EG',
    'ERITREA': 'ER',
    'SPAIN': 'ES',
    'ESTONIA': 'EE',
    'ETHIOPIA': 'ET',
    'FINLAND': 'FI',
    'FIJI': 'FJ',
    'FRANCE': 'FR',
    'FAROE ISLANDS': 'FO',
    'MICRONESIA, FED. STS.': 'FM',
    'GABON': 'GA',
    'UNITED KINGDOM': 'GB',
    'GEORGIA': 'GE',
    'GHANA': 'GH',
    'GIBRALTAR': 'GI',
    'GUINEA': 'GN',
    'GAMBIA, THE': 'GM',
    'GUINEA-BISSAU': 'GW',
    'EQUATORIAL GUINEA': 'GQ',
    'GREECE': 'GR',
    'GRENADA': 'GD',
    'GREENLAND': 'GL',
    'GUATEMALA': 'GT',
    'GUAM': 'GU',
    'GUYANA': 'GY',
    'HONG KONG SAR, CHINA': 'HK',
    'HONDURAS': 'HN',
    'CROATIA': 'HR',
    'HAITI': 'HT',
    'HUNGARY': 'HU',
    'INDONESIA': 'ID',
    'ISLE OF MAN': 'IM',
    'INDIA': 'IN',
    'IRELAND': 'IE',
    'IRAN, ISLAMIC REP.': 'IR',
    'IRAQ': 'IQ',
    'ICELAND': 'IS',
    'ISRAEL': 'IL',
    'ITALY': 'IT',
    'JAMAICA': 'JM',
    'JORDAN': 'JO',
    'JAPAN': 'JP',
    'KAZAKHSTAN': 'KZ',
    'KENYA': 'KE',
    'KYRGYZ REPUBLIC': 'KG',
    'CAMBODIA': 'KH',
    'KIRIBATI': 'KI',
    'ST. KITTS AND NEVIS': 'KN',
    'KOREA, REP.': 'KR',
    'KUWAIT': 'KW',
    'LAO PDR': 'LA',
    'LEBANON': 'LB',
    'LIBERIA': 'LR',
    'LIBYA': 'LY',
    'ST. LUCIA': 'LC',
    'LIECHTENSTEIN': 'LI',
    'SRI LANKA': 'LK',
    'LESOTHO': 'LS',
    'LITHUANIA': 'LT',
    'LUXEMBOURG': 'LU',
    'LATVIA': 'LV',
    'MACAO SAR, CHINA': 'MO',
    'ST. MARTIN (FRENCH PART)': 'MF',
    'MOROCCO': 'MA',
    'MONACO': 'MC',
    'MOLDOVA': 'MD',
    'MADAGASCAR': 'MG',
    'MALDIVES': 'MV',
    'MEXICO': 'MX',
    'MARSHALL ISLANDS': 'MH',
    'NORTH MACEDONIA': 'MK',
    'MALI': 'ML',
    'MALTA': 'MT',
    'MYANMAR': 'MM',
    'MONTENEGRO': 'ME',
    'MONGOLIA': 'MN',
    'NORTHERN MARIANA ISLANDS': 'MP',
    'MOZAMBIQUE': 'MZ',
    'MAURITANIA': 'MR',
    'MAURITIUS': 'MU',
    'MALAWI': 'MW',
    'MALAYSIA': 'MY',
    'NAMIBIA': 'NA',
    'NEW CALEDONIA': 'NC',
    'NIGER': 'NE',
    'NIGERIA': 'NG',
    'NICARAGUA': 'NI',
    'NETHERLANDS': 'NL',
    'NORWAY': 'NO',
    'NEPAL': 'NP',
    'NAOERO': 'NR',
    'NEW ZEALAND': 'NZ',
    'OMAN': 'OM',
    'PAKISTAN': 'PK',
    'PANAMA': 'PA',
    'PERU': 'PE',
    'PHILIPPINES': 'PH',
    'PALAU': 'PW',
    'PAPUA NEW GUINEA': 'PG',
    'POLAND': 'PL',
    'PUERTO RICO (US)': 'PR',
    "KOREA, DEM. PEOPLE'S REP.": 'KP',
    'PORTUGAL': 'PT',
    'PARAGUAY': 'PY',
    'WEST BANK AND GAZA': 'PS',
    'FRENCH POLYNESIA': 'PF',
    'QATAR': 'QA',
    'ROMANIA': 'RO',
    'RUSSIAN FEDERATION': 'RU',
    'RWANDA': 'RW',
    'SAUDI ARABIA': 'SA',
    'SUDAN': 'SD',
    'SENEGAL': 'SN',
    'SINGAPORE': 'SG',
    'SOLOMON ISLANDS': 'SB',
    'SIERRA LEONE': 'SL',
    'EL SALVADOR': 'SV',
    'SAN MARINO': 'SM',
    'SOMALIA, FED. REP.': 'SO',
    'SERBIA': 'RS',
    'SOUTH SUDAN': 'SS',
    'SAO TOME AND PRINCIPE': 'ST',
    'SURINAME': 'SR',
    'SLOVAK REPUBLIC': 'SK',
    'SLOVENIA': 'SI',
    'SWEDEN': 'SE',
    'ESWATINI': 'SZ',
    'SINT MAARTEN (DUTCH PART)': 'SX',
    'SEYCHELLES': 'SC',
    'SYRIAN ARAB REPUBLIC': 'SY',
    'TURKS AND CAICOS ISLANDS': 'TC',
    'CHAD': 'TD',
    'TOGO': 'TG',
    'THAILAND': 'TH',
    'TAJIKISTAN': 'TJ',
    'TURKMENISTAN': 'TM',
    'TIMOR-LESTE': 'TL',
    'TONGA': 'TO',
    'TRINIDAD AND TOBAGO': 'TT',
    'TUNISIA': 'TN',
    'TURKIYE': 'TR',
    'TUVALU': 'TV',
    'TANZANIA': 'TZ',
    'UGANDA': 'UG',
    'UKRAINE': 'UA',
    'URUGUAY': 'UY',
    'UNITED STATES': 'US',
    'UZBEKISTAN': 'UZ',
    'ST. VINCENT AND THE GRENADINES': 'VC',
    'VENEZUELA, RB': 'VE',
    'BRITISH VIRGIN ISLANDS': 'VG',
    'VIRGIN ISLANDS (U.S.)': 'VI',
    'VIET NAM': 'VN',
    'VANUATU': 'VU',
    'SAMOA': 'WS',
    'KOSOVO': 'XK',
    'YEMEN, REP.': 'YE',
    'SOUTH AFRICA': 'ZA',
    'ZAMBIA': 'ZM',
    'ZIMBABWE': 'ZW',
    "UNITED STATES OF AMERICA": "US", "USA": "US", "UK": "GB",
    "GREAT BRITAIN": "GB", "SOUTH KOREA": "KR", "TURKEY": "TR",
}


def jurisdiction_code(value):
    area = " ".join(value.upper().replace(".", "").split())
    area = COUNTRIES.get(area, area)
    state = re.fullmatch(r"([A-Z ]+), *(?:US|USA|UNITED STATES)", area)
    if state and state[1] in US_CODES:
        return "US-" + state[1]
    if state:
        area = state[1] if state[1] in US_NAMES else area
    if area in US_NAMES and area != "GEORGIA":
        return "US-" + US_CODES[US_NAMES.index(area)]
    if state and state[1] == "GEORGIA":
        return "US-GA"
    if not re.fullmatch("[A-Z]{2}(-[A-Z0-9]{1,3})?", area):
        raise ValueError("Provide the legal jurisdiction, e.g. GB or US-DE.")
    return area


def legal_key(value):
    return " ".join(value.casefold().replace(",", " ").split()).rstrip(".")


def solve(company, jurisdiction):
    name, area = " ".join(company.split()), jurisdiction_code(jurisdiction)
    prefixed = re.fullmatch(r"LEI(?: *: *| +)([A-Z0-9]{18}[0-9]{2})", name, re.I)
    if prefixed:
        name = prefixed[1]
    if re.fullmatch("[A-Z0-9]{18}[0-9]{2}", name.upper()):
        lei = name.upper()
        data = json.loads(fetch("api.gleif.org", "/api/v1/lei-records/" + lei))["data"]
    else:
        if not 3 <= len(name) <= 160 or not any(c.isalpha() for c in name):
            raise ValueError("Supply a full legal name or LEI.")
        filters = {"filter[entity.legalName]":name, "filter[entity.jurisdiction]":area, "page[size]":50}
        doc = json.loads(fetch("api.gleif.org", "/api/v1/lei-records", **filters))
        exact = [i for i in doc["data"] if legal_key(i["attributes"]["entity"]["legalName"]["name"]) == legal_key(name)]
        if len(exact)!=1 or doc["meta"]["pagination"]["total"]!=len(doc["data"]):
            raise ValueError("Ambiguous or absent legal name. Supply the exact LEI.")
        data = exact[0]
        lei = data["id"]
    attrs = data["attributes"]
    entity = attrs["entity"]
    country = entity["jurisdiction"]
    if data["id"] != lei or attrs["lei"] != lei or not country or area not in (country, country.split("-")[0]):
        raise ValueError("Registry identifier or legal jurisdiction does not match.")
    if entity["status"] not in ("ACTIVE", "INACTIVE") or attrs["registration"]["status"] not in ("ISSUED", "RETIRED", "MERGED"):
        raise ValueError("No definitive current entity record.")
    addr = entity["legalAddress"]
    lines = [*addr["addressLines"], addr["city"], addr.get("region"), addr["postalCode"], addr["country"]]
    return dict(legal_name=entity["legalName"]["name"], registration_id=lei, active=entity["status"]=="ACTIVE",
                jurisdiction=country, registered_address=", ".join(x for x in lines if x))
