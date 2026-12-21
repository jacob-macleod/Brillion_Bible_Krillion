#!/usr/bin/env python3
"""
Build questions.js for The Concordance (Bible Krillion) using raw KJV mention counts.

Data sources in ./data/:
  - en_kjv.json  (from https://github.com/thiagobodruk/bible)
  - places.json  (from https://github.com/robertrouse/theographic-bible-metadata / viz.bible)
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
OUT_JS = ROOT / "questions.js"
OUT_JSON = ROOT / "questions.json"

TIERS = [
    {"id": "household", "label": "Household Name", "points": 10},
    {"id": "well-known", "label": "Well-Known", "points": 30},
    {"id": "uncommon", "label": "Uncommon", "points": 60},
    {"id": "rare", "label": "Rare", "points": 85},
    {"id": "obscure", "label": "Obscure", "points": 100},
]


def load_kjv():
    with open(DATA_DIR / "en_kjv.json", encoding="utf-8-sig") as f:
        books = json.load(f)
    verses = []
    for book in books:
        bname = book["name"]
        for c_idx, ch in enumerate(book["chapters"], start=1):
            for v_idx, text in enumerate(ch, start=1):
                verses.append((f"{bname} {c_idx}:{v_idx}", text))
    return verses


def build_token_index(verses):
    """Build fast exact-token index for single words (preserving hyphens)."""
    token_re = re.compile(r"[A-Za-z]+(?:-[A-Za-z]+)*")
    ci_counts = {}
    ci_verses = {}
    ci_first = {}
    cs_counts = {}
    cs_verses = {}
    cs_first = {}
    for ref, text in verses:
        seen_ci = set()
        seen_cs = set()
        for m in token_re.finditer(text):
            w = m.group(0)
            wl = w.lower()
            ci_counts[wl] = ci_counts.get(wl, 0) + 1
            if wl not in seen_ci:
                seen_ci.add(wl)
                ci_verses[wl] = ci_verses.get(wl, 0) + 1
                if wl not in ci_first:
                    ci_first[wl] = ref
            cs_counts[w] = cs_counts.get(w, 0) + 1
            if w not in seen_cs:
                seen_cs.add(w)
                cs_verses[w] = cs_verses.get(w, 0) + 1
                if w not in cs_first:
                    cs_first[w] = ref
    return {
        "ci_counts": ci_counts,
        "ci_verses": ci_verses,
        "ci_first": ci_first,
        "cs_counts": cs_counts,
        "cs_verses": cs_verses,
        "cs_first": cs_first,
    }


def count_terms(verses, index, terms, case_sensitive=False):
    """Return (total_mentions, verse_count, first_ref) for whole-word/hyphen-safe terms."""
    cleaned = sorted({t.strip() for t in terms if t.strip()}, key=len, reverse=True)
    # Fast path when all terms are single hyphen-safe tokens
    if all(" " not in t for t in cleaned):
        counts = index["cs_counts"] if case_sensitive else index["ci_counts"]
        vcounts = index["cs_verses"] if case_sensitive else index["ci_verses"]
        firsts = index["cs_first"] if case_sensitive else index["ci_first"]
        total = 0
        # If multiple terms, compute exact verse union via regex only if >1 match
        matched = []
        for t in cleaned:
            key = t if case_sensitive else t.lower()
            c = counts.get(key, 0)
            if c:
                total += c
                matched.append(key)
        if not matched:
            return 0, 0, ""
        if len(matched) == 1:
            k = matched[0]
            return total, vcounts[k], firsts[k]
        # Multiple matched terms: scan verses only with simple substring guard
        flags = 0 if case_sensitive else re.IGNORECASE
        pattern = re.compile(
            r"(?<![A-Za-z-])(?:" + "|".join(re.escape(t) for t in cleaned) + r")(?![A-Za-z-])",
            flags,
        )
        total = 0
        vcount = 0
        first_ref = ""
        for ref, text in verses:
            ms = pattern.findall(text)
            if ms:
                total += len(ms)
                vcount += 1
                if not first_ref:
                    first_ref = ref
        return total, vcount, first_ref

    flags = 0 if case_sensitive else re.IGNORECASE
    pattern = re.compile(
        r"(?<![A-Za-z-])(?:" + "|".join(re.escape(t) for t in cleaned) + r")(?![A-Za-z-])",
        flags,
    )
    total = 0
    vcount = 0
    first_ref = ""
    for ref, text in verses:
        matches = pattern.findall(text)
        if matches:
            total += len(matches)
            vcount += 1
            if not first_ref:
                first_ref = ref
    return total, vcount, first_ref


def assign_tier(mentions, thresholds):
    """thresholds = (t_household, t_wellknown, t_uncommon, t_rare) minimum counts."""
    h, w, u, r = thresholds
    if mentions >= h:
        return TIERS[0]
    if mentions >= w:
        return TIERS[1]
    if mentions >= u:
        return TIERS[2]
    if mentions >= r:
        return TIERS[3]
    return TIERS[4]


def entry(name, search_terms=None, aliases=None, note=""):
    if search_terms is None:
        search_terms = [name]
    if aliases is None:
        aliases = []
    return {
        "name": name,
        "search": search_terms,
        "aliases": aliases,
        "note": note,
    }


def build_kings():
    return [
        # United Monarchy
        entry("Saul", ["Saul"], note="First king of Israel (count also includes Saul of Tarsus)."),
        entry("Ish-bosheth", ["Ish-bosheth", "Ishbosheth"], ["Ishbosheth", "Esh-baal"], "Son of Saul, reigned over Israel briefly."),
        entry("David", ["David"]),
        entry("Solomon", ["Solomon"]),
        # Kings of Judah
        entry("Rehoboam", ["Rehoboam"]),
        entry("Abijah", ["Abijah", "Abijam"], ["Abijam"], "Also spelled Abijam in 1 Kings."),
        entry("Asa", ["Asa"]),
        entry("Jehoshaphat", ["Jehoshaphat"]),
        entry("Jehoram", ["Jehoram", "Joram"], ["Joram"], "Name shared by kings of both Judah and Israel."),
        entry("Ahaziah", ["Ahaziah"], note="Name shared by kings of both Judah and Israel."),
        entry("Athaliah", ["Athaliah"], note="Usurped the throne of Judah (sole reigning queen)."),
        entry("Joash", ["Joash", "Jehoash"], ["Jehoash"], "Name shared by kings of both Judah and Israel."),
        entry("Amaziah", ["Amaziah"]),
        entry("Uzziah", ["Uzziah", "Azariah"], ["Azariah"], "Also called Azariah; count includes other Azariahs."),
        entry("Jotham", ["Jotham"]),
        entry("Ahaz", ["Ahaz"]),
        entry("Hezekiah", ["Hezekiah"]),
        entry("Manasseh", ["Manasseh"], note="Count also includes the tribe/son of Joseph."),
        entry("Amon", ["Amon"]),
        entry("Josiah", ["Josiah"]),
        entry("Jehoahaz", ["Jehoahaz"], note="Name shared by kings of Judah and Israel."),
        entry("Jehoiakim", ["Jehoiakim", "Eliakim"], ["Eliakim"], "Originally named Eliakim."),
        entry("Jehoiachin", ["Jehoiachin", "Jeconiah", "Coniah"], ["Jeconiah", "Coniah"], "Also called Jeconiah or Coniah."),
        entry("Zedekiah", ["Zedekiah", "Mattaniah"], ["Mattaniah"], "Last king of Judah."),
        # Kings of Northern Israel
        entry("Jeroboam", ["Jeroboam"]),
        entry("Nadab", ["Nadab"], note="Count also includes Aaron's son Nadab."),
        entry("Baasha", ["Baasha"]),
        entry("Elah", ["Elah"]),
        entry("Zimri", ["Zimri"], note="Reigned only 7 days in Israel."),
        entry("Tibni", ["Tibni"], note="Rival claimant to the throne of Israel."),
        entry("Omri", ["Omri"]),
        entry("Ahab", ["Ahab"]),
        entry("Jehu", ["Jehu"]),
        entry("Shallum", ["Shallum"], note="Reigned one month; name shared by other figures."),
        entry("Menahem", ["Menahem"]),
        entry("Pekahiah", ["Pekahiah"]),
        entry("Pekah", ["Pekah"]),
        entry("Hoshea", ["Hoshea"], note="Last king of the northern kingdom of Israel."),
        # Genesis 14 & Patriarchal-era Kings
        entry("Melchizedek", ["Melchizedek", "Melchisedec"], ["Melchisedec"], "King of Salem and priest of the most high God."),
        entry("Amraphel", ["Amraphel"], note="King of Shinar (Genesis 14)."),
        entry("Arioch", ["Arioch"], note="King of Ellasar (Genesis 14; also a captain in Daniel)."),
        entry("Chedorlaomer", ["Chedorlaomer"], note="King of Elam (Genesis 14)."),
        entry("Tidal", ["Tidal"], note="King of nations (Genesis 14)."),
        entry("Bera", ["Bera"], note="King of Sodom (Genesis 14)."),
        entry("Birsha", ["Birsha"], note="King of Gomorrah (Genesis 14)."),
        entry("Shinab", ["Shinab"], note="King of Admah (Genesis 14)."),
        entry("Shemeber", ["Shemeber"], note="King of Zeboiim (Genesis 14)."),
        entry("Abimelech", ["Abimelech"], note="King of Gerar (also name of Gideon's son)."),
        # Edomite Kings (Genesis 36)
        entry("Bela", ["Bela"], note="First king of Edom (also a son of Benjamin / place)."),
        entry("Jobab", ["Jobab"], note="King of Edom (Genesis 36)."),
        entry("Husham", ["Husham"], note="King of Edom (Genesis 36)."),
        entry("Hadad", ["Hadad"], note="King of Edom / adversary of Solomon."),
        entry("Samlah", ["Samlah"], note="King of Edom (Genesis 36)."),
        entry("Baal-hanan", ["Baal-hanan"], ["Baalhanan"], "King of Edom (Genesis 36)."),
        entry("Hadar", ["Hadar"], note="King of Edom (Genesis 36)."),
        # Conquest / Judges / Neighboring Kings
        entry("Sihon", ["Sihon"], note="King of the Amorites."),
        entry("Og", ["Og"], note="King of Bashan."),
        entry("Balak", ["Balak"], note="King of Moab who hired Balaam."),
        entry("Evi", ["Evi"], note="One of five kings of Midian (Numbers 31:8)."),
        entry("Rekem", ["Rekem"], note="King of Midian (Numbers 31:8)."),
        entry("Zur", ["Zur"], note="King/prince of Midian."),
        entry("Hur", ["Hur"], note="King of Midian (count also includes Aaron's helper Hur)."),
        entry("Reba", ["Reba"], note="King of Midian (Numbers 31:8)."),
        entry("Zebah", ["Zebah"], note="King of Midian defeated by Gideon."),
        entry("Zalmunna", ["Zalmunna"], note="King of Midian defeated by Gideon."),
        entry("Adoni-bezek", ["Adoni-bezek"], ["Adonibezek"], "Canaanite king in Judges 1."),
        entry("Adoni-zedec", ["Adoni-zedec", "Adoni-zedek"], ["Adonizedec", "Adonizedek"], "King of Jerusalem (Joshua 10)."),
        entry("Hoham", ["Hoham"], note="King of Hebron (Joshua 10:3)."),
        entry("Piram", ["Piram"], note="King of Jarmuth (Joshua 10:3)."),
        entry("Japhia", ["Japhia"], note="King of Lachish (Joshua 10:3)."),
        entry("Debir", ["Debir"], note="King of Eglon (count also includes the city Debir)."),
        entry("Horam", ["Horam"], note="King of Gezer (Joshua 10:33)."),
        entry("Jabin", ["Jabin"], note="King of Hazor."),
        entry("Cushan-rishathaim", ["Cushan-rishathaim"], ["Cushanrishathaim"], "King of Mesopotamia (Judges 3)."),
        entry("Eglon", ["Eglon"], note="King of Moab in Judges 3 (count also includes town Eglon)."),
        entry("Agag", ["Agag"], note="King of the Amalekites."),
        entry("Achish", ["Achish"], note="Philistine king of Gath."),
        entry("Nahash", ["Nahash"], note="King of the Ammonites."),
        entry("Hanun", ["Hanun"], note="King of the Ammonites."),
        entry("Baalis", ["Baalis"], note="King of the Ammonites (Jeremiah 40:14)."),
        entry("Mesha", ["Mesha"], note="King of Moab (2 Kings 3:4)."),
        entry("Talmai", ["Talmai"], note="King of Geshur (also one of the sons of Anak)."),
        entry("Toi", ["Toi", "Tou"], ["Tou"], "King of Hamath (also spelled Tou in 1 Chron.)."),
        entry("Hiram", ["Hiram", "Huram"], ["Huram"], "King of Tyre (also spelled Huram)."),
        entry("Ethbaal", ["Ethbaal"], note="King of the Zidonians, father of Jezebel."),
        entry("Hadadezer", ["Hadadezer", "Hadarezer"], ["Hadarezer"], "King of Zobah."),
        entry("Rezon", ["Rezon"], note="Adversary of Solomon who reigned in Damascus."),
        entry("Ben-hadad", ["Ben-hadad"], ["Benhadad"], "King(s) of Syria."),
        entry("Hazael", ["Hazael"], note="King of Syria."),
        entry("Rezin", ["Rezin"], note="King of Syria."),
        # Egypt
        entry("Pharaoh", ["Pharaoh"], note="Title for kings of Egypt (generic)."),
        entry("Shishak", ["Shishak"], note="King of Egypt who invaded Judah."),
        entry("So", ["So"], note="Host check: 'So' is a common English word — actual king of Egypt appears only once (2 Kings 17:4)!", aliases=["So king of Egypt"]),
        entry("Tirhakah", ["Tirhakah"], note="King of Ethiopia/Egypt (2 Kings 19:9)."),
        entry("Necho", ["Necho", "Pharaoh-nechoh", "Pharaoh-necho"], ["Pharaoh-nechoh", "Pharaoh-necho", "Nechoh"], "King of Egypt."),
        entry("Pharaoh-hophra", ["Pharaoh-hophra", "Hophra"], ["Hophra"], "King of Egypt (Jeremiah 44:30)."),
        # Assyria
        entry("Tiglath-pileser", ["Tiglath-pileser", "Tilgath-pilneser", "Pul"], ["Tilgath-pilneser", "Pul"], "King of Assyria (also called Pul)."),
        entry("Shalmaneser", ["Shalmaneser"], note="King of Assyria."),
        entry("Sargon", ["Sargon"], note="King of Assyria (Isaiah 20:1)."),
        entry("Sennacherib", ["Sennacherib"], note="King of Assyria."),
        entry("Esar-haddon", ["Esar-haddon"], ["Esarhaddon"], "King of Assyria."),
        # Babylon & Persia
        entry("Nebuchadnezzar", ["Nebuchadnezzar", "Nebuchadrezzar"], ["Nebuchadrezzar"], "King of Babylon (also spelled Nebuchadrezzar)."),
        entry("Evil-merodach", ["Evil-merodach"], ["Evilmerodach"], "King of Babylon."),
        entry("Belshazzar", ["Belshazzar"], note="Co-regent/king in Babylon (Daniel 5)."),
        entry("Merodach-baladan", ["Merodach-baladan", "Berodach-baladan"], ["Berodach-baladan"], "King of Babylon."),
        entry("Darius", ["Darius"], note="Persian/Median king(s)."),
        entry("Cyrus", ["Cyrus"], note="King of Persia."),
        entry("Ahasuerus", ["Ahasuerus"], note="King of Persia (Esther / Xerxes)."),
        entry("Artaxerxes", ["Artaxerxes"], note="King of Persia."),
        # New Testament & Extra
        entry("Herod", ["Herod"], note="Herodian kings (Herod the Great, Antipas, Agrippa I)."),
        entry("Archelaus", ["Archelaus"], note="Son of Herod, ruled Judea (Matthew 2:22)."),
        entry("Agrippa", ["Agrippa"], note="Herod Agrippa II (Acts 25-26)."),
        entry("Aretas", ["Aretas"], note="King of Nabatea/Damascus (2 Cor 11:32)."),
        entry("Lemuel", ["Lemuel"], note="King named in Proverbs 31."),
        entry("Augustus", ["Augustus"], note="Roman emperor (Caesar Augustus, Luke 2:1)."),
        entry("Tiberius", ["Tiberius"], note="Roman emperor (Luke 3:1)."),
        entry("Claudius", ["Claudius"], note="Roman emperor (Acts 11:28, 18:2)."),
        entry("Jesus", ["Jesus"], note="King of kings! (Included for fun — host can allow or not.)"),
    ]


def build_cities():
    # Start from Theographic places.json where featureType == 'City'
    with open(DATA_DIR / "places.json", encoding="utf-8") as f:
        places = json.load(f)

    by_key = {}
    alias_map = {
        "Sidon": (["Sidon", "Zidon"], ["Zidon"]),
        "Tyre": (["Tyre", "Tyrus"], ["Tyrus"]),
        "Caesarea": (["Caesarea", "Cesarea"], ["Cesarea"]),
        "Colossae": (["Colosse", "Colossae"], ["Colosse"]),
        "Berea": (["Berea", "Beroea"], ["Beroea"]),
        "Pergamum": (["Pergamos", "Pergamum"], ["Pergamos"]),
        "Ashkelon": (["Ashkelon", "Askelon", "Ascalon"], ["Askelon", "Ascalon"]),
        "Beersheba": (["Beersheba", "Beer-sheba"], ["Beer-sheba"]),
        "Bethlehem": (["Beth-lehem", "Bethlehem"], ["Beth-lehem"]),
        "Bethel": (["Beth-el", "Bethel"], ["Beth-el"]),
        "En-gedi": (["En-gedi", "Engedi"], ["Engedi"]),
        "Kadesh-barnea": (["Kadesh-barnea"], ["Kadeshbarnea"]),
        "Ramoth-gilead": (["Ramoth-gilead"], ["Ramothgilead"]),
        "Abel-meholah": (["Abel-meholah"], ["Abelmeholah"]),
        "Kirjath-jearim": (["Kirjath-jearim", "Kiriath-jearim"], ["Kiriath-jearim"]),
        "Kirjath-arba": (["Kirjath-arba", "Kiriath-arba"], ["Kiriath-arba"]),
        "Timnath-serah": (["Timnath-serah"], ["Timnathserah"]),
        "Beth-shan": (["Beth-shan", "Beth-shean"], ["Beth-shean", "Bethshan", "Bethshean"]),
        "Beth-horon": (["Beth-horon"], ["Bethhoron"]),
        "Beth-peor": (["Beth-peor"], ["Bethpeor"]),
        "Sychar": (["Sychar"], []),
        "Sarepta": (["Sarepta", "Zarephath"], ["Zarephath"]),
        "Ptolemais": (["Ptolemais", "Accho"], ["Accho", "Acco"]),
        "Capernaum": (["Capernaum"], []),
        "Chorazin": (["Chorazin"], []),
        "Bethsaida": (["Bethsaida"], []),
    }

    skip_names = {"Ashdod's", "river", "Holy Place", "most holy place", "Dan", "Gad", "Asher"}
    for p in places:
        f = p["fields"]
        if f.get("featureType") != "City":
            continue
        name = (f.get("kjvName") or f.get("displayTitle") or "").strip()
        if not name or name in skip_names or "'" in name:
            continue
        # Remove numbering like "Mizpah 1"
        name = re.sub(r"\s+\d+$", "", name).strip()
        key = name.lower()
        if key in by_key:
            continue
        if name in alias_map:
            search, aliases = alias_map[name]
        else:
            search = [name]
            aliases = []
        note = ""
        if name == "Ai":
            note = "City east of Bethel (also avoid matching lowercase words — counted case-sensitively separately)."
        by_key[key] = entry(name, search, aliases, note)

    # Add major biblical cities/towns missing from featureType == 'City'
    extras = [
        entry("Bethel", ["Beth-el", "Bethel"], ["Beth-el"]),
        entry("Gibeah", ["Gibeah"]),
        entry("Jezreel", ["Jezreel"]),
        entry("Kadesh", ["Kadesh"]),
        entry("Rabbah", ["Rabbah", "Rabbath"], ["Rabbath"]),
        entry("Hormah", ["Hormah"]),
        entry("Debir", ["Debir"]),
        entry("Samaria", ["Samaria"]),
        entry("Nineveh", ["Nineveh"]),
        entry("Gomorrah", ["Gomorrah", "Gomorrha"], ["Gomorrha"]),
        entry("Ur", ["Ur"]),
        entry("Haran", ["Haran"]),
        entry("Zoar", ["Zoar"]),
        entry("Ephesus", ["Ephesus"]),
        entry("Corinth", ["Corinth"]),
        entry("Rome", ["Rome"]),
        entry("Athens", ["Athens"]),
        entry("Philippi", ["Philippi"]),
        entry("Thessalonica", ["Thessalonica"]),
        entry("Colossae", ["Colosse", "Colossae"], ["Colosse"]),
        entry("Laodicea", ["Laodicea"]),
        entry("Smyrna", ["Smyrna"]),
        entry("Pergamos", ["Pergamos", "Pergamum"], ["Pergamum"]),
        entry("Thyatira", ["Thyatira"]),
        entry("Sardis", ["Sardis"]),
        entry("Philadelphia", ["Philadelphia"]),
        entry("Antioch", ["Antioch"]),
        entry("Tarsus", ["Tarsus"]),
        entry("Lystra", ["Lystra"]),
        entry("Derbe", ["Derbe"]),
        entry("Iconium", ["Iconium"]),
        entry("Berea", ["Berea", "Beroea"], ["Beroea"]),
        entry("Troas", ["Troas"]),
        entry("Miletus", ["Miletus"]),
        entry("Joppa", ["Joppa"]),
        entry("Lydda", ["Lydda"]),
        entry("Caesarea", ["Caesarea", "Cesarea"], ["Cesarea"]),
        entry("Cana", ["Cana"]),
        entry("Nain", ["Nain"]),
        entry("Bethany", ["Bethany"]),
        entry("Emmaus", ["Emmaus"]),
        entry("Capernaum", ["Capernaum"]),
        entry("Bethsaida", ["Bethsaida"]),
        entry("Chorazin", ["Chorazin"]),
        entry("Magdala", ["Magdala"]),
        entry("Sychar", ["Sychar"]),
        entry("Nazareth", ["Nazareth"]),
        entry("Bethlehem", ["Beth-lehem", "Bethlehem"], ["Beth-lehem"]),
        entry("Jerusalem", ["Jerusalem"]),
        entry("Jericho", ["Jericho"]),
        entry("Shiloh", ["Shiloh"]),
        entry("Tekoa", ["Tekoa", "Tekoah"], ["Tekoah"]),
        entry("Anathoth", ["Anathoth"]),
        entry("Susa", ["Shushan", "Susa"], ["Shushan"], "Called Shushan in KJV."),
        entry("Ecbatana", ["Achmetha"], ["Achmetha"], "Called Achmetha in KJV (Ezra 6:2)."),
        entry("Persepolis", [], [], "Not explicitly named in KJV."),
        entry("Megiddo", ["Megiddo", "Megiddon"], ["Megiddon"]),
        entry("Gezer", ["Gezer"]),
        entry("Lachish", ["Lachish"]),
        entry("Ekron", ["Ekron"]),
        entry("Ashdod", ["Ashdod", "Azotus"], ["Azotus"]),
        entry("Ashkelon", ["Ashkelon", "Askelon"], ["Askelon"]),
        entry("Gaza", ["Gaza"]),
        entry("Gath", ["Gath"]),
        entry("Ziklag", ["Ziklag"]),
        entry("En-gedi", ["En-gedi", "Engedi"], ["Engedi"]),
        entry("Nob", ["Nob"]),
        entry("Zarephath", ["Zarephath", "Sarepta"], ["Sarepta"]),
        entry("Arimathea", ["Arimathaea"], ["Arimathaea"], "Spelled Arimathaea in KJV."),
        entry("Pella", [], [], "Not named in KJV."),
    ]
    for e in extras:
        if e["name"].lower() not in by_key and e["search"]:
            by_key[e["name"].lower()] = e

        # Remove problematic duplicates/typos from places.json
    if "salt" in by_key:
        del by_key["salt"]
    if "adam" in by_key:
        by_key["adam"]["note"] = "City near the Jordan (Joshua 3:16); KJV count also includes Adam the first man."
    if "dan" in by_key:
        by_key["dan"]["note"] = "Northern city of Israel (count includes tribe/person Dan)."
    if "laban" in by_key:
        by_key["laban"]["note"] = "Town mentioned in Deuteronomy 1:1 (manual count excludes Laban, Jacob's uncle)."
    if "on" in by_key:
        del by_key["on"]  # English preposition "on" destroys raw count
    if "no" in by_key:
        del by_key["no"]  # English word "no" destroys raw count
    if "ai" in by_key:
        by_key["ai"]["note"] = "City conquered by Joshua (case-sensitive count)."
    if "ur" in by_key:
        by_key["ur"]["note"] = "Ur of the Chaldees, birthplace of Abraham."

    return list(by_key.values())


def build_nations():
    return [
        # Major Nations & Empires
        entry("Israel", ["Israel", "Israelite", "Israelites"], ["Israelite", "Israelites"]),
        entry("Judah", ["Judah", "Jew", "Jews", "Jewish"], ["Jew", "Jews", "Jewish"]),
        entry("Egypt", ["Egypt", "Egyptian", "Egyptians"], ["Egyptian", "Egyptians"]),
        entry("Babylon", ["Babylon", "Babylonian", "Babylonians", "Babylonia", "Chaldea", "Chaldean", "Chaldeans", "Chaldees"], ["Babylonian", "Babylonians", "Babylonia", "Chaldea", "Chaldeans", "Chaldees"]),
        entry("Assyria", ["Assyria", "Assyrian", "Assyrians", "Asshur"], ["Assyrian", "Assyrians", "Asshur"]),
        entry("Syria", ["Syria", "Syrian", "Syrians", "Aram", "Aramean", "Arameans"], ["Syrian", "Syrians", "Aram", "Aramean", "Arameans"]),
        entry("Persia", ["Persia", "Persian", "Persians"], ["Persian", "Persians"]),
        entry("Media", ["Media", "Mede", "Medes"], ["Mede", "Medes"]),
        entry("Greece", ["Greece", "Grecia", "Greek", "Greeks", "Grecian", "Grecians"], ["Grecia", "Greek", "Greeks", "Grecian", "Grecians"]),
        entry("Rome", ["Rome", "Roman", "Romans"], ["Roman", "Romans"]),
        # Neighbors & Rival Peoples
        entry("Philistia", ["Philistia", "Philistine", "Philistines", "Palestina", "Palestine"], ["Philistine", "Philistines", "Palestina", "Palestine"]),
        entry("Moab", ["Moab", "Moabite", "Moabites", "Moabitess"], ["Moabite", "Moabites", "Moabitess"]),
        entry("Edom", ["Edom", "Edomite", "Edomites", "Idumea", "Idumaea"], ["Edomite", "Edomites", "Idumea", "Idumaea"]),
        entry("Ammon", ["Ammon", "Ammonite", "Ammonites", "Ammonitess"], ["Ammonite", "Ammonites", "Ammonitess"]),
        entry("Midian", ["Midian", "Midianite", "Midianites", "Midianitish"], ["Midianite", "Midianites", "Midianitish"]),
        entry("Amalek", ["Amalek", "Amalekite", "Amalekites"], ["Amalekite", "Amalekites"]),
        entry("Canaan", ["Canaan", "Canaanite", "Canaanites", "Canaanitess", "Canaanitish"], ["Canaanite", "Canaanites"]),
        entry("Samaria", ["Samaria", "Samaritan", "Samaritans"], ["Samaritan", "Samaritans"]),
        entry("Galilee", ["Galilee", "Galilean", "Galileans", "Galilaean", "Galilaeans"], ["Galilean", "Galileans"]),
        # Peoples of the Land
        entry("Amorites", ["Amorite", "Amorites"], ["Amorite"]),
        entry("Hittites", ["Hittite", "Hittites"], ["Hittite"]),
        entry("Jebusites", ["Jebusite", "Jebusites"], ["Jebusite"]),
        entry("Hivites", ["Hivite", "Hivites"], ["Hivite"]),
        entry("Perizzites", ["Perizzite", "Perizzites"], ["Perizzite"]),
        entry("Girgashites", ["Girgashite", "Girgashites", "Girgasite"], ["Girgashite", "Girgasite"]),
        entry("Kenites", ["Kenite", "Kenites"], ["Kenite"]),
        entry("Gibeonites", ["Gibeonite", "Gibeonites"], ["Gibeonite"]),
        entry("Kadmonites", ["Kadmonites", "Kadmonite"], ["Kadmonite"]),
        entry("Kenizzites", ["Kenizzites", "Kenizzite", "Kenezite"], ["Kenizzite", "Kenezite"]),
        entry("Rephaims", ["Rephaim", "Rephaims"], ["Rephaim"]),
        entry("Emims", ["Emims", "Emim"], ["Emim"]),
        entry("Zamzummims", ["Zamzummims", "Zuzims"], ["Zuzims"]),
        entry("Horites", ["Horite", "Horites", "Horims"], ["Horite", "Horims"]),
        entry("Avims", ["Avim", "Avims", "Avites"], ["Avim", "Avites"]),
        entry("Caphtorims", ["Caphtor", "Caphtorim", "Caphtorims"], ["Caphtor", "Caphtorim"]),
        entry("Anakims", ["Anakim", "Anakims"], ["Anakim"]),
        entry("Geshurites", ["Geshur", "Geshurite", "Geshurites"], ["Geshur", "Geshurite"]),
        entry("Maachathites", ["Maachathite", "Maachathites", "Maacathite"], ["Maachathite", "Maacathite"]),
        entry("Zidonians", ["Zidonian", "Zidonians", "Sidonian", "Sidonians"], ["Zidonian", "Sidonian", "Sidonians"]),
        entry("Arkites", ["Arkite", "Arkites"], ["Arkite"]),
        entry("Sinites", ["Sinite", "Sinites"], ["Sinite"]),
        entry("Arvadites", ["Arvad", "Arvadite", "Arvadites"], ["Arvad", "Arvadite"]),
        entry("Zemarites", ["Zemarite", "Zemarites"], ["Zemarite"]),
        entry("Hamathites", ["Hamathite", "Hamathites"], ["Hamathite"]),
        # Distant / OT Nations & Lands
        entry("Ethiopia", ["Ethiopia", "Ethiopian", "Ethiopians", "Cush"], ["Ethiopian", "Ethiopians", "Cush"]),
        entry("Sheba", ["Sheba", "Sabean", "Sabeans"], ["Sabean", "Sabeans"]),
        entry("Libya", ["Libya", "Libyan", "Libyans", "Lubim", "Lubims", "Phut"], ["Libyan", "Libyans", "Lubim", "Lubims", "Phut"], "Also called Phut / Lubims in KJV."),
        entry("Arabia", ["Arabia", "Arabian", "Arabians", "Arab"], ["Arabian", "Arabians", "Arab"]),
        entry("Elam", ["Elam", "Elamite", "Elamites"], ["Elamite", "Elamites"]),
        entry("Phoenicia", ["Phenice", "Phenicia", "Phoenicia"], ["Phenice", "Phenicia"], "Called Phenice / Phenicia in KJV."),
        entry("Tarshish", ["Tarshish"]),
        entry("Kittim", ["Chittim", "Kittim"], ["Chittim"], "Spelled Chittim in KJV."),
        entry("Dedan", ["Dedan", "Dedanim"], ["Dedanim"]),
        entry("Kedar", ["Kedar"]),
        entry("Tema", ["Tema"]),
        entry("Ezion-geber", ["Ezion-geber", "Ezion-gaber"], ["Ezion-gaber"]),
        entry("Gog", ["Gog"]),
        entry("Magog", ["Magog"]),
        entry("Meshech", ["Meshech"]),
        entry("Tubal", ["Tubal"]),
        entry("Togarmah", ["Togarmah"]),
        entry("Gomer", ["Gomer"]),
        entry("Ludim", ["Lud", "Ludim", "Lydian", "Lydians"], ["Lud", "Lydian", "Lydians"]),
        entry("Pathrusim", ["Pathros", "Pathrusim"], ["Pathros"]),
        entry("Sebaim", ["Seba"], ["Seba"]),
        entry("Ishmaelites", ["Ishmaelite", "Ishmaelites", "Ishmeelite", "Ishmeelites"], ["Ishmaelite", "Ishmeelite", "Ishmeelites"]),
        entry("Hebrews", ["Hebrew", "Hebrews"], ["Hebrew"]),
        entry("Ninevites", ["Ninevite", "Ninevites"], ["Ninevite"]),
        entry("Gergesenese", ["Gergesenes", "Gadarenes", "Gerasenes"], ["Gergesenes", "Gadarenes", "Gerasenes"]),
        entry("Nazarenes", ["Nazarene", "Nazarenes"], ["Nazarene"]),
        entry("Ishmael", ["Ishmael"], note="Nation/lineage descended from Ishmael."),
        entry("Shinar", ["Shinar"], note="Ancient land of Babylonia."),
        entry("Mesopotamia", ["Mesopotamia"]),
        entry("Armenia", ["Armenia", "Ararat"], ["Ararat"], "Called Armenia / Ararat in KJV."),
        # NT Regions / Peoples
        entry("Macedonia", ["Macedonia", "Macedonian", "Macedonians"], ["Macedonian", "Macedonians"]),
        entry("Achaia", ["Achaia"]),
        entry("Galatia", ["Galatia", "Galatian", "Galatians"], ["Galatian", "Galatians"]),
        entry("Cappadocia", ["Cappadocia"]),
        entry("Pontus", ["Pontus"]),
        entry("Asia", ["Asia"]),
        entry("Phrygia", ["Phrygia"]),
        entry("Pamphylia", ["Pamphylia"]),
        entry("Cilicia", ["Cilicia"]),
        entry("Bithynia", ["Bithynia"]),
        entry("Mysia", ["Mysia"]),
        entry("Lycaonia", ["Lycaonia"]),
        entry("Pisidia", ["Pisidia"]),
        entry("Illyricum", ["Illyricum"]),
        entry("Dalmatia", ["Dalmatia"]),
        entry("Crete", ["Crete", "Cretes", "Cretians"], ["Cretes", "Cretians"]),
        entry("Cyprus", ["Cyprus", "Cyprians"], ["Cyprians"]),
        entry("Cyrene", ["Cyrene", "Cyrenian", "Cyrenians"], ["Cyrenian", "Cyrenians"]),
        entry("Parthia", ["Parthians"], ["Parthians"], "Named in Acts 2:9."),
        entry("Italy", ["Italy", "Italian"], ["Italian"]),
        entry("Spain", ["Spain"], note="Mentioned by Paul in Romans 15:24, 28."),
        entry("Scythians", ["Scythian"], ["Scythian"], "Named in Colossians 3:11."),
        entry("Syrophenicians", ["Syrophenician"], ["Syrophenician"], "Named in Mark 7:26."),
        entry("Maltese", ["Melita"], ["Melita"], "Island called Melita in KJV (Acts 28:1)."),
        entry("Barbarians", ["Barbarian", "Barbarians"], ["Barbarian"]),
        entry("Gentiles", ["Gentile", "Gentiles"], ["Gentile"]),
        entry("Cushites", ["Cushi"], ["Cushi"], "Descendant/person of Cush."),
        entry("Samaritans", ["Samaritan", "Samaritans"], ["Samaritan"]),
        entry("Judea", ["Judea", "Judaea"], ["Judaea"]),
        entry("Nabatea", ["Nebaioth", "Nebajoth"], ["Nebaioth", "Nebajoth"], "KJV uses Nebaioth / Nebajoth."),
        entry("Philistines", ["Philistine", "Philistines"], ["Philistine"]),
    ]


def build_animals():
    return [
        # Mammals (Domestic & Wild)
        entry("Sheep / Lamb", ["sheep", "lamb", "lambs", "ewe", "ewes", "ram", "rams", "flock", "flocks"], ["sheep", "lamb", "lambs", "ewe", "ram", "flocks"]),
        entry("Ox / Cattle", ["ox", "oxen", "bull", "bulls", "bullock", "bullocks", "calf", "calves", "cow", "kine", "heifer", "heifers", "cattle"], ["ox", "oxen", "bull", "bullock", "calf", "cow", "kine", "heifer", "cattle"]),
        entry("Goat / Kid", ["goat", "goats", "kid", "kids", "scapegoat"], ["goat", "goats", "kid", "scapegoat"]),
        entry("Horse", ["horse", "horses", "colt", "colts", "foal", "foals", "horseback"], ["horses", "colt", "foal"]),
        entry("Donkey (Ass)", ["ass", "asses"], ["ass", "asses", "donkey", "donkeys"], "Called 'ass' in the KJV!"),
        entry("Camel", ["camel", "camels", "dromedary", "dromedaries"], ["camels", "dromedary"]),
        entry("Lion", ["lion", "lions", "lioness", "lionesses", "whelp", "whelps"], ["lions", "lioness"]),
        entry("Dog", ["dog", "dogs"], ["dogs"]),
        entry("Pig / Swine", ["swine", "boar"], ["pig", "pigs", "swine", "boar", "hog", "sow"], "Called 'swine' or 'boar' in KJV (plus 'sow' once in 2 Pet 2:22)."),
        entry("Bear", ["bears"], ["bears"], "Animal mentions only (excludes the English verb 'to bear')."),
        entry("Wolf", ["wolf", "wolves"], ["wolves"]),
        entry("Fox", ["fox", "foxes"], ["foxes"]),
        entry("Leopard", ["leopard", "leopards"], ["leopards"]),
        entry("Deer / Hart", ["hart", "harts", "hind", "hinds", "roe", "roes", "roebuck", "roebucks", "fallow deer"], ["deer", "hart", "hind", "roe", "roebuck", "gazelle"], "Called 'hart', 'hind', or 'roe' in KJV."),
        entry("Badger", ["badger", "badgers"], ["badgers"], "Badgers' skins in the tabernacle."),
        entry("Coney (Hyrax)", ["coney", "conies"], ["coney", "conies", "hyrax", "rock badger"], "Small rock-dwelling mammal (Lev 11:5, Prov 30:26)."),
        entry("Hare", ["hare"], ["rabbit"], "Rabbit / hare (Lev 11:6, Deut 14:7)."),
        entry("Mouse", ["mouse", "mice"], ["mice"]),
        entry("Mole", ["mole", "moles"], ["moles"]),
        entry("Ape", ["ape", "apes"], ["apes", "monkey", "monkeys"], "Imported by Solomon (1 Kings 10:22)."),
        entry("Bat", ["bat", "bats"], ["bats"]),
        entry("Weasel", ["weasel"], []),
        entry("Ferret", ["ferret"], [], "Listed among unclean creeping things in Lev 11:30."),
        entry("Wild Goat / Chamois", ["chamois", "pygarg"], ["chamois", "pygarg", "ibex"], "Clean animals listed in Deut 14:5."),
        entry("Greyhound", ["greyhound"], ["hound"], "Proverbs 30:31."),
        entry("Behemoth", ["behemoth"], ["hippo", "hippopotamus"], "Job 40:15 (often linked to hippopotamus)."),
        entry("Unicorn", ["unicorn", "unicorns"], ["unicorns", "wild ox"], "KJV rendering of a wild ox (Num 23:22, Job 39:9)."),
        entry("Satyr", ["satyr", "satyrs"], ["satyrs"], "Wild goat / desert creature in Isaiah 13:21 & 34:14."),
        # Birds
        entry("Dove / Pigeon", ["dove", "doves", "pigeon", "pigeons", "turtledove", "turtledoves", "turtle"], ["dove", "pigeon", "turtledove"]),
        entry("Eagle", ["eagle", "eagles"], ["eagles"]),
        entry("Raven", ["raven", "ravens"], ["ravens"]),
        entry("Sparrow", ["sparrow", "sparrows"], ["sparrows"]),
        entry("Owl", ["owl", "owls", "screech owl"], ["owls", "screech owl"]),
        entry("Quail", ["quail", "quails"], ["quails"]),
        entry("Hawk", ["hawk", "night hawk"], ["night hawk"]),
        entry("Vulture", ["vulture"], []),
        entry("Kite", ["kite"], [], "Bird of prey (Lev 11:14, Deut 14:13)."),
        entry("Glede", ["glede"], [], "Bird of prey (Deut 14:13)."),
        entry("Ospray", ["ospray"], ["osprey"], "Lev 11:13, Deut 14:12."),
        entry("Ossifrage", ["ossifrage"], ["bearded vulture", "lammergeier"], "Bird of prey (Lev 11:13, Deut 14:12)."),
        entry("Stork", ["stork"], []),
        entry("Heron", ["heron"], []),
        entry("Pelican", ["pelican"], []),
        entry("Cormorant", ["cormorant"], []),
        entry("Crane", ["crane"], []),
        entry("Swallow", ["swallow"], note="Bird mentions only (excludes the English verb 'to swallow')."),
        entry("Swan", ["swan"], [], "Lev 11:18, Deut 14:16."),
        entry("Cuckow", ["cuckow"], ["cuckoo"], "Cuckoo (Lev 11:16, Deut 14:15)."),
        entry("Lapwing", ["lapwing"], ["hoopoe"], "Lev 11:19, Deut 14:18."),
        entry("Ostrich", ["ostrich", "ostriches"], ["ostriches"]),
        entry("Peacock", ["peacock", "peacocks"], ["peacocks"]),
        entry("Partridge", ["partridge"], [], "1 Sam 26:20, Jer 17:11."),
        entry("Bittern", ["bittern"], [], "Isaiah 14:23, 34:11, Zeph 2:14."),
        entry("Rooster / Cock", ["cock", "chickens"], ["cock", "rooster", "hen", "chicken", "chickens"], "Excludes 'Hen' the person (Zech 6:14)."),
        # Reptiles, Amphibians & Sea Creatures
        entry("Serpent / Snake", ["serpent", "serpents", "snake"], ["serpent", "snake", "snakes"]),
        entry("Adder", ["adder", "adders"], ["adders"]),
        entry("Asp", ["asp", "asps"], ["asps"]),
        entry("Viper", ["viper", "vipers"], ["vipers"]),
        entry("Cockatrice", ["cockatrice", "cockatrices"], ["cockatrices", "basilisk"], "Venomous serpent in KJV (Isaiah, Jeremiah)."),
        entry("Dragon", ["dragon", "dragons"], ["dragons", "jackal"], "Used for sea monsters, serpents, or jackals in KJV."),
        entry("Frog", ["frog", "frogs"], ["frogs"]),
        entry("Lizard", ["lizard"], [], "Leviticus 11:30."),
        entry("Chameleon", ["chameleon"], [], "Leviticus 11:30."),
        entry("Snail", ["snail"], [], "Leviticus 11:30, Psalm 58:8."),
        entry("Tortoise", ["tortoise"], ["turtle"], "Leviticus 11:29."),
        entry("Fish", ["fish", "fishes"], ["fishes"]),
        entry("Whale", ["whale", "whales"], ["whales"]),
        entry("Leviathan", ["leviathan"], ["crocodile"], "Job 41, Psalm 104:26, Isaiah 27:1."),
        # Insects & Small Creatures
        entry("Locust", ["locust", "locusts"], ["locusts"]),
        entry("Grasshopper", ["grasshopper", "grasshoppers"], ["grasshoppers"]),
        entry("Caterpillar", ["caterpiller", "caterpillers", "caterpillar"], ["caterpillar", "caterpillars"], "Spelled 'caterpiller' in KJV."),
        entry("Palmerworm", ["palmerworm"], ["palmer-worm"]),
        entry("Cankerworm", ["cankerworm"], ["canker-worm"]),
        entry("Beetle", ["beetle"], [], "Leviticus 11:22."),
        entry("Ant", ["ant", "ants"], ["ants"], "Proverbs 6:6, 30:25."),
        entry("Bee", ["bee", "bees"], ["bees"]),
        entry("Hornet", ["hornet", "hornets"], ["hornets"]),
        entry("Fly", ["flies"], ["flies", "fly"], "Insect mentions (excludes verb 'to fly')."),
        entry("Gnat", ["gnat", "gnats"], ["gnats"], "Matthew 23:24."),
        entry("Lice", ["lice"], ["louse"], "Third plague of Egypt."),
        entry("Flea", ["flea"], [], "1 Sam 24:14, 26:20."),
        entry("Moth", ["moth", "moths"], ["moths"]),
        entry("Worm", ["worm", "worms"], ["worms"]),
        entry("Scorpion", ["scorpion", "scorpions"], ["scorpions"]),
        entry("Spider", ["spider", "spiders"], ["spiders"]),
        entry("Horseleech", ["horseleech"], ["leech"], "Proverbs 30:15."),
        entry("Bald Locust", ["bald locust"], []),
        # Wait: ensure a couple fun KJV gems are included cleanly
        entry("Mule", ["mule", "mules"], ["mules"]),
        entry("Ivory / Elephant", ["ivory"], ["elephant", "elephants"], "KJV mentions ivory (not the word elephant directly)."),
    ]


def process_category(verses, index, items, thresholds, case_sensitive_names=None):
    case_sensitive_names = case_sensitive_names or set()
    results = []
    seen = set()
    for item in items:
        key = item["name"].lower()
        if key in seen:
            continue
        seen.add(key)

        cs = item["name"] in case_sensitive_names
        mentions, vcount, first_ref = count_terms(verses, index, item["search"], case_sensitive=cs)

        if mentions == 0:
            continue

        tier = assign_tier(mentions, thresholds)
        results.append({
            "name": item["name"],
            "aliases": sorted({a for a in (item["aliases"] + item["search"]) if a.lower() != item["name"].lower()}),
            "mentions": mentions,
            "verses": vcount,
            "firstRef": first_ref,
            "tier": tier["id"],
            "tierLabel": tier["label"],
            "points": tier["points"],
            "note": item["note"],
        })

    results.sort(key=lambda x: (-x["mentions"], x["name"]))
    return results


def dedupe_nations(nations):
    # Remove duplicate Philistines/Samaritans entries if covered by Philistia/Samaria
    skip = {"Philistines", "Samaritans"}
    return [n for n in nations if n["name"] not in skip]


def main():
    print("Loading KJV text...")
    verses = load_kjv()
    index = build_token_index(verses)
    print(f"Loaded {len(verses)} verses and {len(index['ci_counts'])} unique words.")

    # Thresholds: (Household 10, Well-Known 30, Uncommon 60, Rare 85; else Obscure 100)
    categories_spec = [
        {
            "id": "king",
            "title": "Name a King",
            "prompt": "Name a king mentioned in the KJV Bible",
            "subtitle": "Any king of Israel, Judah, or a foreign nation named in Scripture",
            "items": build_kings(),
            "thresholds": (100, 30, 10, 3),
            "case_sensitive": {"So"},
        },
        {
            "id": "town",
            "title": "Name a Town or City",
            "prompt": "Name a town or city mentioned in the KJV Bible",
            "subtitle": "Any city, town, or village named in the Old or New Testament",
            "items": build_cities(),
            "thresholds": (60, 15, 6, 3),
            "case_sensitive": {"Ai", "Ur"},
        },
        {
            "id": "nation",
            "title": "Name a Nation or People",
            "prompt": "Name a nation, land, or people group in the KJV Bible",
            "subtitle": "Countries, empires, kingdoms, or named peoples across Scripture",
            "items": dedupe_nations(build_nations()),
            "thresholds": (150, 40, 12, 4),
            "case_sensitive": set(),
        },
        {
            "id": "animal",
            "title": "Name an Animal",
            "prompt": "Name an animal mentioned in the KJV Bible",
            "subtitle": "Mammals, birds, reptiles, sea creatures, or insects (singular or plural counted together)",
            "items": build_animals(),
            "thresholds": (80, 25, 8, 3),
            "case_sensitive": set(),
        },
    ]

    # Manual verified disambiguation overrides for English homonyms
    manual_overrides = {
        "king": {
            "So": (1, 1, "2 Kings 17:4", "King of Egypt (2 Kings 17:4); manual count excludes English word 'so'."),
        },
        "town": {
            "Laban": (1, 1, "Deuteronomy 1:1", "Town in Deuteronomy 1:1; manual count excludes Laban, Jacob's uncle."),
        },
        "animal": {
            "Bear": (13, 13, "1 Samuel 17:34", "11 'bear' + 2 'bears' (excludes the verb 'to bear')."),
            "Swallow": (4, 4, "Psalms 84:3", "Bird mentions only (Ps 84:3, Prov 26:2, Isa 38:14, Jer 8:7)."),
            "Fly": (9, 9, "Exodus 8:21", "8 'flies' + 1 'fly' in Isa 7:18 (excludes verb 'to fly')."),
            "Pig / Swine": (22, 22, "Leviticus 11:7", "Swine + boar + 1 'sow' in 2 Peter 2:22 (excludes verb 'to sow')."),
            "Rooster / Cock": (14, 13, "Matthew 23:37", "11 'cock' + 2 'hen' (Matt 23:37, Luke 13:34) + 1 'chickens'."),
        },
    }

    output_questions = []
    for spec in categories_spec:
        answers = process_category(verses, index, spec["items"], spec["thresholds"], spec["case_sensitive"])
        overrides = manual_overrides.get(spec["id"], {})
        for a in answers:
            if a["name"] in overrides:
                m, vc, ref, note = overrides[a["name"]]
                a["mentions"], a["verses"], a["firstRef"], a["note"] = m, vc, ref, note
                t = assign_tier(m, spec["thresholds"])
                a["tier"], a["tierLabel"], a["points"] = t["id"], t["label"], t["points"]
        # Recompute Pig/Swine precisely as (swine + boar) + 1 sow if not overridden wrongly
        answers.sort(key=lambda x: (-x["mentions"], x["name"]))

        dist = {}
        for t in TIERS:
            dist[t["points"]] = sum(1 for a in answers if a["points"] == t["points"])
        print(f"\n[{spec['id']}] {len(answers)} answers | thresholds >= {spec['thresholds']} | tiers={dist}")
        print("  Top 5:", [(a["name"], a["mentions"], a["points"]) for a in answers[:5]])
        print("  Sample 85pt:", [(a["name"], a["mentions"]) for a in answers if a["points"] == 85][:6])
        print("  Sample 100pt:", [(a["name"], a["mentions"]) for a in answers if a["points"] == 100][:6])

        output_questions.append({
            "id": spec["id"],
            "title": spec["title"],
            "prompt": spec["prompt"],
            "subtitle": spec["subtitle"],
            "thresholds": {
                "10": spec["thresholds"][0],
                "30": spec["thresholds"][1],
                "60": spec["thresholds"][2],
                "85": spec["thresholds"][3],
                "100": 1,
            },
            "answers": answers,
        })

    payload = {
        "meta": {
            "title": "The Concordance",
            "edition": "King James Version (KJV)",
            "timerSeconds": 60,
            "sources": [
                "thiagobodruk/bible (en_kjv.json)",
                "viz.bible / theographic-bible-metadata (places.json)",
            ],
        },
        "tiers": TIERS,
        "questions": output_questions,
    }

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    with open(OUT_JS, "w", encoding="utf-8") as f:
        f.write("// Generated by build_dataset.py — do not edit manually unless tweaking scores/notes.\n")
        f.write("window.QUIZ_DATA = ")
        json.dump(payload, f, indent=2, ensure_ascii=False)
        f.write(";\n")

    print(f"\nWrote {OUT_JS} ({OUT_JS.stat().st_size:,} bytes) and {OUT_JSON} ({OUT_JSON.stat().st_size:,} bytes).")


if __name__ == "__main__":
    main()
