"""Nationalités proposées : codes ISO 3166-1 des 193 États membres de l'ONU,
plus le Vatican, la Palestine, Taïwan et le Kosovo. Les noms sont affichés
par le navigateur, dans la langue de l'interface."""

import json
import os

COUNTRIES = tuple("""
AF AL DZ AD AO AG AR AM AU AT AZ BS BH BD BB BY BE BZ BJ BT BO BA BW BR BN BG BF BI
CV KH CM CA CF TD CL CN CO KM CG CD CR CI HR CU CY CZ DK DJ DM DO EC EG SV GQ ER EE
SZ ET FJ FI FR GA GM GE DE GH GR GD GT GN GW GY HT HN HU IS IN ID IR IQ IE IL IT JM
JP JO KZ KE KI KP KR KW KG LA LV LB LS LR LY LI LT LU MG MW MY MV ML MT MH MR MU MX
FM MD MC MN ME MA MZ MM NA NR NP NL NZ NI NE NG MK NO OM PK PW PA PG PY PE PH PL PT
QA RO RU RW KN LC VC WS SM ST SA SN RS SC SL SG SK SI SB SO ZA SS ES LK SD SR SE CH
SY TJ TZ TH TL TG TO TT TN TR TM TV UG UA AE GB US UY UZ VU VE VN YE ZM ZW
VA PS TW XK
""".split())


def of_wikidata(qids) -> list:
    """Les pays d'aujourd'hui parmi ces fiches Wikidata, dans leur ordre, deux au plus. La fiche d'une personne donne sa
    nationalité par la fiche d'un pays ; wd_countries.json dit lequel c'est chez nous (tools/pays_wikidata.py). Un pays disparu
    n'y est pas : il ne donne rien."""
    global _WIKIDATA
    if _WIKIDATA is None:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wd_countries.json"), encoding="utf-8") as handle:
            _WIKIDATA = json.load(handle)
    return list(dict.fromkeys(_WIKIDATA[q] for q in qids or () if q in _WIKIDATA))[:2]


_WIKIDATA = None
