"""Command line entry point; desktop interface is optional."""
import argparse
import json
from pathlib import Path
import platform
import sys
from .hardware import runtime
from .inventory import collect, UnsupportedSystem
from .presentation import report as format_report
from .export import VERSION, save, compare
from .upgrades import assess, format_assessment
from .recommend import USES
from .catalog import load_catalog, filter_entries, entry_text, freshness_text, CHANNELS, architecture


def report(data, lang):
    return format_report(data, lang, runtime())


def main(argv=None):
    parser = argparse.ArgumentParser(prog="tuxadvisor")
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("--lang", choices=("fr", "en"), default="fr")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--gui", action="store_true", help="Open the desktop interface")
    mode.add_argument("--export", help="New .json or .txt file")
    mode.add_argument("--compare", nargs=2, metavar="JSON")
    mode.add_argument("--catalog", action="store_true", help="Browse the offline distribution catalog")
    mode.add_argument("--catalog-json", action="store_true", help="Print filtered catalog JSON")
    mode.add_argument("--upgrades", action="store_true", help="Show local hardware upgrade guidance")
    parser.add_argument("--usage", choices=USES, help="Intended use (with --upgrades)")
    parser.add_argument("--arch", help="Filter catalog by offered architecture")
    parser.add_argument("--desktop", help="Filter catalog by desktop")
    parser.add_argument("--channel", choices=tuple(CHANNELS),help="Filter catalog by release model")
    parser.add_argument("--search", help="Search catalog")
    parser.add_argument("--detail", help="Show a catalog entry by ID (with --catalog)")
    args = parser.parse_args(argv)
    if any((args.arch,args.desktop,args.channel,args.search,args.detail)) and not (args.catalog or args.catalog_json):
        parser.error("Catalog filters require --catalog or --catalog-json")
    if args.arch and not architecture(args.arch):
        parser.error("Unknown catalog architecture")
    if args.detail and args.catalog_json:
        parser.error("--detail requires --catalog")
    if args.usage and not args.upgrades:
        parser.error("--usage requires --upgrades")
    fr = args.lang == "fr"
    system = platform.system()
    try:
        if args.gui:
            try:
                from .gui import launch
            except ImportError as error:
                print(("Tkinter est requis pour l’interface (Ubuntu/Debian : sudo apt install python3-tk)." if fr else "Tkinter is required for the GUI (Ubuntu/Debian: sudo apt install python3-tk).") + f" ({error})", file=sys.stderr)
                return 1
            return launch(args.lang)
        if args.catalog or args.catalog_json:
            data=load_catalog()
            entries=filter_entries(data,args.search or "",args.arch,args.desktop,args.channel)
            if args.catalog_json:
                print(json.dumps({**data,"entries":entries},ensure_ascii=False,indent=2))
                return 0
            if args.detail:
                selected=next((e for e in entries if e["id"]==args.detail),None)
                if selected is None:
                    print("Fiche introuvable" if fr else "Entry not found",file=sys.stderr)
                    return 2
                print(freshness_text(data,args.lang))
                print(entry_text(selected,args.lang))
            else:
                print(freshness_text(data,args.lang))
                print(f"{len(entries)}/{len(data['entries'])} "+("fiches" if fr else "entries"))
                for e in entries:
                    print(f'{e["id"]:<26} {e["name"]} | {e["version"]} | {", ".join(e["architectures"])}')
                print("Architecture proposée ≠ compatibilité garantie." if fr else "An offered architecture does not guarantee compatibility.")
            return 0
        if args.compare:
            a, b = [json.loads(Path(p).read_text(encoding="utf-8")) for p in args.compare]
            print(json.dumps(compare(a, b), ensure_ascii=False, indent=2))
            return 0
        data = collect(system)
        if args.upgrades:
            print(format_assessment(assess(data, args.usage or "general"), args.lang))
            return 0
        output = report(data, args.lang)
        print(f"TuxAdvisor {VERSION} | {system}")
        print(output)
        if args.export:
            save(args.export, data, system, runtime(), output)
    except UnsupportedSystem:
        print("Système non pris en charge" if fr else "Unsupported system", file=sys.stderr)
        return 2
    except Exception as error:
        print(("Impossible de terminer" if fr else "Operation failed") + f": {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
