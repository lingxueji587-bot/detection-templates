"""Template rendering and validation for detection-templates."""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

__version__ = "0.1.0"

PLACEHOLDER_RE = re.compile(r"\{\{\s*([A-Za-z0-9_.-]+)\s*\}\}")


class TemplateError(Exception):
    """Raised when a template cannot be rendered."""


@dataclass
class VarSpec:
    name: str
    required: bool = True
    default: Optional[str] = None
    description: str = ""


@dataclass
class Template:
    id: str
    kind: str
    path: str
    title: str
    description: str = ""
    vars: List[VarSpec] = field(default_factory=list)

    def var_specs(self) -> Dict[str, VarSpec]:
        return {v.name: v for v in self.vars}


def _load_manifest_file(manifest_path: str) -> Tuple[str, List[Template]]:
    if not os.path.isfile(manifest_path):
        raise TemplateError(f"manifest not found: {manifest_path}")
    root = os.path.dirname(os.path.abspath(manifest_path))
    with open(manifest_path, encoding="utf-8") as fh:
        data = json.load(fh)
    raw = data.get("templates") if isinstance(data, dict) else data
    if not isinstance(raw, list):
        raise TemplateError("manifest must contain a 'templates' list")
    out: List[Template] = []
    seen = set()
    for i, item in enumerate(raw):
        if not isinstance(item, dict):
            raise TemplateError(f"manifest entry #{i} is not an object")
        for key in ("id", "kind", "path", "title"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise TemplateError(f"manifest entry #{i} missing '{key}'")
        tid = item["id"]
        if tid in seen:
            raise TemplateError(f"duplicate template id: {tid}")
        seen.add(tid)
        vars_raw = item.get("vars") or {}
        if isinstance(vars_raw, list):
            vars_raw = {v: {"required": True} for v in vars_raw}
        if not isinstance(vars_raw, dict):
            raise TemplateError(f"{tid}: 'vars' must be an object or list")
        vars_: List[VarSpec] = []
        for vname, spec in vars_raw.items():
            if not isinstance(spec, dict):
                spec = {}
            vars_.append(VarSpec(
                name=vname,
                required=bool(spec.get("required", True)),
                default=spec.get("default"),
                description=str(spec.get("description", "")),
            ))
        out.append(Template(
            id=tid, kind=item["kind"], path=item["path"], title=item["title"],
            description=str(item.get("description", "")), vars=vars_,
        ))
    return root, out


def load_manifest(manifest_path: str) -> List[Template]:
    return _load_manifest_file(manifest_path)[1]


def find_template(templates: List[Template], template_id: str) -> Template:
    for t in templates:
        if t.id == template_id:
            return t
    raise TemplateError(f"unknown template id: {template_id}")


def render_text(text: str, values: Dict[str, str]) -> str:
    """Replace ``{{name}}`` placeholders; raise on any missing value."""
    missing = sorted({m.group(1) for m in PLACEHOLDER_RE.finditer(text)
                      if m.group(1) not in values})
    if missing:
        raise TemplateError("missing value for: " + ", ".join(missing))

    def sub(match: "re.Match[str]") -> str:
        val = values[match.group(1)]
        return "" if val is None else str(val)

    return PLACEHOLDER_RE.sub(sub, text)


def placeholders(text: str) -> List[str]:
    return sorted(set(PLACEHOLDER_RE.findall(text)))


def render_template(tpl: Template, values: Dict[str, str], root: str, strict: bool = False) -> str:
    """Read and render one template. ``values`` overrides defaults.

    The same vars file can be shared by every template, so keys that the
    template does not declare are ignored unless ``strict`` is set.
    """
    path = os.path.join(root, tpl.path)
    if not os.path.isfile(path):
        raise TemplateError(f"{tpl.id}: template file not found: {tpl.path}")
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    specs = tpl.var_specs()
    merged: Dict[str, str] = {}
    for v in tpl.vars:
        if v.default is not None:
            merged[v.name] = v.default
    for k, v in values.items():
        if k in specs:
            merged[k] = v
        elif strict:
            raise TemplateError(f"{tpl.id}: unknown variable '{k}' (known: {', '.join(specs)})")
    missing = [v.name for v in tpl.vars if v.required and v.name not in merged
               or (v.required and merged.get(v.name) is None)]
    if missing:
        raise TemplateError(f"{tpl.id}: missing required variable(s): {', '.join(missing)}")
    return render_text(text, merged)


def validate(manifest_path: str) -> List[str]:
    """Return a list of problems (empty when the pack is consistent)."""
    errors: List[str] = []
    try:
        root, templates = _load_manifest_file(manifest_path)
    except TemplateError as exc:
        return [str(exc)]
    for t in templates:
        path = os.path.join(root, t.path)
        if not os.path.isfile(path):
            errors.append(f"{t.id}: file not found: {t.path}")
            continue
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        declared = set(t.var_specs())
        used = set(placeholders(text))
        for p in sorted(used - declared):
            errors.append(f"{t.id}: undeclared placeholder {{{{{p}}}}}")
        for name, spec in t.var_specs().items():
            if spec.required and spec.default is not None:
                errors.append(f"{t.id}: required variable '{name}' also has a default")
        for required in [v.name for v in t.vars if v.required]:
            if required not in used:
                errors.append(f"{t.id}: required variable '{required}' is not used in the template")
    return errors


def load_vars_file(path: str) -> Dict[str, str]:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise TemplateError("vars file must be a JSON object")
    return {str(k): "" if v is None else str(v) for k, v in data.items()}
