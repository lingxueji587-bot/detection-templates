"""Command line interface for detection-templates."""
from __future__ import annotations

import argparse
import json
import os
import sys

from . import render as R

DEFAULT_MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates.json")


def _cmd_list(args) -> int:
    manifest = args.manifest or DEFAULT_MANIFEST
    templates = R.load_manifest(manifest)
    for t in templates:
        req = ",".join(v.name for v in t.vars if v.required)
        print(f"{t.id:44s} {t.kind:14s} {t.title}  [{req}]")
    print(f"{len(templates)} templates")
    return 0


def _cmd_show(args) -> int:
    manifest = args.manifest or DEFAULT_MANIFEST
    t = R.find_template(R.load_manifest(manifest), args.id)
    print(f"id:          {t.id}")
    print(f"kind:        {t.kind}")
    print(f"path:        {t.path}")
    print(f"title:       {t.title}")
    if t.description:
        print(f"description: {t.description}")
    for v in t.vars:
        d = f"  default={v.default!r}" if v.default is not None else ""
        req = "required" if v.required else "optional"
        print(f"  {v.name}  ({req}){d}  {v.description}")
    return 0


def _cmd_render(args) -> int:
    manifest = args.manifest or DEFAULT_MANIFEST
    root, templates = R._load_manifest_file(manifest)
    tpl = R.find_template(templates, args.id)
    values = {}
    for kv in args.var or []:
        if "=" not in kv:
            print(f"error: --var expects name=value, got {kv!r}", file=sys.stderr)
            return 2
        k, v = kv.split("=", 1)
        values[k.strip()] = v
    if args.vars:
        for k, v in R.load_vars_file(args.vars).items():
            values.setdefault(k, v)
    out = R.render_template(tpl, values, root)
    if args.out:
        parent = os.path.dirname(os.path.abspath(args.out))
        os.makedirs(parent, exist_ok=True)
        with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(out)
        print(f"wrote {args.out} ({len(out)} chars)")
    else:
        sys.stdout.write(out)
    return 0


def _cmd_render_all(args) -> int:
    manifest = args.manifest or DEFAULT_MANIFEST
    root, templates = R._load_manifest_file(manifest)
    values = R.load_vars_file(args.vars)
    out_dir = args.out
    os.makedirs(out_dir, exist_ok=True)
    count = 0
    for tpl in templates:
        try:
            out = R.render_template(tpl, values, root)
        except R.TemplateError as exc:
            if args.skip_missing:
                print(f"skip {tpl.id}: {exc}", file=sys.stderr)
                continue
            print(f"error: {exc}", file=sys.stderr)
            return 1
        ext = os.path.splitext(tpl.path)[0]
        ext = os.path.splitext(ext)[1] or ".txt"
        name = tpl.id.replace(".", "_") + ext
        with open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(out)
        count += 1
    print(f"rendered {count} template(s) to {out_dir}")
    return 0


def _cmd_validate(args) -> int:
    manifest = args.manifest or DEFAULT_MANIFEST
    errors = R.validate(manifest)
    for e in errors:
        print("error:", e)
    if errors:
        print(f"{len(errors)} problem(s)")
        return 1
    templates = R.load_manifest(manifest)
    print(f"ok: {len(templates)} templates")
    return 0


def _cmd_vars(args) -> int:
    manifest = args.manifest or DEFAULT_MANIFEST
    root, templates = R._load_manifest_file(manifest)
    names = {}
    for t in templates:
        path = os.path.join(root, t.path)
        with open(path, encoding="utf-8") as fh:
            for p in R.placeholders(fh.read()):
                names.setdefault(p, []).append(t.id)
    out = {k: {"used_by": v} for k, v in sorted(names.items())}
    if args.json_output:
        print(json.dumps(out, indent=2, sort_keys=True))
    else:
        for k, v in out.items():
            print(f"{k:32s} {len(v):2d} template(s)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="dtpl", description="Detection rule templates with {{placeholders}}")
    p.add_argument("--manifest", default=None, help="path to templates.json")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("list", help="list templates")
    s.set_defaults(func=_cmd_list)

    s = sub.add_parser("show", help="show one template")
    s.add_argument("id")
    s.set_defaults(func=_cmd_show)

    s = sub.add_parser("render", help="render one template")
    s.add_argument("id")
    s.add_argument("--var", action="append", metavar="k=v", help="variable (repeatable)")
    s.add_argument("--vars", metavar="FILE", help="JSON file of variables")
    s.add_argument("--out", metavar="FILE")
    s.set_defaults(func=_cmd_render)

    s = sub.add_parser("render-all", help="render every template into a directory")
    s.add_argument("--vars", metavar="FILE", required=True)
    s.add_argument("--out", metavar="DIR", required=True)
    s.add_argument("--skip-missing", action="store_true")
    s.set_defaults(func=_cmd_render_all)

    s = sub.add_parser("validate", help="check manifest/template consistency")
    s.set_defaults(func=_cmd_validate)

    s = sub.add_parser("vars", help="list variables used across the pack")
    s.add_argument("--json", dest="json_output", action="store_true")
    s.set_defaults(func=_cmd_vars)
    return p


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except R.TemplateError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
