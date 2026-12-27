"""Minimal JSON Schema (draft 2020-12 subset) validator, stdlib only.

Supports: type, enum, const, pattern, minLength, maxLength, minimum, maximum,
exclusiveMinimum, exclusiveMaximum, multipleOf, properties, required,
additionalProperties, patternProperties, propertyNames, minProperties, maxProperties,
items, minItems, maxItems, uniqueItems, allOf, anyOf, oneOf, not, boolean schemas,
and $ref (# or #/$defs/...).
"""
from __future__ import annotations

from fractions import Fraction
from functools import lru_cache
import math
import re
from urllib.parse import unquote

_TYPES = {
    "string": str,
    "object": dict,
    "array": list,
    "boolean": bool,
    "null": type(None),
}
_MISSING = object()


class _SchemaError(ValueError):
    """Internal error raised for invalid, unsupported, or cyclic schema constructs."""


def _is_number(value) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return True
    return isinstance(value, float) and math.isfinite(value)


def _is_type(value, name: str) -> bool:
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "number":
        return _is_number(value)
    expected = _TYPES.get(name)
    if expected is None:
        raise _SchemaError(f"unsupported schema type {name!r}")
    return isinstance(value, expected)


def _non_finite_errors(value, path: str, seen: set[int] | None = None) -> list[str]:
    """Reject NaN/Infinity fail-closed anywhere in the validated value (JSON has neither)."""
    if isinstance(value, float):
        return [] if math.isfinite(value) else [f"{path}: non-finite number {value!r} is not allowed"]
    if isinstance(value, dict):
        obj_id = id(value)
        active = set() if seen is None else seen
        if obj_id in active:
            return []
        active.add(obj_id)
        try:
            errors: list[str] = []
            for key, item in value.items():
                if isinstance(key, float) and not math.isfinite(key):
                    errors.append(f"{path}: non-finite object key {key!r} is not allowed")
                errors += _non_finite_errors(item, f"{path}.{key}", active)
            return errors
        finally:
            active.remove(obj_id)
    if isinstance(value, list):
        obj_id = id(value)
        active = set() if seen is None else seen
        if obj_id in active:
            return []
        active.add(obj_id)
        try:
            errors = []
            for i, item in enumerate(value):
                errors += _non_finite_errors(item, f"{path}[{i}]", active)
            return errors
        finally:
            active.remove(obj_id)
    return []


def _json_equal(a, b) -> bool:
    """JSON Schema equality: bool never equals int/float, 1 == 1.0, object key order ignored."""
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a is b
    if a is None or b is None:
        return a is None and b is None
    if _is_number(a) or _is_number(b):
        return _is_number(a) and _is_number(b) and a == b
    if isinstance(a, float) or isinstance(b, float):
        return False
    if isinstance(a, str) or isinstance(b, str):
        return isinstance(a, str) and isinstance(b, str) and a == b
    if isinstance(a, list) or isinstance(b, list):
        return (
            isinstance(a, list)
            and isinstance(b, list)
            and len(a) == len(b)
            and all(_json_equal(x, y) for x, y in zip(a, b))
        )
    if isinstance(a, dict) or isinstance(b, dict):
        if not (isinstance(a, dict) and isinstance(b, dict) and len(a) == len(b)):
            return False
        if a.keys() != b.keys():
            return False
        if any(not isinstance(k, str) for k in a) or any(not isinstance(k, str) for k in b):
            return all(
                any(_json_equal(ka, kb) and _json_equal(va, vb) for kb, vb in b.items())
                for ka, va in a.items()
            )
        return all(_json_equal(a[k], b[k]) for k in a)
    return type(a) is type(b) and a == b


def _canonical_key(value):
    """Hashable canonical key matching JSON Schema equality for uniqueItems."""
    if value is None:
        return ("null",)
    if isinstance(value, bool):
        return ("bool", value)
    if isinstance(value, int):
        return ("num", int(value))
    if isinstance(value, float):
        if not math.isfinite(value):
            raise _SchemaError(f"non-finite number {value!r} is not allowed")
        return ("num", int(value) if value.is_integer() else float(value))
    if isinstance(value, str):
        return ("str", value)
    if isinstance(value, list):
        return ("array", tuple(_canonical_key(v) for v in value))
    if isinstance(value, dict):
        items = [(_canonical_key(k), _canonical_key(v)) for k, v in value.items()]
        items.sort()
        return ("object", tuple(items))
    return ("other", type(value).__qualname__, repr(value))


def _to_fraction(value: int | float) -> Fraction:
    if isinstance(value, int):
        return Fraction(int(value))
    return Fraction(str(float(value)))


def _is_multiple_of(value: int | float, divisor: int | float) -> bool:
    return (_to_fraction(value) / _to_fraction(divisor)).denominator == 1


def _translate_pattern(pattern: str) -> str:
    """Rewrite unescaped `$` anchors outside character classes to `\\Z`.

    Python's `re` allows `$` to match before a trailing newline even without `re.MULTILINE`,
    whereas JSON Schema (ECMA-262) `$` matches only the true end of the string.
    """
    out: list[str] = []
    i = 0
    n = len(pattern)
    in_class = False
    class_start = -1
    while i < n:
        ch = pattern[i]
        if ch == "\\" and i + 1 < n:
            out.append(pattern[i : i + 2])
            i += 2
            continue
        if in_class:
            if ch == "]" and i != class_start:
                in_class = False
            out.append(ch)
            i += 1
            continue
        if ch == "(" and pattern[i : i + 3] == "(?#":
            end = pattern.find(")", i + 3)
            if end == -1:
                out.append(pattern[i:])
                break
            out.append(pattern[i : end + 1])
            i = end + 1
            continue
        if ch == "[":
            in_class = True
            class_start = i + 2 if i + 1 < n and pattern[i + 1] == "^" else i + 1
            out.append(ch)
            i += 1
            continue
        if ch == "$":
            out.append(r"\Z")
            i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


@lru_cache(maxsize=256)
def _compile_pattern(pattern: str) -> re.Pattern[str]:
    return re.compile(_translate_pattern(pattern))


def _regex_search(pattern: str, text: str, path: str) -> bool:
    if not isinstance(pattern, str):
        raise _SchemaError(f"{path}: invalid pattern {pattern!r}")
    try:
        compiled = _compile_pattern(pattern)
    except re.error as exc:
        raise _SchemaError(f"{path}: invalid regex {pattern!r}: {exc}") from None
    return compiled.search(text) is not None


def _resolve_ref(ref: str, root: dict):
    if ref == "#":
        return root
    if not ref.startswith("#/"):
        return _MISSING
    target: object = root
    for raw_part in ref[2:].split("/"):
        part = unquote(raw_part).replace("~1", "/").replace("~0", "~")
        if isinstance(target, dict) and part in target:
            target = target[part]
        elif isinstance(target, list) and part.isdigit():
            idx = int(part)
            if 0 <= idx < len(target):
                target = target[idx]
            else:
                return _MISSING
        else:
            return _MISSING
    return target


def _validate(
    value,
    schema: dict | bool,
    root: dict,
    path: str,
    seen_refs: frozenset[str] = frozenset(),
) -> list[str]:
    if isinstance(value, float) and not math.isfinite(value):
        return [f"{path}: non-finite number {value!r} is not allowed"]
    if isinstance(schema, bool):
        return [] if schema else [f"{path}: value is disallowed by false schema"]
    if not isinstance(schema, dict):
        raise _SchemaError(f"{path}: invalid schema {schema!r}")
    errors: list[str] = []
    if "$ref" in schema:
        ref = schema["$ref"]
        if not isinstance(ref, str) or (ref != "#" and not ref.startswith("#/")):
            raise _SchemaError(f"{path}: unsupported $ref {ref}")
        if ref in seen_refs:
            raise _SchemaError(f"{path}: cyclic $ref {ref}")
        target = _resolve_ref(ref, root)
        if target is _MISSING:
            raise _SchemaError(f"{path}: unresolved $ref {ref}")
        if not isinstance(target, (dict, bool)):
            raise _SchemaError(f"{path}: invalid $ref target {ref}")
        errors += _validate(value, target, root, path, seen_refs | {ref})
    if "allOf" in schema:
        for sub in schema["allOf"]:
            errors += _validate(value, sub, root, path, seen_refs)
    if "anyOf" in schema:
        if all(_validate(value, s, root, path, seen_refs) for s in schema["anyOf"]):
            errors.append(f"{path}: matches no anyOf branch")
    if "oneOf" in schema:
        matches = sum(1 for s in schema["oneOf"] if not _validate(value, s, root, path, seen_refs))
        if matches != 1:
            errors.append(f"{path}: must match exactly one oneOf branch (matched {matches})")
    if "not" in schema:
        if not _validate(value, schema["not"], root, path, seen_refs):
            errors.append(f"{path}: matches disallowed 'not' schema")
    t = schema.get("type")
    if t is not None:
        names = t if isinstance(t, list) else [t]
        try:
            ok = any(_is_type(value, n) for n in names)
        except _SchemaError as exc:
            raise _SchemaError(f"{path}: {exc}") from None
        if not ok:
            return errors + [f"{path}: expected {'/'.join(names)}, got {type(value).__name__}"]
    if "enum" in schema and not any(_json_equal(value, item) for item in schema["enum"]):
        errors.append(f"{path}: {value!r} not in {schema['enum']}")
    if "const" in schema and not _json_equal(value, schema["const"]):
        errors.append(f"{path}: must equal {schema['const']!r}")
    if isinstance(value, str):
        if "pattern" in schema and not _regex_search(schema["pattern"], value, path):
            errors.append(f"{path}: {value!r} does not match {schema['pattern']}")
        if ("minLength" in schema and len(value) < schema["minLength"]) or (
            "maxLength" in schema and len(value) > schema["maxLength"]
        ):
            errors.append(f"{path}: length out of range")
    if _is_number(value):
        if "minimum" in schema:
            bound = schema["minimum"]
            if not _is_number(bound):
                raise _SchemaError(f"{path}: invalid minimum {bound!r}")
            if value < bound:
                errors.append(f"{path}: below minimum {bound}")
        if "maximum" in schema:
            bound = schema["maximum"]
            if not _is_number(bound):
                raise _SchemaError(f"{path}: invalid maximum {bound!r}")
            if value > bound:
                errors.append(f"{path}: above maximum {bound}")
        if "exclusiveMinimum" in schema:
            bound = schema["exclusiveMinimum"]
            if not _is_number(bound):
                raise _SchemaError(f"{path}: invalid exclusiveMinimum {bound!r}")
            if value <= bound:
                errors.append(f"{path}: not above exclusiveMinimum {bound}")
        if "exclusiveMaximum" in schema:
            bound = schema["exclusiveMaximum"]
            if not _is_number(bound):
                raise _SchemaError(f"{path}: invalid exclusiveMaximum {bound!r}")
            if value >= bound:
                errors.append(f"{path}: not below exclusiveMaximum {bound}")
        if "multipleOf" in schema:
            divisor = schema["multipleOf"]
            if not _is_number(divisor) or divisor <= 0:
                raise _SchemaError(f"{path}: invalid multipleOf {divisor!r}")
            if not _is_multiple_of(value, divisor):
                errors.append(f"{path}: {value!r} is not a multiple of {divisor}")
    if isinstance(value, dict):
        if ("minProperties" in schema and len(value) < schema["minProperties"]) or (
            "maxProperties" in schema and len(value) > schema["maxProperties"]
        ):
            errors.append(f"{path}: property count out of range")
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{path}: missing required key {key!r}")
        has_prop_names = "propertyNames" in schema
        prop_names = schema.get("propertyNames")
        pattern_props = schema.get("patternProperties", {})
        extra = schema.get("additionalProperties", True)
        for key, item in value.items():
            sub = f"{path}.{key}"
            if not isinstance(key, str):
                errors.append(f"{path}: object key {key!r} must be a string")
                continue
            if has_prop_names:
                errors += _validate(key, prop_names, root, sub)
            matched = False
            if key in props:
                matched = True
                errors += _validate(item, props[key], root, sub)
            for pat, s in pattern_props.items():
                if _regex_search(pat, key, path):
                    matched = True
                    errors += _validate(item, s, root, sub)
            if matched:
                continue
            if extra is False:
                errors.append(f"{path}: key {key!r} is not allowed")
            elif isinstance(extra, dict):
                errors += _validate(item, extra, root, sub)
    if isinstance(value, list):
        if ("minItems" in schema and len(value) < schema["minItems"]) or (
            "maxItems" in schema and len(value) > schema["maxItems"]
        ):
            errors.append(f"{path}: item count out of range")
        if schema.get("uniqueItems"):
            seen_keys: set = set()
            for item in value:
                key = _canonical_key(item)
                if key in seen_keys:
                    errors.append(f"{path}: items must be unique")
                    break
                seen_keys.add(key)
        if "items" in schema:
            for i, item in enumerate(value):
                errors += _validate(item, schema["items"], root, f"{path}[{i}]")
    return errors


def validate(value, schema: dict | bool, root: dict | None = None, path: str = "$") -> list[str]:
    non_finite = _non_finite_errors(value, path)
    if non_finite:
        return non_finite
    resolved_root = root if root is not None else (schema if isinstance(schema, dict) else {})
    try:
        return _validate(value, schema, resolved_root, path)
    except _SchemaError as exc:
        return [str(exc)]
