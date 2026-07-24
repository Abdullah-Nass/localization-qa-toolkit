import polib
from lxml import etree
import sys
import os
import re

def get_ns_and_version(tree):
    root = tree.getroot()
    version = root.attrib.get("version", "1.2")
    if root.tag.startswith("{"):
        ns_uri = root.tag.split("}")[0].lstrip("{")
    else:
        ns_uri = "urn:oasis:names:tc:xliff:document:1.2"
    return version, {f"xliff": ns_uri}
SAME_IN_AR = ["OK", "PDF", "SMS", "PIN", "ID"]
def check_identical(source, target, label=""):
    if source == target and source not in SAME_IN_AR:
        return f"     {label}\n           Source: {source}\n          Target: {target}"
    return None
        
def extract_placeholders(text):
    if not text:
        return []
    pattern = r"\{[\w\d_]+\}|%\([\w]+\)[sdif]|%[sdif]"
    return sorted(re.findall(pattern, text))
 
 
def check_placeholders(source, target, label=""):
    source_ph = extract_placeholders(source)
    target_ph = extract_placeholders(target)
    if source_ph != target_ph:
        missing = set(source_ph) - set(target_ph)
        extra   = set(target_ph) - set(source_ph)
        issues = []
        if missing:
            issues.append(f"missing: {', '.join(missing)}")
        if extra:
            issues.append(f"extra: {', '.join(extra)}")
        return f"    {label}\n      Source : \"{source}\"\n      Target : \"{target}\"\n      → {' | '.join(issues)}"
    return None

def check_po(filepath):
    po = polib.pofile(filepath)

    total = len(po)                          
    untranslated = po.untranslated_entries() 
    translated = po.translated_entries()
    fuzzy = po.fuzzy_entries()               

    print(f"\n{'='*45}")
    print(f"  PO FILE: {os.path.basename(filepath)}")
    print(f"{'='*45}")
    print(f"  Total strings     : {total}")
    print(f"  Translated        : {len(translated)}")
    print(f"  Untranslated      : {len(untranslated)}")
    print(f"  Fuzzy (review)    : {len(fuzzy)}")

    if untranslated:
        print(f"\n  ⚠ Untranslated strings:")
        for entry in untranslated:
            print(f"    - \"{entry.msgid}\"")
    ph_issues = []
    for entry in translated:
        result = check_placeholders(entry.msgid, entry.msgstr, label=entry.msgid)
        if result:
            ph_issues.append(result)
 
    if ph_issues:
        print(f"\n  Placeholder mismatches ({len(ph_issues)}):")
        for issue in ph_issues:
            print(issue)
    else:
        print(f"\n  No placeholder mismatches")
    idc_issues = []
    for entry in translated:
        result = check_identical(entry.msgid, entry.msgstr, entry.msgid)
        if result:
            idc_issues.append(result)
    if idc_issues:
        print(f"\n  Identical matches: ({len(idc_issues)}):")
        for issue in idc_issues:
            print(issue)
    else:
        print("\n   No Identical matches")

def extract_units_v2(root, ns):
    units = []
    for unit in root.findall(".//xliff:unit", ns):
        unit_id = unit.attrib.get("id", "unknown")
        for segment in unit.findall(".//xliff:segment", ns):
            source_el = segment.find("xliff:source", ns)
            target_el = segment.find("xliff:target", ns)
            source = "".join(source_el.itertext()) if source_el is not None else ""
            target = "".join(target_el.itertext()) if target_el is not None else ""
            state = segment.attrib.get("state", "initial")
            units.append({
                "id": unit_id,
                "source": source,
                "target": target,
                "state": state
            })
    return units

def check_xliff(filepath):
    tree = etree.parse(filepath)
    root = tree.getroot()

    version, ns = get_ns_and_version(tree)

    if version == "2.0":
        raw_units = extract_units_v2(root, ns)
        total = len(raw_units)
        untranslated = [u["source"] for u in raw_units if not u["target"].strip()]
        check_list = [(u["source"], u["target"]) for u in raw_units if u["target"].strip()]
    else:
        units = root.findall(".//xliff:trans-unit", ns)
        total = len(units)
        untranslated = []
        check_list = []
        for unit in units:
            source_el = unit.find("xliff:source", ns)
            target_el = unit.find("xliff:target", ns)
            source = (source_el.text or "") if source_el is not None else ""
            target = (target_el.text or "") if target_el is not None else ""
            if not target.strip():
                untranslated.append(source)
            else:
                check_list.append((source, target))

    translated_count = total - len(untranslated)

    print(f"\n{'='*45}")
    print(f"  XLIFF FILE: {os.path.basename(filepath)}")
    print(f"{'='*45}")
    print(f"  Total strings     : {total}")
    print(f"  Translated        : {translated_count}")
    print(f"  Untranslated      : {len(untranslated)}")
    print(f"  Completion        : {round(translated_count/total*100, 1)}%")

    if untranslated:
        print(f"\n  Untranslated strings:")
        for s in untranslated:
            print(f"    - \"{s}\"")

    ph_issues = []
    idc_issues = []
    for source, target in check_list:
        ph = check_placeholders(source, target, label=source)
        if ph:
            ph_issues.append(ph)
        idc = check_identical(source, target, label=source)
        if idc:
            idc_issues.append(idc)

    if ph_issues:
        print(f"\n  Placeholder mismatches ({len(ph_issues)}):")
        for issue in ph_issues:
            print(issue)
    else:
        print(f"\n  No placeholder mismatches")

    if idc_issues:
        print(f"\n  Identical matches ({len(idc_issues)}):")
        for issue in idc_issues:
            print(issue)
    else:
        print(f"\n  No Identical matches")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: qa_check.py <file.po|file.xliff>")
        sys.exit(1)

    path = sys.argv[1]
    if not os.path.exists(path):
        print(f"File not found: {path}")
        sys.exit(1)

    if path.endswith(".po"):
        check_po(path)
    elif path.endswith(".xliff") or path.endswith(".xlf"):
        check_xliff(path)
    else:
        print("Unsupported file type. Use .po or .xliff")
        sys.exit(1)
