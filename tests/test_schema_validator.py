"""Regression tests for ctshowcase.schema JSON Schema validator hardening."""
from __future__ import annotations

import copy
import json
import subprocess
import sys

import pytest

from conftest import ROOT
from ctshowcase import provenance
from ctshowcase.config import load_brand, parse_repo_override, schema_errors
from ctshowcase.schema import _is_type, validate


class TestNonFiniteNumbers:
    @pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")])
    def test_is_type_rejects_non_finite_numbers(self, bad):
        assert _is_type(bad, "number") is False
        assert _is_type(bad, "integer") is False

    @pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")])
    @pytest.mark.parametrize(
        "schema",
        [
            {"type": "number"},
            {"type": "number", "minimum": 0},
            {"type": "number", "minimum": 0, "maximum": 1},
            {"minimum": 0},
            {"maximum": 10},
            {"exclusiveMinimum": 0},
            {"exclusiveMaximum": 10},
            {"multipleOf": 1},
            {"not": {"type": "string"}},
            {"anyOf": [{"type": "number"}, {"type": "string"}]},
            {},
            True,
        ],
    )
    def test_validate_rejects_non_finite_fail_closed(self, bad, schema):
        errors = validate(bad, schema)
        assert errors
        assert any("non-finite" in err for err in errors)

    def test_nested_non_finite_rejected_even_in_unconstrained_containers(self):
        assert validate({"a": float("nan")}, {"type": "object"})
        assert validate([1, float("inf")], {"type": "array"})
        assert validate([float("nan"), 1], {"type": "array", "uniqueItems": True})
        assert validate({"a": [{"b": float("-inf")}]}, {"type": "object"})

    def test_finite_numbers_still_accepted(self):
        assert _is_type(0, "number") is True
        assert _is_type(0.0, "number") is True
        assert _is_type(-0.0, "number") is True
        assert _is_type(3.14, "number") is True
        assert validate(0.5, {"type": "number", "minimum": 0, "maximum": 1}) == []


class TestBoolVsIntEquality:
    def test_is_type_rejects_bool_for_integer_and_number(self):
        for flag in (True, False):
            assert _is_type(flag, "boolean") is True
            assert _is_type(flag, "integer") is False
            assert _is_type(flag, "number") is False

    @pytest.mark.parametrize(
        "value,schema",
        [
            (True, {"enum": [1]}),
            (False, {"enum": [0]}),
            (1, {"enum": [True]}),
            (0, {"enum": [False]}),
            (1.0, {"enum": [True]}),
            (0.0, {"enum": [False]}),
            (True, {"const": 1}),
            (False, {"const": 0}),
            (1, {"const": True}),
            (0, {"const": False}),
            ([True], {"const": [1]}),
            ([1], {"const": [True]}),
            ([False], {"enum": [[0]]}),
            ({"a": True}, {"const": {"a": 1}}),
            ({"a": 1}, {"const": {"a": True}}),
            ({"a": [False]}, {"enum": [{"a": [0.0]}]}),
        ],
    )
    def test_bool_never_matches_int_or_float_in_enum_and_const(self, value, schema):
        assert validate(value, schema)

    @pytest.mark.parametrize(
        "value,schema",
        [
            (True, {"enum": [True, False]}),
            (False, {"const": False}),
            (1, {"const": 1.0}),
            (1.0, {"const": 1}),
            (-0.0, {"const": 0}),
            (1.0, {"enum": [1, 2]}),
            ([1, 2.0], {"const": [1.0, 2]}),
            ({"a": 1, "b": 2.0}, {"const": {"b": 2, "a": 1.0}}),
            ({"a": True, "b": 1}, {"enum": [{"b": 1.0, "a": True}]}),
        ],
    )
    def test_mathematical_numeric_equality_and_matching_bools_pass(self, value, schema):
        assert validate(value, schema) == []


class TestUniqueItems:
    @pytest.mark.parametrize(
        "items",
        [
            [1, 1.0],
            [0, 0.0],
            [0.0, -0.0],
            [True, True],
            [False, False],
            [None, None],
            [{"a": 1, "b": 2}, {"b": 2, "a": 1}],
            [{"a": 1, "b": [2.0, {"x": 0}]}, {"b": [2, {"x": -0.0}], "a": 1.0}],
            [[1, 2], [1.0, 2.0]],
        ],
    )
    def test_canonical_duplicates_are_rejected(self, items):
        errors = validate(items, {"type": "array", "uniqueItems": True})
        assert errors
        assert any("unique" in err for err in errors)

    @pytest.mark.parametrize(
        "items",
        [
            [True, 1],
            [False, 0],
            [True, 1, False, 0, None, "1", "true"],
            [{"a": True}, {"a": 1}],
            [{"a": False}, {"a": 0}],
            [[True], [1]],
            [[1, 2], [2, 1]],
            [10**20, 10**20 + 1],
        ],
    )
    def test_distinct_types_and_values_pass(self, items):
        assert validate(items, {"type": "array", "uniqueItems": True}) == []

    def test_unique_items_false_allows_duplicates(self):
        assert validate([1, 1.0, {"a": 1}, {"a": 1}], {"type": "array", "uniqueItems": False}) == []


class TestPatternAnchors:
    @pytest.mark.parametrize(
        "value,pattern",
        [
            ("abc\n", "^abc$"),
            ("\n", "^$"),
            ("foo\n", "^foo$|^bar$"),
            ("bar\n", "^foo$|^bar$"),
            ("abc\r\n", "^abc$"),
            ("a$b\n", r"^a\$b$"),
            ("a$b\n", r"^[a-z$]+$"),
            ("foo\\\n", r"^foo\\$"),
            ("foo\\\n", r"^foo[\\]$"),
            ("foo]$\n", r"^foo[\]$]+$"),
            ("]$\n", r"^[]$]+$"),
            ("x\n", r"^[^]$]$"),
            ("xxabc\n", "abc$"),
        ],
    )
    def test_dollar_anchor_rejects_trailing_newline(self, value, pattern):
        assert validate(value, {"type": "string", "pattern": pattern})

    @pytest.mark.parametrize(
        "value,pattern",
        [
            ("abc", "^abc$"),
            ("", "^$"),
            ("foo", "^foo$|^bar$"),
            ("bar", "^foo$|^bar$"),
            ("a$b", r"^a\$b$"),
            ("a$b", r"^[a-z$]+$"),
            ("foo\\", r"^foo\\$"),
            ("foo\\", r"^foo[\\]$"),
            ("foo]$", r"^foo[\]$]+$"),
            ("]$", r"^[]$]+$"),
            ("x", r"^[^]$]$"),
            ("xxabc", "abc$"),
            ("price $5", r"\$5"),
            ("abc", r"(?# comment with [ and $ )^abc$"),
        ],
    )
    def test_valid_patterns_and_escaped_or_class_dollars_still_match(self, value, pattern):
        assert validate(value, {"type": "string", "pattern": pattern}) == []

    def test_pattern_properties_also_rejects_trailing_newline(self):
        schema = {
            "type": "object",
            "patternProperties": {"^accent$": {"type": "string"}},
            "additionalProperties": False,
        }
        assert validate({"accent": "ok"}, schema) == []
        assert validate({"accent\n": "ok"}, schema)

    def test_invalid_regex_fails_closed(self):
        errors = validate("abc", {"type": "string", "pattern": "["})
        assert errors
        assert any("invalid regex" in err for err in errors)


class TestNumericAndStructuralKeywords:
    def test_exclusive_minimum_and_maximum(self):
        schema = {"type": "number", "exclusiveMinimum": 0, "exclusiveMaximum": 8}
        assert validate(0.01, schema) == []
        assert validate(7.99, schema) == []
        assert validate(0, schema)
        assert validate(-1, schema)
        assert validate(8, schema)
        assert validate(9, schema)

    def test_multiple_of_exact_decimal_and_zero_guard(self):
        assert validate(0.3, {"type": "number", "multipleOf": 0.1}) == []
        assert validate(1.2, {"type": "number", "multipleOf": 0.2}) == []
        assert validate(0.0075, {"type": "number", "multipleOf": 0.0001}) == []
        assert validate(10**35, {"type": "number", "multipleOf": 0.1}) == []
        assert validate(0, {"type": "number", "multipleOf": 0.1}) == []
        assert validate(-0.3, {"type": "number", "multipleOf": 0.1}) == []
        assert validate(0.35, {"type": "number", "multipleOf": 0.1})
        assert validate(5, {"type": "number", "multipleOf": 2})
        assert validate(4, {"type": "number", "multipleOf": 0})
        assert validate(4, {"type": "number", "multipleOf": -2})
        assert validate(4, {"type": "number", "multipleOf": True})

    def test_combinators_allof_oneof_not(self):
        assert validate("abcd", {"allOf": [{"type": "string"}, {"minLength": 3}]}) == []
        assert validate("ab", {"allOf": [{"type": "string"}, {"minLength": 3}]})

        one_of = {"oneOf": [{"type": "integer", "multipleOf": 3}, {"type": "integer", "multipleOf": 5}]}
        assert validate(9, one_of) == []
        assert validate(10, one_of) == []
        assert validate(15, one_of)  # matches both branches
        assert validate(7, one_of)  # matches neither branch

        assert validate("ok", {"not": {"const": "bad"}}) == []
        assert validate("bad", {"not": {"const": "bad"}})

    def test_property_names_and_properties_plus_pattern_properties(self):
        prop_names = {"type": "object", "propertyNames": {"minLength": 1, "pattern": "^[a-z]+$"}}
        assert validate({"ok": 1}, prop_names) == []
        assert validate({"": 1}, prop_names)
        assert validate({"ok\n": 1}, prop_names)

        both = {
            "type": "object",
            "properties": {"alpha": {"type": "string"}},
            "patternProperties": {"^alpha$": {"minLength": 5}},
        }
        assert validate({"alpha": "hello"}, both) == []
        assert validate({"alpha": "hi"}, both)

    def test_min_and_max_properties_and_non_string_keys(self):
        schema = {"type": "object", "minProperties": 1, "maxProperties": 2}
        assert validate({}, schema)
        assert validate({"a": 1}, schema) == []
        assert validate({"a": 1, "b": 2}, schema) == []
        assert validate({"a": 1, "b": 2, "c": 3}, schema)
        assert validate({1: "a"}, {"type": "object"})

    def test_boolean_schemas(self):
        assert validate("anything", True) == []
        assert validate("anything", False)
        assert validate([], {"type": "array", "items": False}) == []
        assert validate([1], {"type": "array", "items": False})

    def test_ref_cycles_missing_siblings_and_pointer_escaping(self):
        cyclic_direct = {"$defs": {"a": {"$ref": "#/$defs/a"}}, "$ref": "#/$defs/a"}
        assert any("cyclic" in err for err in validate("x", cyclic_direct))

        cyclic_mutual = {
            "$defs": {"a": {"$ref": "#/$defs/b"}, "b": {"$ref": "#/$defs/a"}},
            "$ref": "#/$defs/a",
        }
        assert any("cyclic" in err for err in validate("x", cyclic_mutual))

        cyclic_not = {"$defs": {"a": {"not": {"$ref": "#/$defs/a"}}}, "$ref": "#/$defs/a"}
        assert any("cyclic" in err for err in validate("x", cyclic_not))

        assert any("unresolved" in err for err in validate("x", {"$ref": "#/$defs/missing"}))
        assert any("unresolved" in err for err in validate("x", {"not": {"$ref": "#/$defs/missing"}}))
        assert any("unsupported" in err for err in validate("x", {"$ref": "https://example.com/s.json"}))

        sibling = {"$defs": {"s": {"type": "string"}}, "$ref": "#/$defs/s", "minLength": 4}
        assert validate("abcd", sibling) == []
        assert validate("ab", sibling)

        escaped = {"$defs": {"a/b~c": {"type": "integer"}}, "$ref": "#/$defs/a~1b~0c"}
        assert validate(42, escaped) == []
        assert validate("42", escaped)

        # Valid recursive data schema over nested values must still succeed.
        linked_list = {
            "$defs": {
                "node": {
                    "type": "object",
                    "required": ["val"],
                    "additionalProperties": False,
                    "properties": {
                        "val": {"type": "integer"},
                        "next": {"$ref": "#/$defs/node"},
                    },
                }
            },
            "$ref": "#/$defs/node",
        }
        assert validate({"val": 1, "next": {"val": 2, "next": {"val": 3}}}, linked_list) == []
        assert validate({"val": 1, "next": {"val": "bad"}}, linked_list)


class TestRepoSchemasHardened:
    def test_brand_schema_rejects_bool_nan_newline_and_zero_width(self):
        brand = load_brand(prefer_lock=True)
        assert schema_errors(brand.raw) == []

        bad_version = copy.deepcopy(brand.raw)
        bad_version["schema_version"] = True
        assert schema_errors(bad_version)

        bad_footer = copy.deepcopy(brand.raw)
        first_org = next(iter(bad_footer["orgs"]))
        bad_footer["orgs"][first_org]["footer"] = 1
        assert schema_errors(bad_footer)

        bad_width = copy.deepcopy(brand.raw)
        bad_width["chart"]["connector"]["width"] = 0
        assert schema_errors(bad_width)

        bad_nan = copy.deepcopy(brand.raw)
        bad_nan["chart"]["surface"]["opacity"] = float("nan")
        assert schema_errors(bad_nan)

        bad_color = copy.deepcopy(brand.raw)
        bad_color["chart"]["surface"]["color"] = "#112233\n"
        assert schema_errors(bad_color)

    def test_repo_config_schema_rejects_empty_section_name_and_trailing_newline(self):
        from ctshowcase.errors import ConfigError

        assert parse_repo_override(".github/showcase.yml", "for: owner/repo\n")["for"] == "owner/repo"
        with pytest.raises(ConfigError):
            parse_repo_override(".github/showcase.yml", 'for: "owner/repo\\n"\n')
        with pytest.raises(ConfigError):
            parse_repo_override(".github/showcase.yml", 'readme:\n  sections:\n    "": "body"\n')

    def test_override_file_full_of_yaml_aliases_is_refused_at_once(self):
        # 2 KB that stand for 10**29 items: ten references to the list before, 29 times.
        text = "l0: &l0 [x]\n" + "".join(
            f"l{i}: &l{i} [{', '.join([f'*l{i - 1}'] * 10)}]\n" for i in range(1, 30))
        code = "import sys; from ctshowcase.config import parse_repo_override as p; p('showcase.yml', sys.stdin.read())"
        result = subprocess.run([sys.executable, "-c", code], input=text, cwd=ROOT / "scripts",
                                capture_output=True, text=True, encoding="utf-8", timeout=30)
        assert "$: key 'l29' is not allowed" in result.stderr

    def test_deeply_nested_stamp_is_an_error_not_a_crash(self):
        stamp = json.loads((ROOT / "docs" / "images" / ".showcase.json").read_text(encoding="utf-8"))
        assert provenance.validate(stamp) == []
        for _ in range(sys.getrecursionlimit()):
            stamp["provenance"]["surfaces"] = [stamp["provenance"]["surfaces"]]
        assert provenance.validate(stamp) == ["$: nested too deeply"]

    def test_t3_signoff_schema_oneof_enforced(self):
        schema = json.loads((ROOT / "references" / "t3-signoff.schema.json").read_text(encoding="utf-8"))
        valid = {
            "signoffs": [
                {
                    "id": "s-1",
                    "owner": "Northwind-Trading-Co",
                    "repos": "*",
                    "approved": True,
                    "approver": "alice",
                    "approved_on": "2026-01-15",
                    "expires": "2099-12-31",
                }
            ]
        }
        assert validate(valid, schema) == []

        bad_repos = copy.deepcopy(valid)
        bad_repos["signoffs"][0]["repos"] = 123
        assert validate(bad_repos, schema)

        bad_expires = copy.deepcopy(valid)
        bad_expires["signoffs"][0]["expires"] = "2099-12-31\n"
        assert validate(bad_expires, schema)

    def test_large_integers_beyond_float_range_do_not_overflow(self):
        huge = 10**400
        assert validate(huge, {}) == []
        assert validate(huge, {"type": "integer", "minimum": 0}) == []
        assert validate(huge, {"type": "number", "minimum": 0}) == []
        assert validate(huge, {"type": "number", "maximum": 100})
        assert validate(huge, {"type": "number", "multipleOf": 10}) == []
        assert validate(huge, {"const": huge}) == []
        assert validate(huge, {"const": 1.0})
        assert validate([huge, huge], {"type": "array", "uniqueItems": True})
        assert validate(-huge, {"type": "number", "maximum": 0}) == []
