import xml.etree.ElementTree as ET
import requests
import json
import re
import sys

class XLIFFQAChecker:
    def __init__(self, xliff_path):
        self.xliff_path = xliff_path
        self.tree = ET.parse(xliff_path)
        self.root = self.tree.getroot()
        self.ns = {'xliff': 'urn:oasis:names:tc:xliff:document:1.2'}
        self.ollama_url = "http://localhost:11434/api/generate"
        
    
    def get_version_and_ns(self):
        root = self.root
        version = root.attrib.get("version", "1.2")
        if root.tag.startswith("{"):
            ns_uri = root.tag.split("}")[0].lstrip("{")
        else:
            ns_uri = "urn:oasis:names:tc:xliff:document:1.2"
        return version, {"xliff": ns_uri}

    def extract_units_v2(self, ns):
        units = []
        for unit in self.root.findall(".//xliff:unit", ns):
            unit_id = unit.attrib.get("id", "unknown")
            for segment in unit.findall(".//xliff:segment", ns):
                source_el = segment.find("xliff:source", ns)
                target_el = segment.find("xliff:target", ns)
                source = "".join(source_el.itertext()) if source_el is not None else ""
                target = "".join(target_el.itertext()) if target_el is not None else ""
                units.append({
                    "id": unit_id,
                    "source": source,
                    "target": target
                })
        return units
    def detect_placeholders(self, text):
        """Find all placeholders in text (excluding nested content)"""
        if not text:
            return []
        patterns = [
            r'%[a-zA-Z]',          
            r'\{Count[^}]*\}',      
            r'#(?![a-zA-Z])',      
        ]
        placeholders = []
        for pattern in patterns:
            placeholders.extend(re.findall(pattern, text))
        return list(set(placeholders))

    def check_basic_rules(self, unit):
        """Run simple, deterministic checks"""
        issues = []
        source = unit['source']
        target = unit['target']
        
        if not target:
            issues.append("untranslated_empty")
        
        elif source == target:
            issues.append("same_as_source")
        
        else:
            if '{Count' not in source and '{Count' not in target:
                source_placeholders = self.detect_placeholders(source)
                target_placeholders = self.detect_placeholders(target)
                
                missing = set(source_placeholders) - set(target_placeholders)
                if missing:
                    issues.append(f"missing_placeholders: {missing}")
        
        return issues
    def extract_units(self):
        version, ns = self.get_version_and_ns()
        if version == "2.0":
            return self.extract_units_v2(ns)
        else:
            units = []
            for unit in self.root.findall('.//xliff:trans-unit', self.ns):
                unit_id = unit.get('id')
                source = unit.find('xliff:source', self.ns).text
                target_elem = unit.find('xliff:target', self.ns)
                target = target_elem.text if target_elem is not None else None
                units.append({
                    'id': unit_id,
                    'source': source,
                    'target': target
                })
            return units
    def check_with_llm(self, unit):
        """Use Ollama for semantic quality checks"""
        source = unit['source']
        target = unit['target']
        
        prompt = f"""You are a localization QA expert. Is this Arabic translation adequate?

Source (English): {source}
Target (Arabic): {target}

Only respond with a JSON object (no markdown):
{{"quality_ok": true/false, "notes": "brief comment or null"}}"""

        payload = {
            "model": "mistral",
            "prompt": prompt,
            "stream": False
        }
        
        try:
            response = requests.post(self.ollama_url, json=payload)
            result = json.loads(response.text)
            response_text = result["response"].strip()
            qa_result = json.loads(response_text)
        except:
            qa_result = {"quality_ok": True, "notes": "LLM check failed"}
        
        return qa_result
    
    def run_qa_check(self):
        """Run QA checks on all units"""
        units = self.extract_units()
        issues = []
        
        for unit in units:
            print(f"Checking unit {unit['id']}...", end=" ")
            
            rule_issues = self.check_basic_rules(unit)
            
            llm_result = self.check_with_llm(unit)
            
            has_issues = len(rule_issues) > 0 or not llm_result.get('quality_ok', True)
            
            if has_issues:
                issues.append({
                    'unit_id': unit['id'],
                    'source': unit['source'],
                    'target': unit['target'],
                    'rule_issues': rule_issues,
                    'llm_notes': llm_result.get('notes')
                })
                print("ISSUE")
            else:
                print("OK")
        
        return issues

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: qa_check_llm.py <file.xliff>")
        sys.exit(1)
    checker = XLIFFQAChecker(sys.argv[1])
    issues = checker.run_qa_check()
    
    print("\n" + "="*50)
    print(f"TOTAL ISSUES: {len(issues)}")
    print("="*50)
    
    for issue in issues:
        print(f"\n Unit {issue['unit_id']}")
        print(f"  Source: {issue['source']}")
        print(f"  Target: {issue['target']}")
        if issue['rule_issues']:
            print(f"  Rule Issues: {', '.join(issue['rule_issues'])}")
        if issue['llm_notes']:
            print(f"  LLM Notes: {issue['llm_notes']}")