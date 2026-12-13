import sys

from . import agent, evaluate, export, pipeline

USAGE = 'Usage: python -m bi_agent load | ask "question" | evaluate | export'


def main(args):
    if args == ["load"]:
        print(pipeline.load("data/sales_raw.csv"))
    elif len(args) == 2 and args[0] == "ask":
        try:
            result = agent.ask(args[1])
        except LookupError as e:
            sys.exit(str(e))
        if "error" in result:
            sys.exit("Could not answer: " + result["error"])
        print("SQL:", result["sql"])
        print(" | ".join(result["columns"]))
        for row in result["rows"]:
            print(" | ".join(map(str, row)))
    elif args == ["evaluate"]:
        report = evaluate.evaluate()
        print(f'{report["correct"]}/{report["total"]} correct (mode: {report["mode"]})')
        for r in report["results"]:
            print("  PASS" if r["correct"] else "  FAIL", r["question"])
            if not r["correct"]:
                print("      SQL:     ", r["sql"])
                print("      got:     ", str(r["got"])[:300])
                print("      expected:", str(r["expected"])[:300])
    elif args == ["export"]:
        print(export.export(), "rows written to out/sales_for_tableau.csv")
    else:
        sys.exit(USAGE)


main(sys.argv[1:])
