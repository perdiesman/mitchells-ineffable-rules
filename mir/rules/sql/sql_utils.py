import re
from typing import List, Dict, Optional
from functools import lru_cache


def source_text_length(text: str, rule_config: dict | None = None) -> int:
    """Measure text as it will appear in its source container.

    Embedded MyBatis SQL is decoded before SQL rules run, so XML entities
    occupy more source columns than their SQL characters.
    """
    if rule_config and "original_xml" in rule_config:
        text = (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
    return len(text)

SQL_KEYWORDS = {
    "SELECT",
    "FROM",
    "WHERE",
    "GROUP",
    "ORDER",
    "BY",
    "HAVING",
    "LIMIT",
    "OFFSET",
    "JOIN",
    "LEFT",
    "RIGHT",
    "INNER",
    "OUTER",
    "FULL",
    "CROSS",
    "NATURAL",
    "ON",
    "USING",
    "UNION",
    "INTERSECT",
    "EXCEPT",
    "AND",
    "OR",
    "NOT",
    "IN",
    "EXISTS",
    "IS",
    "NULL",
    "BETWEEN",
    "SYMMETRIC",
    "AS",
    "CAST",
    "CREATE",
    "VIEW",
    "MATERIALIZED",
    "TABLE",
    "INSERT",
    "INTO",
    "VALUES",
    "UPDATE",
    "SET",
    "DELETE",
    "WITH",
    "CASE",
    "WHEN",
    "THEN",
    "ELSE",
    "END",
    "COALESCE",
    "RECURSIVE",
    "ASC",
    "DESC",
    "DISTINCT",
    "FILTER",
    "CONFLICT",
    "PRIMARY",
    "FOREIGN",
    "KEY",
    "UNIQUE",
    "CHECK",
    "DEFAULT",
    "REFERENCES",
    "CONSTRAINT",
    "DO",
    "NOTHING",
    "RETURNING",
    "LATERAL",
    "OVERLAPS",
    "ENUM",
    "OPTIONS",
    "INCLUDE",
    "WINDOW",
    "OVER",
    "PARTITION",
    "RANGE",
    "ROWS",
    "CURRENT",
    "ROW",
    "FETCH",
    "NEXT",
    "ONLY",
    "COPY",
    # TO must not be mistaken for a function name in constructs such as
    # IMPORT FOREIGN SCHEMA ... LIMIT TO (...).
    "TO",
}

OPERATORS = {
    # Keep PostgreSQL's multi-character operators atomic. Splitting these into
    # overlapping one-character tokens lets spacing edits overwrite operator
    # characters (especially after XML entities have been decoded).
    "->>", "#>>", "!~*", "?|", "?&", "#>", "#-", "->", "@>", "<@",
    "=>", ":=", "<=", ">=", "!=", "<>", "||", "&&", "!~", "~*", "@?",
    "@@", "<<", ">>", "=", "<", ">", "+", "-", "*", "/", "%", "~",
    "?", "&", "|", "#", "^"
}


def _classify_predicate_operator_indices(
    tokens: List[dict],
    depths: List[int],
    target_depth: int,
    start: int = 0,
    end: Optional[int] = None,
) -> tuple[List[int], List[int]]:
    """Return boolean operators and BETWEEN delimiter AND tokens.

    CASE expressions are opaque at this level because boolean operators inside
    their WHEN clauses do not separate the surrounding predicate.
    """
    end = len(tokens) if end is None else end
    boolean_operators = []
    between_delimiters = []
    case_depth = 0
    between_pending = False
    for index in range(start, end):
        token = tokens[index]
        if token["type"] not in {"KEYWORD", "IDENTIFIER"}:
            continue
        value = token["value"].upper()
        if value == "CASE":
            case_depth += 1
            continue
        if value == "END" and case_depth:
            case_depth -= 1
            continue
        if case_depth or depths[index] != target_depth:
            continue
        if value == "BETWEEN":
            between_pending = True
        elif value == "AND" and between_pending:
            between_pending = False
            between_delimiters.append(index)
        elif value in {"AND", "OR"}:
            boolean_operators.append(index)
    return boolean_operators, between_delimiters


def find_boolean_operator_indices(
    tokens: List[dict],
    depths: List[int],
    target_depth: int,
    start: int = 0,
    end: Optional[int] = None,
) -> List[int]:
    """Return boolean AND/OR tokens, excluding BETWEEN's delimiter AND."""
    return _classify_predicate_operator_indices(
        tokens, depths, target_depth, start, end
    )[0]


def find_between_delimiter_indices(
    tokens: List[dict],
    depths: List[int],
    target_depth: int,
    start: int = 0,
    end: Optional[int] = None,
) -> List[int]:
    """Return AND tokens that delimit BETWEEN's lower and upper bounds."""
    return _classify_predicate_operator_indices(
        tokens, depths, target_depth, start, end
    )[1]


def protected_sql_signature(content: str) -> tuple[tuple[str, str], ...]:
    """Return syntax that conservative fixes must preserve byte-for-byte."""
    protected = []
    tokens = tokenize_sql(content)
    cast_target_offsets = {
        (token["start"], token["end"])
        for group in find_cast_target_token_groups(tokens, content)
        for token in group
    }
    for token in tokens:
        token_type = token["type"]
        value = token["value"]
        if token_type == "STRING" and value.startswith("$"):
            delimiter_end = value.find("$", 1)
            delimiter = value[:delimiter_end + 1] if delimiter_end != -1 else value
            protected.append(("DOLLAR_DELIMITER", delimiter))
        elif token_type in {"PARAM", "STRING", "OPERATOR", "CAST", "PSQL"}:
            protected.append((token_type, value))
        elif token_type == "IDENTIFIER" and value.startswith('"'):
            protected.append(("QUOTED_IDENTIFIER", value))
        elif (
            token_type in {"KEYWORD", "IDENTIFIER"}
            and (token["start"], token["end"]) not in cast_target_offsets
        ):
            # Case-only rules may change either token class without changing
            # SQL meaning.  Preserve the normalized word itself so a
            # source-mapping error cannot silently turn ``AND`` into a new
            # identifier such as ``ANDnd``.
            protected.append(("WORD", value.lower()))
    for group in find_cast_target_token_groups(tokens, content):
        normalized_target = "".join(
            token["value"].lower()
            if token["type"] in {"IDENTIFIER", "KEYWORD"}
            else token["value"]
            for token in group
        )
        # PostgreSQL aliases expanded by IR-datatype-format are the same cast
        # targets semantically. The commit guard must distinguish type changes
        # without rejecting those documented canonical spellings.
        cast_suffix = ""
        while normalized_target.endswith("[]"):
            cast_suffix += "[]"
            normalized_target = normalized_target[:-2]
        normalized_target = {
            "bool": "boolean",
            "float4": "real",
            "float8": "doubleprecision",
            "int": "integer",
            "int2": "smallint",
            "int4": "integer",
            "int8": "bigint",
            "timetz": "timewithtimezone",
            "timestamptz": "timestampwithtimezone",
            "varchar": "charactervarying",
        }.get(normalized_target, normalized_target) + cast_suffix
        protected.append(
            ("CAST_TARGET", normalized_target)
        )
    return tuple(protected)

def _psql_copy_from_stdin(command: str) -> bool:
    if not re.match(r"\\copy\s", command):
        return False
    tokens = [
        token
        for token in tokenize_sql(command[5:])
        if token["type"] not in {"WHITESPACE", "COMMENT"}
    ]
    depths = get_token_depths(tokens)
    for index, token in enumerate(tokens[:-1]):
        if (
            depths[index] == 0
            and token["type"] == "KEYWORD"
            and token["value"].upper() in {"FROM", "TO"}
        ):
            return (
                token["value"].upper() == "FROM"
                and re.match(
                    r"stdin(?=\s|;|$)",
                    command[5 + tokens[index + 1]["start"] :],
                    re.IGNORECASE,
                )
                is not None
            )
    return False


@lru_cache(maxsize=32)
def _tokenize_sql_impl(content: str) -> List[dict]:
    n = len(content)
    i = 0
    tokens = []
    line_number = 1
    
    while i < n:
        c = content[i]
        
        # Whitespace
        if c.isspace():
            start = i
            while i < n and content[i].isspace():
                if content[i] == '\n':
                    line_number += 1
                i += 1
            tokens.append(
                {
                    "type": "WHITESPACE",
                    "value": content[start:i],
                    "start": start,
                    "end": i,
                    "line": line_number,
                }
            )
            continue

        # psql commands are case-sensitive client syntax, not SQL. Consume
        # their arguments before SQL quote/comment parsing can interpret them.
        if c == "\\":
            start = i
            end = content.find("\n", i)
            i = n if end == -1 else end
            command = content[start:i]
            if _psql_copy_from_stdin(command):
                # Inline COPY data is opaque until psql's terminator.
                terminator = re.search(r"(?m)^\\\.\r?$", content[i:])
                i = n if terminator is None else i + terminator.end()
            tokens.append(
                {
                    "type": "PSQL",
                    "value": content[start:i],
                    "start": start,
                    "end": i,
                    "line": line_number,
                }
            )
            line_number += content.count("\n", start, i)
            continue

        # Single-line comment
        if c == '-' and i + 1 < n and content[i + 1] == '-':
            start = i
            i += 2
            while i < n and content[i] != '\n':
                i += 1
            tokens.append({
                "type": "COMMENT",
                "value": content[start:i],
                "start": start,
                "end": i,
                "line": line_number
            })
            continue
            
        # Multi-line comment
        if c == '/' and i + 1 < n and content[i + 1] == '*':
            start = i
            i += 2
            while i < n:
                if content[i] == '\n':
                    line_number += 1
                if content[i] == '*' and i + 1 < n and content[i + 1] == '/':
                    i += 2
                    break
                i += 1
            tokens.append({
                "type": "COMMENT",
                "value": content[start:i],
                "start": start,
                "end": i,
                "line": line_number
            })
            continue
            
        # Single-quoted string
        if c == "'":
            start = i
            i += 1
            while i < n:
                if content[i] == '\n':
                    line_number += 1
                if content[i] == "'":
                    if i + 1 < n and content[i + 1] == "'":
                        i += 2
                        continue
                    i += 1
                    break
                i += 1
            tokens.append({
                "type": "STRING",
                "value": content[start:i],
                "start": start,
                "end": i,
                "line": line_number
            })
            continue
            
        # Double-quoted identifier
        if c == '"':
            start = i
            i += 1
            while i < n:
                if content[i] == '\n':
                    line_number += 1
                if content[i] == '"':
                    if i + 1 < n and content[i + 1] == '"':
                        i += 2
                        continue
                    i += 1
                    break
                i += 1
            tokens.append({
                "type": "IDENTIFIER",
                "value": content[start:i],
                "start": start,
                "end": i,
                "line": line_number
            })
            continue

        # Template parameters are opaque SQL values. Recognize them before
        # dollar-quoted strings and punctuation so embedded SQL rules do not
        # interpret names inside a MyBatis placeholder as identifiers.
        if c in ("#", "$") and i + 1 < n and content[i + 1] == "{":
            start = i
            i += 2
            while i < n and content[i] != "}":
                if content[i] == "\n":
                    line_number += 1
                i += 1
            if i < n:
                i += 1
            tokens.append({
                "type": "PARAM",
                "value": content[start:i],
                "start": start,
                "end": i,
                "line": line_number
            })
            continue
            
        # Dollar-quoted string
        if c == '$':
            match = re.match(r'^\$[a-zA-Z0-9_]*\$', content[i:])
            if match:
                tag = match.group(0)
                start = i
                i += len(tag)
                while i < n:
                    if content[i] == '\n':
                        line_number += 1
                    if content[i] == '$' and content[i:i + len(tag)] == tag:
                        i += len(tag)
                        break
                    i += 1
                tokens.append({
                    "type": "STRING",
                    "value": content[start:i],
                    "start": start,
                    "end": i,
                    "line": line_number
                })
                continue
                
        # Cast operator ::
        if c == ':' and i + 1 < n and content[i + 1] == ':':
            tokens.append({
                "type": "CAST",
                "value": "::",
                "start": i,
                "end": i + 2,
                "line": line_number
            })
            i += 2
            continue

        # Trellis and conventional named binds. Dotted paths are one opaque
        # parameter, while PostgreSQL's :: cast remains a distinct token.
        if c == ':' and i + 1 < n and (content[i + 1].isalpha() or content[i + 1] == '_'):
            start = i
            i += 2
            while i < n and (content[i].isalnum() or content[i] == '_'):
                i += 1
            while i + 1 < n and content[i] == '.' and (content[i + 1].isalpha() or content[i + 1] == '_'):
                i += 2
                while i < n and (content[i].isalnum() or content[i] == '_'):
                    i += 1
            tokens.append({
                "type": "PARAM",
                "value": content[start:i],
                "start": start,
                "end": i,
                "line": line_number
            })
            continue
            
        # Paren
        if c in ('(', ')'):
            tokens.append({
                "type": "PAREN",
                "value": c,
                "start": i,
                "end": i + 1,
                "line": line_number
            })
            i += 1
            continue
            
        # Comma
        if c == ',':
            tokens.append({
                "type": "COMMA",
                "value": ",",
                "start": i,
                "end": i + 1,
                "line": line_number
            })
            i += 1
            continue
            
        # Semicolon
        if c == ';':
            tokens.append({
                "type": "SEMI",
                "value": ";",
                "start": i,
                "end": i + 1,
                "line": line_number
            })
            i += 1
            continue
            
        # Dot
        if c == '.':
            tokens.append({
                "type": "DOT",
                "value": ".",
                "start": i,
                "end": i + 1,
                "line": line_number
            })
            i += 1
            continue
            
        # Check operators
        matched_op = None
        for op in sorted(OPERATORS, key=len, reverse=True):
            if content[i:i + len(op)] == op:
                matched_op = op
                break
        if matched_op:
            tokens.append({
                "type": "OPERATOR",
                "value": matched_op,
                "start": i,
                "end": i + len(matched_op),
                "line": line_number
            })
            i += len(matched_op)
            continue
            
        # Numbers
        if c.isdigit():
            start = i
            while i < n and (content[i].isdigit() or content[i] == '.' or content[i].lower() in ('e', 'x', 'a', 'b', 'c', 'd', 'e', 'f', 'p')):
                i += 1
            tokens.append({
                "type": "NUMBER",
                "value": content[start:i],
                "start": start,
                "end": i,
                "line": line_number
            })
            continue
            
        # Bare words (Keywords and identifiers)
        if c.isalpha() or c == '_':
            start = i
            while i < n and (content[i].isalnum() or content[i] == '_'):
                i += 1
            value = content[start:i]
            upper_val = value.upper()
            if upper_val in SQL_KEYWORDS:
                tokens.append({
                    "type": "KEYWORD",
                    "value": value,
                    "start": start,
                    "end": i,
                    "line": line_number
                })
            else:
                tokens.append({
                    "type": "IDENTIFIER",
                    "value": value,
                    "start": start,
                    "end": i,
                    "line": line_number
                })
            continue
            
        # Fallback single char
        tokens.append(
            {"type": "OTHER", "value": c, "start": i, "end": i + 1, "line": line_number}
        )
        i += 1

    return tokens


def sql_rule_segments(content: str) -> list[tuple[int, int]]:
    """Return SQL spans outside opaque psql commands and pending queries.

    Keep pending queries and their continuations opaque until execution or
    reset, including across commands such as ``\\echo`` that retain the buffer.
    Quotes, comments and dollar-quoted bodies are already opaque to the lexer.
    """
    if "\\" not in content:
        return [(0, len(content))]
    segments = []
    boundary = 0
    start = 0
    pending = False
    opaque = False
    for token in tokenize_sql(content):
        if token["type"] == "SEMI":
            if opaque:
                start = token["end"]
            boundary = token["end"]
            pending = opaque = False
        elif token["type"] == "PSQL":
            if not opaque and start < boundary:
                segments.append((start, boundary))
            command = re.match(r"\\([A-Za-z]+)", token["value"])
            if command and command.group(1) in {
                "g",
                "gexec",
                "gset",
                "gx",
                "crosstabview",
                "watch",
                "r",
                "reset",
            }:
                pending = opaque = False
            else:
                opaque = pending
            end = token["end"]
            if content[end : end + 1] == "\n":
                end += 1
            start = boundary = end
        elif token["type"] not in {"WHITESPACE", "COMMENT"}:
            pending = True
    if not opaque and start < len(content):
        segments.append((start, len(content)))
    return segments


def find_matching_paren(tokens: List[dict], open_idx: int) -> Optional[int]:
    if tokens[open_idx]["type"] != "PAREN" or tokens[open_idx]["value"] != "(":
        return None
    depth = 0
    for idx in range(open_idx, len(tokens)):
        tok = tokens[idx]
        if tok["type"] == "PAREN":
            if tok["value"] == "(":
                depth += 1
            elif tok["value"] == ")":
                depth -= 1
                if depth == 0:
                    return idx
    return None

def get_token_depths(tokens: List[dict]) -> List[int]:
    depths = []
    current_depth = 0
    for tok in tokens:
        if tok["type"] == "PAREN" and tok["value"] == ")":
            current_depth -= 1
        depths.append(current_depth)
        if tok["type"] == "PAREN" and tok["value"] == "(":
            current_depth += 1
    return depths

def find_clause_end(tokens: List[dict], depths: List[int], start_idx: int, clause_keywords: List[str]) -> int:
    n = len(tokens)
    outer_depth = depths[start_idx]
    paren_depth = 0
    
    for idx in range(start_idx + 1, n):
        t = tokens[idx]
        d = depths[idx]
        if t["type"] == "PAREN":
            if t["value"] == "(":
                paren_depth += 1
            elif t["value"] == ")":
                paren_depth -= 1
                if paren_depth < 0:
                    return idx
        elif paren_depth == 0 and d == outer_depth:
            if t["type"] == "KEYWORD" and t["value"].upper() in clause_keywords:
                return idx
            if t["type"] == "SEMI":
                return idx
    return n


def find_datatype_token_groups(tokens: List[dict], content: str) -> List[List[dict]]:
    # Returns a list of list of tokens representing types: e.g. [[t1, t2], [t3]]
    active_tokens = [t for t in tokens if t["type"] not in ("WHITESPACE", "COMMENT")]
    token_to_active_idx = {id(t): idx for idx, t in enumerate(active_tokens)}
    
    type_groups = []
    n_active = len(active_tokens)
    
    # Helper to parse type starting at active index
    def try_parse_type_at(start_idx):
        if start_idx >= n_active:
            return None
            
        # Match multi-word types first
        multi_words = [
            ("timestamp", "with", "time", "zone"),
            ("timestamp", "without", "time", "zone"),
            ("time", "with", "time", "zone"),
            ("time", "without", "time", "zone"),
            ("double", "precision"),
            ("character", "varying"),
        ]
        for words in multi_words:
            k = len(words)
            if start_idx + k <= n_active:
                match = True
                for offset, w in enumerate(words):
                    if active_tokens[start_idx + offset]["value"].lower() != w:
                        match = False
                        break
                if match:
                    group = active_tokens[start_idx : start_idx + k]
                    next_idx = start_idx + k
                    if next_idx < n_active and active_tokens[next_idx]["type"] == "PAREN" and active_tokens[next_idx]["value"] == "(":
                        # Consume parenthesis
                        p_level = 0
                        for p_idx in range(next_idx, n_active):
                            t_p = active_tokens[p_idx]
                            if t_p["type"] == "PAREN" and t_p["value"] == "(":
                                p_level += 1
                            elif t_p["type"] == "PAREN" and t_p["value"] == ")":
                                p_level -= 1
                                if p_level == 0:
                                    group.extend(active_tokens[next_idx : p_idx + 1])
                                    break
                    return group
                    
        # Match single-word types
        single_types = {
            "timestamp", "timestamptz", "time", "timetz", "varchar", "integer", "int",
            "int2", "int4", "int8", "float4", "float8",
            "bigint", "smallint", "text", "boolean", "bool", "numeric", "decimal",
            "json", "jsonb", "uuid", "date", "geometry", "real", "char", "character"
        }
        first_val = active_tokens[start_idx]["value"].lower()
        if first_val in single_types:
            group = [active_tokens[start_idx]]
            next_idx = start_idx + 1
            if next_idx < n_active and active_tokens[next_idx]["type"] == "PAREN" and active_tokens[next_idx]["value"] == "(":
                # Consume parenthesis
                p_level = 0
                for p_idx in range(next_idx, n_active):
                    t_p = active_tokens[p_idx]
                    if t_p["type"] == "PAREN" and t_p["value"] == "(":
                        p_level += 1
                    elif t_p["type"] == "PAREN" and t_p["value"] == ")":
                        p_level -= 1
                        if p_level == 0:
                            group.extend(active_tokens[next_idx : p_idx + 1])
                            break
            return group
        return None

    # Context 1: Cast ::
    for idx, t in enumerate(active_tokens):
        if t["type"] == "CAST" and t["value"] == "::":
            group = try_parse_type_at(idx + 1)
            if group:
                type_groups.append(group)
                
    # Context 2: CAST(expr AS type)
    for idx, t in enumerate(active_tokens):
        if t["type"] == "KEYWORD" and t["value"].upper() == "CAST":
            # Find AS keyword
            # CAST is followed by '('
            if idx + 1 < n_active and active_tokens[idx + 1]["value"] == "(":
                # Scan until matching ')'
                p_level = 0
                for sub_idx in range(idx + 1, n_active):
                    sub_tok = active_tokens[sub_idx]
                    if sub_tok["type"] == "PAREN" and sub_tok["value"] == "(":
                        p_level += 1
                    elif sub_tok["type"] == "PAREN" and sub_tok["value"] == ")":
                        p_level -= 1
                        if p_level == 0:
                            break
                    elif p_level == 1 and sub_tok["type"] == "KEYWORD" and sub_tok["value"].upper() == "AS":
                        group = try_parse_type_at(sub_idx + 1)
                        if group:
                            type_groups.append(group)
                            
    # Context 3: Function/Procedure Parameters and Returns
    # Find CREATE FUNCTION or CREATE PROCEDURE
    for idx, t in enumerate(active_tokens):
        if t["type"] == "KEYWORD" and t["value"].upper() == "CREATE":
            is_func = False
            for offset in range(1, 5):
                if idx + offset < n_active:
                    val = active_tokens[idx + offset]["value"].upper()
                    if val in ("FUNCTION", "PROCEDURE"):
                        is_func = True
                        break
            if is_func:
                # Find the parameter list parenthesis '('
                params_start = None
                for sub_idx in range(idx + 1, n_active):
                    if active_tokens[sub_idx]["value"] == "(":
                        params_start = sub_idx
                        break
                if params_start is not None:
                    # Scan until matching ')'
                    p_level = 0
                    params_end = None
                    for sub_idx in range(params_start, n_active):
                        sub_tok = active_tokens[sub_idx]
                        if sub_tok["value"] == "(":
                            p_level += 1
                        elif sub_tok["value"] == ")":
                            p_level -= 1
                            if p_level == 0:
                                params_end = sub_idx
                                break
                    if params_end is not None:
                        # Inside parameters: separate by commas at level 1
                        param_tokens = active_tokens[params_start + 1 : params_end]
                        # Let's split parameter tokens by comma at level 0 (relative to parameter list)
                        p_level = 0
                        current_param = []
                        params = []
                        for pt in param_tokens:
                            if pt["value"] == "(":
                                p_level += 1
                            elif pt["value"] == ")":
                                p_level -= 1
                            if p_level == 0 and pt["type"] == "COMMA":
                                if current_param:
                                    params.append(current_param)
                                    current_param = []
                            else:
                                current_param.append(pt)
                        if current_param:
                            params.append(current_param)
                            
                        for param in params:
                            # Format of param: [IN/OUT/INOUT/VARIADIC] name type [DEFAULT ...]
                            # First, filter out any direction keywords
                            start_pt_idx = 0
                            if param[0]["value"].upper() in ("IN", "OUT", "INOUT", "VARIADIC"):
                                start_pt_idx = 1
                            if start_pt_idx < len(param):
                                # The second token is name. The token after name starts the type!
                                type_start_pt = start_pt_idx + 1
                                if type_start_pt < len(param):
                                    # Parse type starting at type_start_pt
                                    global_active_idx = token_to_active_idx[id(param[type_start_pt])]
                                    group = try_parse_type_at(global_active_idx)
                                    if group:
                                        type_groups.append(group)
                                        
                # Also handle RETURNS clause for functions
                for sub_idx in range(idx + 1, n_active):
                    if active_tokens[sub_idx]["value"].upper() == "RETURNS":
                        # RETURNS can be:
                        # 1. RETURNS type
                        # 2. RETURNS TABLE ( columns )
                        next_tok = active_tokens[sub_idx + 1]
                        if next_tok["value"].upper() == "TABLE":
                            # Find matching parenthesis
                            table_start = sub_idx + 2
                            if table_start < n_active and active_tokens[table_start]["value"] == "(":
                                p_level = 0
                                table_end = None
                                for p_idx in range(table_start, n_active):
                                    sub_tok = active_tokens[p_idx]
                                    if sub_tok["value"] == "(":
                                        p_level += 1
                                    elif sub_tok["value"] == ")":
                                        p_level -= 1
                                        if p_level == 0:
                                            table_end = p_idx
                                            break
                                if table_end is not None:
                                    # Columns inside TABLE (col type, col2 type)
                                    col_tokens = active_tokens[table_start + 1 : table_end]
                                    p_level = 0
                                    current_col = []
                                    cols = []
                                    for ct in col_tokens:
                                        if ct["value"] == "(":
                                            p_level += 1
                                        elif ct["value"] == ")":
                                            p_level -= 1
                                        if p_level == 0 and ct["type"] == "COMMA":
                                            if current_col:
                                                cols.append(current_col)
                                                current_col = []
                                        else:
                                            current_col.append(ct)
                                    if current_col:
                                        cols.append(current_col)
                                        
                                    for col in cols:
                                        if len(col) >= 2:
                                            # First is name, second is type
                                            global_active_idx = token_to_active_idx[id(col[1])]
                                            group = try_parse_type_at(global_active_idx)
                                            if group:
                                                type_groups.append(group)
                        else:
                            group = try_parse_type_at(sub_idx + 1)
                            if group:
                                type_groups.append(group)
                                
    # Context 4: DECLARE variable declarations
    # Find DECLARE keyword
    for idx, t in enumerate(active_tokens):
        if t["value"].upper() == "DECLARE":
            # Variables are declared until BEGIN or EXCEPTION
            declare_end = None
            for sub_idx in range(idx + 1, n_active):
                if active_tokens[sub_idx]["value"].upper() in ("BEGIN", "EXCEPTION"):
                    declare_end = sub_idx
                    break
            if declare_end is not None:
                declare_tokens = active_tokens[idx + 1 : declare_end]
                # Split by semicolon
                current_decl = []
                decls = []
                for dt in declare_tokens:
                    if dt["type"] == "SEMI":
                        if current_decl:
                            decls.append(current_decl)
                            current_decl = []
                    else:
                        current_decl.append(dt)
                if current_decl:
                    decls.append(current_decl)
                    
                for decl in decls:
                    if len(decl) >= 2:
                        # First is variable name, second starts type
                        global_active_idx = token_to_active_idx[id(decl[1])]
                        group = try_parse_type_at(global_active_idx)
                        if group:
                            type_groups.append(group)
                            
    # Context 5: CREATE [TEMP/TEMPORARY] TABLE table_name ( columns )
    for idx, t in enumerate(active_tokens):
        if t["type"] == "KEYWORD" and t["value"].upper() == "CREATE":
            is_table = False
            table_idx = None
            for offset in range(1, 4):
                if idx + offset < n_active:
                    val = active_tokens[idx + offset]["value"].upper()
                    if val == "TABLE":
                        is_table = True
                        table_idx = idx + offset
                        break
                    elif val in ("TEMP", "TEMPORARY"):
                        if idx + offset + 1 < n_active and active_tokens[idx + offset + 1]["value"].upper() == "TABLE":
                            is_table = True
                            table_idx = idx + offset + 1
                            break
            if is_table:
                # Find the column list parenthesis '('
                col_start = None
                for sub_idx in range(table_idx + 1, n_active):
                    if active_tokens[sub_idx]["value"] == "(":
                        col_start = sub_idx
                        break
                if col_start is not None:
                    # Scan until matching ')'
                    p_level = 0
                    col_end = None
                    for sub_idx in range(col_start, n_active):
                        sub_tok = active_tokens[sub_idx]
                        if sub_tok["value"] == "(":
                            p_level += 1
                        elif sub_tok["value"] == ")":
                            p_level -= 1
                            if p_level == 0:
                                col_end = sub_idx
                                break
                    if col_end is not None:
                        col_tokens = active_tokens[col_start + 1 : col_end]
                        p_level = 0
                        current_col = []
                        cols = []
                        for ct in col_tokens:
                            if ct["value"] == "(":
                                p_level += 1
                            elif ct["value"] == ")":
                                p_level -= 1
                            if p_level == 0 and ct["type"] == "COMMA":
                                if current_col:
                                    cols.append(current_col)
                                    current_col = []
                            else:
                                current_col.append(ct)
                        if current_col:
                            cols.append(current_col)
                            
                        for col in cols:
                            if col and col[0]["value"].upper() not in ("CONSTRAINT", "PRIMARY", "FOREIGN", "UNIQUE", "CHECK"):
                                if len(col) >= 2:
                                    global_active_idx = token_to_active_idx[id(col[1])]
                                    group = try_parse_type_at(global_active_idx)
                                    if group:
                                        type_groups.append(group)
                            
    return type_groups


def find_cast_target_token_groups(tokens: List[dict], content: str) -> List[List[dict]]:
    """Return token groups that are targets of SQL cast syntax."""
    active_tokens = [
        token for token in tokens if token["type"] not in ("WHITESPACE", "COMMENT")
    ]
    active_index_by_id = {id(token): index for index, token in enumerate(active_tokens)}
    groups_by_start = {
        id(group[0]): group for group in find_datatype_token_groups(tokens, content)
    }
    cast_groups: list[list[dict]] = []

    def postgres_target(start_index: int) -> list[dict]:
        recognized = groups_by_start.get(id(active_tokens[start_index]))
        if recognized is not None:
            target = list(recognized)
            end_index = active_index_by_id[id(recognized[-1])] + 1
        else:
            target = [active_tokens[start_index]]
            end_index = start_index + 1
            while (
                end_index + 1 < len(active_tokens)
                and active_tokens[end_index]["type"] == "DOT"
                and active_tokens[end_index + 1]["type"] in {"IDENTIFIER", "KEYWORD"}
            ):
                target.extend(active_tokens[end_index : end_index + 2])
                end_index += 2
        while (
            end_index + 1 < len(active_tokens)
            and active_tokens[end_index]["value"] == "["
            and active_tokens[end_index + 1]["value"] == "]"
        ):
            target.extend(active_tokens[end_index : end_index + 2])
            end_index += 2
        return target

    for index, token in enumerate(active_tokens):
        if token["type"] == "CAST" and index + 1 < len(active_tokens):
            cast_groups.append(postgres_target(index + 1))
            continue

        if token["type"] != "KEYWORD" or token["value"].upper() != "CAST":
            continue
        if index + 1 >= len(active_tokens) or active_tokens[index + 1]["value"] != "(":
            continue

        depth = 0
        for cast_index in range(index + 1, len(active_tokens)):
            cast_token = active_tokens[cast_index]
            if cast_token["type"] == "PAREN":
                if cast_token["value"] == "(":
                    depth += 1
                else:
                    depth -= 1
                    if depth == 0:
                        break
            elif (
                depth == 1
                and cast_token["type"] == "KEYWORD"
                and cast_token["value"].upper() == "AS"
                and cast_index + 1 < len(active_tokens)
            ):
                target_end = cast_index + 1
                target_depth = depth
                while target_end < len(active_tokens):
                    target_token = active_tokens[target_end]
                    if target_token["type"] == "PAREN":
                        if target_token["value"] == "(":
                            target_depth += 1
                        else:
                            target_depth -= 1
                            if target_depth == 0:
                                break
                    target_end += 1
                if target_end > cast_index + 1:
                    cast_groups.append(active_tokens[cast_index + 1 : target_end])
                break

    return cast_groups


def is_values_multi(tokens: List[dict], open_idx: int) -> bool:
    # Check if the preceding active token is VALUES
    prev_tok = None
    for p_idx in range(open_idx - 1, -1, -1):
        if tokens[p_idx]["type"] not in ("WHITESPACE", "COMMENT"):
            prev_tok = tokens[p_idx]
            break
    if not prev_tok or prev_tok["value"].upper() != "VALUES":
        return False
        
    close_idx = find_matching_paren(tokens, open_idx)
    if close_idx is None:
        return False
        
    next_tok = None
    for n_idx in range(close_idx + 1, len(tokens)):
        if tokens[n_idx]["type"] not in ("WHITESPACE", "COMMENT"):
            next_tok = tokens[n_idx]
            break
            
    if next_tok and next_tok["type"] == "COMMA":
        return True
    return False

def tokenize_sql(content: str) -> List[dict]:
    return _tokenize_sql_impl(content)
