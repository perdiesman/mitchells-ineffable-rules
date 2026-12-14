# SQL Style Guide & Rules

This document describes all SQL linting rules supported by Mitchell's Ineffable Rules (IR) Linter.

## Categories

- [General Rules](#general-rules)
- [Query Structure Rules](#query-structure-rules)
- [Schema Definition Rules](#schema-definition-rules)
- [Data Modification Rules](#data-modification-rules)
- [Routine & Procedure Rules](#routine-procedure-rules)
- [Template Rules](#template-rules)

## General Rules

| Rule Name | Short Description | Fixable | Details |
| :--- | :--- | :---: | :---: |
| [`IR-as-spacing`](rules/general/IR-as-spacing.md) | The AS keyword must be preceded by exactly one space. | Yes | [View Details](rules/general/IR-as-spacing.md) |
| [`IR-blank-lines`](rules/general/IR-blank-lines.md) | Limit consecutive blank lines to a configurable maximum. | Yes | [View Details](rules/general/IR-blank-lines.md) |
| [`IR-comma-style`](rules/general/IR-comma-style.md) | Enforce trailing commas in multiline listings and forbid whitespace before commas. | Yes | [View Details](rules/general/IR-comma-style.md) |
| [`IR-comment-spacing`](rules/general/IR-comment-spacing.md) | Enforce a single space after the double-dash comment prefix. | Yes | [View Details](rules/general/IR-comment-spacing.md) |
| [`IR-eof-newline`](rules/general/IR-eof-newline.md) | Require exactly one final newline for SQL text at the document end, preserving psql command regions. | Yes | [View Details](rules/general/IR-eof-newline.md) |
| [`IR-indent`](rules/general/IR-indent.md) | Indent should be equal amounts of spaces (default 4). | Yes | [View Details](rules/general/IR-indent.md) |
| [`IR-keyword-case`](rules/general/IR-keyword-case.md) | SQL keywords must be in uppercase. | Yes | [View Details](rules/general/IR-keyword-case.md) |
| [`IR-line-length`](rules/general/IR-line-length.md) | Lines must not exceed the configured maximum length. Overlong keyword-owned IN, VALUES, and TABLE lists wrap one item per line, OPTIONS and LIMIT TO lists expand, and long constraints and indexes wrap at schema-clause boundaries. Large INSERT data dumps remain compact, including multi-row VALUES lists. Unrelated SQL and comments remain checked and formatted. Literal data that cannot be wrapped without changing its value is reported as nonfixable. | Sometimes | [View Details](rules/general/IR-line-length.md) |
| [`IR-operator-spacing`](rules/general/IR-operator-spacing.md) | Operators should have a single space on both sides. | Yes | [View Details](rules/general/IR-operator-spacing.md) |
| [`IR-redundant-keywords`](rules/general/IR-redundant-keywords.md) | Remove redundant implied keywords like INNER, LEFT/RIGHT OUTER, and non-window ASC while retaining explicit FULL OUTER JOIN. | Yes | [View Details](rules/general/IR-redundant-keywords.md) |
| [`IR-statement-blank-lines`](rules/general/IR-statement-blank-lines.md) | Ensure at least one blank line between consecutive SQL statements. | Yes | [View Details](rules/general/IR-statement-blank-lines.md) |
| [`IR-statement-semicolon`](rules/general/IR-statement-semicolon.md) | Enforce that all top-level statements end with a trailing semicolon. | Yes | [View Details](rules/general/IR-statement-semicolon.md) |
| [`IR-trailing-semicolon`](rules/general/IR-trailing-semicolon.md) | Place semicolons immediately after statement text and require a final semicolon only in multi-statement files. | Yes | [View Details](rules/general/IR-trailing-semicolon.md) |
| [`IR-trailing-whitespace`](rules/general/IR-trailing-whitespace.md) | Remove spaces and tabs at the ends of SQL lines without changing quoted literal or identifier contents. | Yes | [View Details](rules/general/IR-trailing-whitespace.md) |
| [`IR-unresolved-alias`](rules/general/IR-unresolved-alias.md) | Detect references to table aliases or qualifiers that are not declared in the query context. | No | [View Details](rules/general/IR-unresolved-alias.md) |

## Query Structure Rules

| Rule Name | Short Description | Fixable | Details |
| :--- | :--- | :---: | :---: |
| [`IR-additive-wrap`](rules/queries/IR-additive-wrap.md) | Long additive expressions should wrap before an operator, with all continuation operators aligned one indentation level in. Under-indented subtraction and operands following a trailing multiplicative operator align with their surrounding expression. | Yes | [View Details](rules/queries/IR-additive-wrap.md) |
| [`IR-alias-as`](rules/queries/IR-alias-as.md) | Column aliases must use the AS keyword. | Yes | [View Details](rules/queries/IR-alias-as.md) |
| [`IR-between`](rules/queries/IR-between.md) | Standardize range predicate check of form 'a >= b AND a <= c' to 'a BETWEEN b AND c'. | Yes | [View Details](rules/queries/IR-between.md) |
| [`IR-boolean-comparison`](rules/queries/IR-boolean-comparison.md) | Standardize boolean comparison predicates to use idiomatic boolean predicates. | Yes | [View Details](rules/queries/IR-boolean-comparison.md) |
| [`IR-case`](rules/queries/IR-case.md) | CASE statements should be formatted with WHEN/THEN on separate lines unless the block is simple (exactly one WHEN condition and an optional ELSE clause) and fits on a single line within length constraints. Nested CASE results stay attached to ELSE and indent as child blocks. | Yes | [View Details](rules/queries/IR-case.md) |
| [`IR-case-when-wrap`](rules/queries/IR-case-when-wrap.md) | Keep WHEN and THEN on one line when they fit; otherwise put THEN on an indented continuation line. | Yes | [View Details](rules/queries/IR-case-when-wrap.md) |
| [`IR-clause-alignment`](rules/queries/IR-clause-alignment.md) | Main query clause keywords (SELECT, FROM, WHERE, GROUP BY, HAVING, ORDER BY, LIMIT) must have the exact same indentation within the same query block when the query spans multiple lines. | Yes | [View Details](rules/queries/IR-clause-alignment.md) |
| [`IR-coalesce-standard`](rules/queries/IR-coalesce-standard.md) | Use standard COALESCE instead of dialect-specific null-handling functions like NVL, IFNULL, or ISNULL. | Yes | [View Details](rules/queries/IR-coalesce-standard.md) |
| [`IR-column-layout`](rules/queries/IR-column-layout.md) | On select, order by, group by, if all the columns fit on one line then put them on one line, otherwise wrap one per line. | Yes | [View Details](rules/queries/IR-column-layout.md) |
| [`IR-count-star`](rules/queries/IR-count-star.md) | Standardize COUNT(1) or row-counting expressions to COUNT(*). | Yes | [View Details](rules/queries/IR-count-star.md) |
| [`IR-cte-format`](rules/queries/IR-cte-format.md) | Format layout of CTE WITH blocks: align subquery aliases, parenthesis and the final query block. | Yes | [View Details](rules/queries/IR-cte-format.md) |
| [`IR-datatype-case`](rules/queries/IR-datatype-case.md) | Standardize SQL data types to be uppercase. | Yes | [View Details](rules/queries/IR-datatype-case.md) |
| [`IR-datatype-format`](rules/queries/IR-datatype-format.md) | Standardize PostgreSQL data type aliases to their canonical long forms. | Yes | [View Details](rules/queries/IR-datatype-format.md) |
| [`IR-distinct-parentheses`](rules/queries/IR-distinct-parentheses.md) | Remove redundant parentheses around DISTINCT arguments, preserving DISTINCT ON (col) syntax. | Yes | [View Details](rules/queries/IR-distinct-parentheses.md) |
| [`IR-distinct-row-layout`](rules/queries/IR-distinct-row-layout.md) | A multi-column row used as the argument to multiline DISTINCT should put each field on its own indented line. | Yes | [View Details](rules/queries/IR-distinct-row-layout.md) |
| [`IR-dollar-quote-alignment`](rules/queries/IR-dollar-quote-alignment.md) | Align the closing dollar quote ($function$, $$, etc.) with its opening tag. | Yes | [View Details](rules/queries/IR-dollar-quote-alignment.md) |
| [`IR-empty-command`](rules/queries/IR-empty-command.md) | Remove empty SQL commands, such as duplicate semicolons or leading semicolons. | Yes | [View Details](rules/queries/IR-empty-command.md) |
| [`IR-expression-split`](rules/queries/IR-expression-split.md) | Long lines should split on function/expression parentheses, and optionally on additive/logical operators if still too long. | Yes | [View Details](rules/queries/IR-expression-split.md) |
| [`IR-from-multi`](rules/queries/IR-from-multi.md) | Multi-table or JOINed FROM entries should be formatted with one entry per line, indented at 4 spaces. | Yes | [View Details](rules/queries/IR-from-multi.md) |
| [`IR-from-paren-layout`](rules/queries/IR-from-paren-layout.md) | Parenthesized column alias lists in FROM/JOIN clauses should format entries one per line if the line exceeds max length. | Yes | [View Details](rules/queries/IR-from-paren-layout.md) |
| [`IR-from-single`](rules/queries/IR-from-single.md) | Single FROM entries should be on the same line as FROM; DELETE, FROM, and its target should share one line. | Yes | [View Details](rules/queries/IR-from-single.md) |
| [`IR-having-without-group-by`](rules/queries/IR-having-without-group-by.md) | Detect HAVING clauses used without a corresponding GROUP BY clause. | No | [View Details](rules/queries/IR-having-without-group-by.md) |
| [`IR-in-exists`](rules/queries/IR-in-exists.md) | EXISTS is preferred over IN with a subquery. | No | [View Details](rules/queries/IR-in-exists.md) |
| [`IR-insert-columns`](rules/queries/IR-insert-columns.md) | Ensure INSERT statements explicitly list target columns. | No | [View Details](rules/queries/IR-insert-columns.md) |
| [`IR-is-null`](rules/queries/IR-is-null.md) | Standardize NULL comparison predicates to use IS NULL and IS NOT NULL operators. | Yes | [View Details](rules/queries/IR-is-null.md) |
| [`IR-join-on-multi`](rules/queries/IR-join-on-multi.md) | Keep JOIN ON conditions inline when they fit; otherwise split AND or OR conditions onto aligned continuation lines. | Yes | [View Details](rules/queries/IR-join-on-multi.md) |
| [`IR-join-parens`](rules/queries/IR-join-parens.md) | Unnecessary parentheses around a JOIN clause should be removed. | Yes | [View Details](rules/queries/IR-join-parens.md) |
| [`IR-like-no-wildcard`](rules/queries/IR-like-no-wildcard.md) | Simplify LIKE comparisons to standard = comparisons when the pattern contains no wildcard characters (% or _). | Yes | [View Details](rules/queries/IR-like-no-wildcard.md) |
| [`IR-multiline-function-layout`](rules/queries/IR-multiline-function-layout.md) | Multiline function calls, row constructors, and single-row VALUES lists should put every direct argument on its own indented line and align the closing parenthesis with the caller. | Yes | [View Details](rules/queries/IR-multiline-function-layout.md) |
| [`IR-null-coalesce`](rules/queries/IR-null-coalesce.md) | Standardize isolated explicit -1 fallback predicates to COALESCE(x, -1); preserve nullable-column equality and surrounding boolean precedence. | Yes | [View Details](rules/queries/IR-null-coalesce.md) |
| [`IR-paren-content-indent`](rules/queries/IR-paren-content-indent.md) | Content inside multi-line parentheses should be indented 4 spaces relative to the opening parenthesis, and the closing parenthesis should align with it. | Yes | [View Details](rules/queries/IR-paren-content-indent.md) |
| [`IR-paren-multi`](rules/queries/IR-paren-multi.md) | Parenthesized logical conditions stay inline when they fit; longer groups put each condition on its own indented line. Nested groups keep their own layout. | Yes | [View Details](rules/queries/IR-paren-multi.md) |
| [`IR-paren-same-op`](rules/queries/IR-paren-same-op.md) | Unnecessary parentheses around homogeneous logical conditions should be removed, while required CHECK constraint parentheses are preserved. | Yes | [View Details](rules/queries/IR-paren-same-op.md) |
| [`IR-paren-single`](rules/queries/IR-paren-single.md) | Unnecessary parentheses around a single condition or a safely ungrouped multiplicative operand should be removed. | Yes | [View Details](rules/queries/IR-paren-single.md) |
| [`IR-parenthesized-expression-wrap`](rules/queries/IR-parenthesized-expression-wrap.md) | Long parenthesized arithmetic expressions should put each operand on an aligned continuation line and expand complex denominator calls. | Yes | [View Details](rules/queries/IR-parenthesized-expression-wrap.md) |
| [`IR-select-wildcard`](rules/queries/IR-select-wildcard.md) | Avoid wildcard SELECT * in query headers and subqueries; explicitly list columns instead. | No | [View Details](rules/queries/IR-select-wildcard.md) |
| [`IR-self-comparison`](rules/queries/IR-self-comparison.md) | Detect redundant self-comparisons where a column/identifier is compared to itself (e.g. x = x). | No | [View Details](rules/queries/IR-self-comparison.md) |
| [`IR-subquery-compact`](rules/queries/IR-subquery-compact.md) | Multiline subquery sources inside FROM or JOIN clauses should be compacted to a single line if they fit within 140 characters. | Yes | [View Details](rules/queries/IR-subquery-compact.md) |
| [`IR-subquery-depth-limit`](rules/queries/IR-subquery-depth-limit.md) | Subquery nesting depth should not exceed the configured limit (default: 3). When over the limit, Common Table Expressions (CTEs) are preferred. | No | [View Details](rules/queries/IR-subquery-depth-limit.md) |
| [`IR-subquery-indent`](rules/queries/IR-subquery-indent.md) | Subqueries should be indented 4 spaces relative to their opening parenthesis. | Yes | [View Details](rules/queries/IR-subquery-indent.md) |
| [`IR-table-alias-as`](rules/queries/IR-table-alias-as.md) | Table and subquery aliases should not use AS; preserve the author's optional AS spelling for set-returning function aliases. | Yes | [View Details](rules/queries/IR-table-alias-as.md) |
| [`IR-table-function-indent`](rules/queries/IR-table-function-indent.md) | Keep a fitting table-function opener with its function name; otherwise indent multiline arguments as table continuations, with joined functions and their wrapped predicate expressions nested beneath the JOIN. | Yes | [View Details](rules/queries/IR-table-function-indent.md) |
| [`IR-union-layout`](rules/queries/IR-union-layout.md) | Enforce that set operators (UNION, UNION ALL, INTERSECT, EXCEPT) are on their own line, aligned with the query block. | Yes | [View Details](rules/queries/IR-union-layout.md) |
| [`IR-where-multi`](rules/queries/IR-where-multi.md) | Keep a multi-condition WHERE clause inline when it fits; otherwise put each condition on its own indented line. | Yes | [View Details](rules/queries/IR-where-multi.md) |
| [`IR-where-single`](rules/queries/IR-where-single.md) | Keep a single WHERE condition inline when it fits; otherwise place the condition on the next indented line. | Yes | [View Details](rules/queries/IR-where-single.md) |
| [`IR-window-layout`](rules/queries/IR-window-layout.md) | Long or multiline window expressions should indent OVER clauses, place each PARTITION BY field on its own line, and align wrapper arguments. | Yes | [View Details](rules/queries/IR-window-layout.md) |

## Schema Definition Rules

| Rule Name | Short Description | Fixable | Details |
| :--- | :--- | :---: | :---: |
| [`IR-alter-table-layout`](rules/schema-definition/IR-alter-table-layout.md) | Long ALTER TABLE statements place the table action on a continuation line and expand constraint clauses without changing their tokens. | Yes | [View Details](rules/schema-definition/IR-alter-table-layout.md) |
| [`IR-boolean-default`](rules/schema-definition/IR-boolean-default.md) | Enforce that boolean columns in table definitions explicitly define a DEFAULT constraint. | No | [View Details](rules/schema-definition/IR-boolean-default.md) |
| [`IR-comment-on-layout`](rules/schema-definition/IR-comment-on-layout.md) | Overlong COMMENT ON statements place IS and the unchanged comment literal on an indented continuation line. | Yes | [View Details](rules/schema-definition/IR-comment-on-layout.md) |
| [`IR-create-view-indent`](rules/schema-definition/IR-create-view-indent.md) | SELECT statements under a CREATE VIEW should be indented 4 spaces relative to the CREATE VIEW statement. | Yes | [View Details](rules/schema-definition/IR-create-view-indent.md) |
| [`IR-table-field-spacing`](rules/schema-definition/IR-table-field-spacing.md) | Enforce exactly one space between column/field name and its data type. | Yes | [View Details](rules/schema-definition/IR-table-field-spacing.md) |
| [`IR-trigger-layout`](rules/schema-definition/IR-trigger-layout.md) | Format and wrap long CREATE TRIGGER statements to standard multiline layout. | Yes | [View Details](rules/schema-definition/IR-trigger-layout.md) |

## Data Modification Rules

| Rule Name | Short Description | Fixable | Details |
| :--- | :--- | :---: | :---: |
| [`IR-set-multi`](rules/data-modification/IR-set-multi.md) | Put each assignment in a multiline SET clause on its own indented line. | Yes | [View Details](rules/data-modification/IR-set-multi.md) |
| [`IR-truncate-table`](rules/data-modification/IR-truncate-table.md) | Prefer TRUNCATE table_name over DELETE FROM table_name with no conditions. | No | [View Details](rules/data-modification/IR-truncate-table.md) |
| [`IR-update-layout`](rules/data-modification/IR-update-layout.md) | Format and wrap long UPDATE statements: align SET and WHERE with UPDATE, indent assignments; leave incomplete assignment lists unchanged. | Yes | [View Details](rules/data-modification/IR-update-layout.md) |

## Routine & Procedure Rules

| Rule Name | Short Description | Fixable | Details |
| :--- | :--- | :---: | :---: |
| [`IR-function-body-indent`](rules/routines/IR-function-body-indent.md) | Standardize indentation of PL/pgSQL function bodies relative to the AS tag. | Yes | [View Details](rules/routines/IR-function-body-indent.md) |
| [`IR-function-case`](rules/routines/IR-function-case.md) | Function names should be the same case (default lowercase). | Yes | [View Details](rules/routines/IR-function-case.md) |
| [`IR-function-header-layout`](rules/routines/IR-function-header-layout.md) | Standardize formatting, line-wrapping, and indentation of function creation headers. | Yes | [View Details](rules/routines/IR-function-header-layout.md) |
| [`IR-named-parameters`](rules/routines/IR-named-parameters.md) | Enforce named parameter notation (:= or =>) in function calls with 3 or more arguments. | No | [View Details](rules/routines/IR-named-parameters.md) |
| [`IR-plpgsql-assignment`](rules/routines/IR-plpgsql-assignment.md) | PL/pgSQL variable and trigger field assignments must use the standard assignment operator (:=). | Yes | [View Details](rules/routines/IR-plpgsql-assignment.md) |
| [`IR-plpgsql-block-indent`](rules/routines/IR-plpgsql-block-indent.md) | Enforce block structure indentation inside PL/pgSQL procedural code blocks. | Yes | [View Details](rules/routines/IR-plpgsql-block-indent.md) |
| [`IR-plpgsql-keyword-case`](rules/routines/IR-plpgsql-keyword-case.md) | Procedural PL/pgSQL keywords and trigger variables must be in uppercase. | Yes | [View Details](rules/routines/IR-plpgsql-keyword-case.md) |
| [`IR-raise-layout`](rules/routines/IR-raise-layout.md) | Format and wrap long RAISE statements onto multiple lines. | Yes | [View Details](rules/routines/IR-raise-layout.md) |

## Template Rules

| Rule Name | Short Description | Fixable | Details |
| :--- | :--- | :---: | :---: |
| [`IR-trellis-directives`](rules/templates/IR-trellis-directives.md) | Validate Trellis template blocks and use canonical directive comment layout. | Sometimes | [View Details](rules/templates/IR-trellis-directives.md) |
| [`IR-trellis-indent`](rules/templates/IR-trellis-indent.md) | Indent Trellis blocks like programming-language control flow and align multiline parentheses within those blocks. | Yes | [View Details](rules/templates/IR-trellis-indent.md) |
