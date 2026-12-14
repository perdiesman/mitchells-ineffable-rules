from typing import List, Dict, Any
from mir.engine.rule_interface import BaseRule, Violation

class EofNewlineRule(BaseRule):
    rule_id = "IR-eof-newline"
    description = "Require exactly one final newline for SQL text at the document end, preserving psql command regions."
    category = "general"
    is_fixable = "yes"
    enabled_by_default = False
    exclude_recursive = True
    
    default_config = {}
    config_options = {}
    
    examples = [
        {
            "violating": "SELECT * FROM users;",
            "correct": "SELECT * FROM users;\n"
        },
        {
            "violating": "SELECT * FROM users;\n\n\n",
            "correct": "SELECT * FROM users;\n"
        }
    ]
    additional_validations = []

    def _find_violations(self, content: str) -> List[dict]:
        violations = []
        if not content:
            return violations
            
        stripped = content.rstrip()
        expected = stripped + "\n"
        
        if content != expected:
            lines = content.splitlines()
            line_no = len(lines) if lines else 1
            violations.append({
                "line": line_no,
                "replacement": expected
            })
        return violations

    def check(self, content: str, file_path: str, rule_config: Dict[str, Any]) -> List[Violation]:
        if not rule_config.get("_final_segment", True):
            return []
        violations = []
        lines = content.splitlines()
        offending = self._find_violations(content)
        
        for item in offending:
            violations.append(
                Violation(
                    rule_id=self.rule_id,
                    line_number=item["line"],
                    message="File should end with exactly one newline character.",
                    offending_lines=[lines[item["line"] - 1] if item["line"] - 1 < len(lines) else ""],
                    is_fixable=True
                )
            )
        return violations

    def fix(self, content: str, file_path: str, rule_config: Dict[str, Any]) -> str:
        if not rule_config.get("_final_segment", True):
            return content
        offending = self._find_violations(content)
        if not offending:
            return content
            
        return offending[0]["replacement"]
